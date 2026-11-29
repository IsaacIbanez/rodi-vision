import AVFoundation
import AudioToolbox
import CoreImage
import CoreMotion
import UIKit

// Rodi Depth — raw TrueDepth capture (role tof, D-034), with the web app's look (D-048, T-200).
// Reads the iPhone's front TrueDepth camera (Face ID sensor) with filtering OFF and saves the depth frames + the
// camera calibration as a deflate-compressed JSON (same shape as escaneo.html / tof-android):
//   {dispositivo, etiqueta, camara:{intrinsics, pre_correction_array, …}, config:{…}, vistas:[…], fotos:[…],
//    capturas:[{mapa:{ancho, alto, raw_to_m, formato:"luminance-alpha" (uint16 LE, 0.1 mm units, 0 = no depth),
//    rafaga:true, vista, datos_b64}}]}
// The screen faces away from the user while scanning, so the capture is guided by sound: a tick while the tread is
// not at the right distance, a beep + haptic for every view taken, a longer sound at the end.
// What is captured and when is decided by ScanGate (Gating.swift) with the values of ScanConfig (Config.swift):
// every gate, count and timeout comes from the rodidepth:// link, the compiled values are only defaults.
// The scan is shown by ShellViewController (Shell.swift, D-050): over the web reception when its "3D scan" button
// is tapped inside the app (origin .inApp: it closes by itself when the scan is sent), from a rodidepth:// link
// opened in Safari (.safari) or by hand from the server panel (.manual). The camera session only runs while the
// scan is on screen, so the web page can use the camera the rest of the time.
// `-mock <state>` (always on in the simulator): no camera, a recorded depth frame is fed through the same gate, so
// CI can take a screenshot of every screen (states: manual, scan, uploading, done, error, nodepth, denied).

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.overrideUserInterfaceStyle = .light
        w.rootViewController = ShellViewController()
        w.makeKeyAndVisible()
        window = w
        application.isIdleTimerDisabled = true
        return true
    }

    /// rodidepth://capturar?rueda=DI&subir=<server>/api/escaneo/<token> (from the web app's "Escaneig 3D" button)
    func application(_ app: UIApplication, open url: URL, options: [UIApplication.OpenURLOptionsKey: Any] = [:]) -> Bool {
        (window?.rootViewController as? ShellViewController)?.handle(url, origin: .safari)
        return true
    }
}

final class CaptureViewController: UIViewController, AVCaptureDepthDataOutputDelegate,
                                   AVCaptureVideoDataOutputSampleBufferDelegate, UITextFieldDelegate {
    enum Origin { case manual, safari, inApp }
    var origin = Origin.manual
    var onClose: (() -> Void)?           // set by the shell: leave the scan screen

    private let session = AVCaptureSession()
    private let queue = DispatchQueue(label: "cat.rodi.depth")
    private let depthOutput = AVCaptureDepthDataOutput()
    private let videoOutput = AVCaptureVideoDataOutput()
    private let motionManager = CMMotionManager()
    private let imageContext = CIContext()

    // screen
    private let wash = WashView()
    private let brand = UILabel()
    private let chip = PaddedLabel()
    private let titleLabel = UILabel()
    private let helpLabel = UILabel()
    private let card = UIView()
    private let preview = UIImageView()
    private let hintLabel = PaddedLabel()
    private let segments = SegmentsView()
    private let figures = UILabel()
    private let manualBox = UIStackView()
    private let manualNote = UILabel()
    private let labelField = UITextField()
    private let noteField = UITextField()
    private let modeControl = UISegmentedControl(items: ["", ""])
    private let captureButton = PillButton()
    private let shareButton = UIButton(type: .system)
    private let logView = UITextView()
    private let status = StatusView()
    private let closeButton = UIButton(type: .system)

    // main-thread state
    private var cfg = ScanConfig()       // the link's values (or the defaults)
    private var tr = Strings(lang: "")
    private var mock = ""                // "" = real camera
    private var countingDown = false
    private var guidedNow = true         // the capture on screen is a guided one (segments are shown)
    private var lastFile: URL?
    private var captureToken = 0         // a countdown started before the screen was closed must not fire
    private var visible = false
    private var configured = false       // the camera session is set up (depth queue)
    private var savedName: String?       // manual capture just saved: shown until the next one

    // state owned by the depth queue
    private var gate = ScanGate()
    private var frames: [Data] = []
    private var stamps: [Double] = []
    private var tags: [Int] = []         // view index of every recorded frame of a guided scan
    private var photos: [Int: Data] = [:]      // one colour JPEG per view
    private var gravity: [Int: [Double]] = [:] // gravity in device axes when each view started
    private var photoFor = -1            // the next colour frame belongs to this view
    private var pendingLabel = "TD"
    private var pendingNote = ""
    private var calibration: [String: Any] = [:]
    private var focal = 0.0              // fx in depth-map pixels
    private var lastTime = 0.0
    private var fps = 0.0
    private var counter = 0
    private var deviceName = ""
    private var mockTimer: Timer?

    override func viewDidLoad() {
        super.viewDidLoad()
        mock = UserDefaults.standard.string(forKey: "mock") ?? ""
        #if targetEnvironment(simulator)
        if mock.isEmpty { mock = "manual" }
        #endif
        tr = Strings(lang: UserDefaults.standard.string(forKey: "idioma") ?? "")
        buildUI()
        applyTexts()
        showIdle()
        if motionManager.isDeviceMotionAvailable {
            motionManager.deviceMotionUpdateInterval = 0.1
            motionManager.startDeviceMotionUpdates()
        }
        if !mock.isEmpty {
            startMock()
            return
        }
        AVCaptureDevice.requestAccess(for: .video) { granted in
            if granted {
                self.queue.async { self.configure() }
            } else {
                DispatchQueue.main.async { self.showDenied() }
            }
        }
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        visible = true
        closeButton.isHidden = onClose == nil
        queue.async {
            if self.configured && !self.session.isRunning { self.session.startRunning() }
        }
    }

    override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        visible = false
        queue.async {
            self.gate.cancel()
            if self.configured && self.session.isRunning { self.session.stopRunning() }
        }
    }

    // MARK: screen

    private func field(_ f: UITextField) {
        f.autocorrectionType = .no
        f.autocapitalizationType = .none
        f.keyboardType = .asciiCapable
        f.returnKeyType = .done
        f.delegate = self
        f.backgroundColor = Theme.surface
        f.textColor = Theme.ink
        f.font = Theme.font(17, .semibold)
        f.layer.cornerRadius = 18
        f.layer.borderWidth = 1.5
        f.layer.borderColor = Theme.border.cgColor
        f.leftView = UIView(frame: CGRect(x: 0, y: 0, width: 16, height: 10))
        f.leftViewMode = .always
        f.heightAnchor.constraint(equalToConstant: 48).isActive = true
    }

    private func buildUI() {
        view.backgroundColor = Theme.ground
        wash.set(top: Theme.yellowWash, soft: Theme.yellowSoft)
        wash.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(wash)

        brand.attributedText = NSAttributedString(string: "RODI VISION", attributes: [
            .font: Theme.font(20, .black), .foregroundColor: Theme.ink, .kern: 0.2,
        ])
        chip.font = Theme.font(14, .bold)
        chip.textColor = Theme.ink
        chip.backgroundColor = Theme.lightCircle
        let spacer = UIView()
        spacer.setContentHuggingPriority(.defaultLow, for: .horizontal)
        let gap = UIView()               // room for the close button, which sits above every state of the screen
        gap.widthAnchor.constraint(equalToConstant: 52).isActive = true
        let header = UIStackView(arrangedSubviews: [brand, spacer, chip, gap])
        header.axis = .horizontal
        header.alignment = .center
        header.heightAnchor.constraint(equalToConstant: 44).isActive = true

        titleLabel.font = Theme.font(32, .black)
        titleLabel.textColor = Theme.ink
        titleLabel.textAlignment = .center
        titleLabel.numberOfLines = 2
        titleLabel.adjustsFontSizeToFitWidth = true
        titleLabel.minimumScaleFactor = 0.7
        helpLabel.font = Theme.font(16, .medium)
        helpLabel.textColor = Theme.ink
        helpLabel.textAlignment = .center
        helpLabel.numberOfLines = 3
        helpLabel.heightAnchor.constraint(greaterThanOrEqualToConstant: 40).isActive = true

        // the depth view in a card, with the hint in a dark capsule over it (controls over the camera)
        Theme.card(card)
        preview.contentMode = .scaleAspectFill
        preview.backgroundColor = Theme.sunken
        preview.layer.cornerRadius = 22
        preview.layer.masksToBounds = true
        preview.translatesAutoresizingMaskIntoConstraints = false
        hintLabel.font = Theme.font(16, .bold)
        hintLabel.textColor = .white
        hintLabel.backgroundColor = Theme.darkCapsule
        hintLabel.textAlignment = .center
        hintLabel.translatesAutoresizingMaskIntoConstraints = false
        logView.isEditable = false
        logView.isHidden = true
        logView.backgroundColor = Theme.darkCapsule
        logView.textColor = .white
        logView.font = UIFont.monospacedSystemFont(ofSize: 10, weight: .regular)
        logView.layer.cornerRadius = 22
        logView.translatesAutoresizingMaskIntoConstraints = false
        card.addSubview(preview)
        card.addSubview(hintLabel)
        card.addSubview(logView)
        let minPreview = card.heightAnchor.constraint(greaterThanOrEqualToConstant: 150)
        NSLayoutConstraint.activate([
            preview.topAnchor.constraint(equalTo: card.topAnchor, constant: 6),
            preview.bottomAnchor.constraint(equalTo: card.bottomAnchor, constant: -6),
            preview.leadingAnchor.constraint(equalTo: card.leadingAnchor, constant: 6),
            preview.trailingAnchor.constraint(equalTo: card.trailingAnchor, constant: -6),
            hintLabel.centerXAnchor.constraint(equalTo: card.centerXAnchor),
            hintLabel.bottomAnchor.constraint(equalTo: card.bottomAnchor, constant: -18),
            hintLabel.leadingAnchor.constraint(greaterThanOrEqualTo: card.leadingAnchor, constant: 16),
            logView.topAnchor.constraint(equalTo: preview.topAnchor),
            logView.bottomAnchor.constraint(equalTo: preview.bottomAnchor),
            logView.leadingAnchor.constraint(equalTo: preview.leadingAnchor),
            logView.trailingAnchor.constraint(equalTo: preview.trailingAnchor),
            minPreview,
        ])

        figures.font = Theme.mono(14, .semibold)
        figures.textColor = Theme.inkSoft
        figures.textAlignment = .center
        figures.text = "…"
        figures.isUserInteractionEnabled = true   // tap the figures: show / hide the technical log
        figures.addGestureRecognizer(UITapGestureRecognizer(target: self, action: #selector(toggleLog)))

        // manual capture (opened without a link): file label, note, guided | single burst
        manualNote.font = Theme.font(14, .medium)
        manualNote.textColor = Theme.inkSoft
        manualNote.numberOfLines = 0
        manualNote.textAlignment = .center
        field(labelField)
        field(noteField)
        modeControl.selectedSegmentIndex = 0
        modeControl.backgroundColor = Theme.sunken
        modeControl.selectedSegmentTintColor = Theme.surface
        modeControl.setTitleTextAttributes([.font: Theme.font(15, .bold), .foregroundColor: Theme.ink], for: .normal)
        modeControl.heightAnchor.constraint(equalToConstant: 40).isActive = true
        modeControl.addTarget(self, action: #selector(modeChanged), for: .valueChanged)
        manualBox.axis = .vertical
        manualBox.spacing = 8
        for v in [manualNote, labelField, noteField, modeControl] as [UIView] { manualBox.addArrangedSubview(v) }

        captureButton.addTarget(self, action: #selector(startCapture), for: .touchUpInside)
        shareButton.setTitleColor(Theme.ink, for: .normal)
        shareButton.titleLabel?.font = Theme.font(15, .bold)
        shareButton.addTarget(self, action: #selector(shareLast), for: .touchUpInside)

        let stack = UIStackView(arrangedSubviews: [header, titleLabel, helpLabel, card, segments, figures, manualBox,
                                                   captureButton, shareButton])
        stack.axis = .vertical
        stack.spacing = 10
        stack.setCustomSpacing(4, after: header)
        stack.setCustomSpacing(14, after: helpLabel)
        stack.setCustomSpacing(14, after: card)
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        status.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(status)
        closeButton.setImage(UIImage(systemName: "xmark",
                                     withConfiguration: UIImage.SymbolConfiguration(pointSize: 16, weight: .bold)),
                             for: .normal)
        closeButton.tintColor = Theme.ink
        closeButton.backgroundColor = Theme.lightCircle
        closeButton.layer.cornerRadius = 22
        closeButton.addTarget(self, action: #selector(close), for: .touchUpInside)
        closeButton.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(closeButton)
        let g = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            closeButton.widthAnchor.constraint(equalToConstant: 44),
            closeButton.heightAnchor.constraint(equalToConstant: 44),
            closeButton.topAnchor.constraint(equalTo: g.topAnchor, constant: 4),
            closeButton.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -16),
            wash.topAnchor.constraint(equalTo: view.topAnchor),
            wash.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            wash.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            wash.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            stack.topAnchor.constraint(equalTo: g.topAnchor, constant: 4),
            stack.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 16),
            stack.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -16),
            stack.bottomAnchor.constraint(equalTo: g.bottomAnchor, constant: -8),
            status.topAnchor.constraint(equalTo: view.topAnchor),
            status.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            status.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            status.trailingAnchor.constraint(equalTo: view.trailingAnchor),
        ])
    }

    /// Everything that depends on the language or on the link.
    private func applyTexts() {
        chip.text = cfg.wheel == "-" ? tr("manual") : "\(tr("wheel")) \(cfg.wheel)"
        manualNote.text = tr("manualHelp")
        labelField.placeholder = tr("label")
        noteField.placeholder = tr("note")
        modeControl.setTitle(tr("guided"), forSegmentAt: 0)
        modeControl.setTitle(tr("single"), forSegmentAt: 1)
        captureButton.setTitle(tr("scan"), for: .normal)
        shareButton.setTitle(tr("share"), for: .normal)
        let linked = cfg.upload != nil
        manualBox.isHidden = linked
        shareButton.isHidden = linked
        captureButton.isHidden = linked   // opened from the web: it starts and ends by itself, nothing to tap
    }

    private var distanceText: String {
        return "\(Int((cfg.minMM / 10).rounded()))-\(Int((cfg.maxMM / 10).rounded())) cm"
    }

    private func hintText(_ hint: GateHint) -> String {
        switch hint {
        case .ok: return tr("ok")
        case .near: return tr("near")
        case .far: return tr("far")
        case .aim: return tr("aim")
        case .face: return tr("face")
        case .moving: return tr("moving")
        }
    }

    private func showIdle() {
        if let name = savedName {
            titleLabel.text = "\(tr("saved")) ✓"
            helpLabel.text = name
        } else {
            titleLabel.text = tr("title")
            helpLabel.text = String(format: tr("help"), distanceText)
        }
        guidedNow = cfg.upload != nil ? cfg.guided : modeControl.selectedSegmentIndex == 0
        segments.isHidden = !guidedNow
        segments.set(total: cfg.views, done: 0, active: false)
    }

    /// One screen update per few depth frames (main thread).
    private func render(phase: GatePhase, hint: GateHint, seen: Int, centre: Double, validPct: Double, rate: Double,
                        image: UIImage?) {
        if let image = image { preview.image = image }
        let dot = hint == .ok ? "●  " : "○  "
        hintLabel.text = dot + hintText(hint)
        figures.text = String(format: "%.0f mm · %.0f %% · %.0f fps", centre, validPct, rate)
        if countingDown {
            titleLabel.text = tr("place")
            helpLabel.text = String(format: tr("placeHelp"), distanceText)
            return
        }
        switch phase {
        case .idle:
            if captureButton.isEnabled { showIdle() }
        case .waiting:
            titleLabel.text = tr("waiting")
            helpLabel.text = hintText(hint)
        case .burst:
            titleLabel.text = tr("capturing")
            helpLabel.text = tr("taking")
        case .guided:
            titleLabel.text = String(format: tr("view"), min(seen + 1, cfg.views), cfg.views)
            helpLabel.text = (seen > 0 && (hint == .ok || hint == .moving)) ? tr("next") : hintText(hint)
            segments.set(total: cfg.views, done: seen, active: true)
        case .taking:
            titleLabel.text = String(format: tr("view"), max(1, seen), cfg.views)
            helpLabel.text = tr("taking")
            segments.set(total: cfg.views, done: max(0, seen - 1), active: true)
        }
        if phase == .waiting || phase == .burst { segments.isHidden = true }
    }

    @objc private func toggleLog() {
        logView.isHidden = !logView.isHidden
    }

    @objc private func modeChanged() {
        if captureButton.isEnabled && !countingDown { showIdle() }
    }

    func textFieldShouldReturn(_ textField: UITextField) -> Bool {
        textField.resignFirstResponder()
        return true
    }

    private func say(_ text: String) {
        DispatchQueue.main.async {
            self.logView.text = (self.logView.text ?? "") + text + "\n"
            let end = NSRange(location: max(0, self.logView.text.count - 1), length: 1)
            self.logView.scrollRangeToVisible(end)
        }
    }

    // MARK: full-screen states

    private func showSending() {
        status.show(.busy, title: tr("sending"), body: tr("sendingBody"))
    }

    private func showDone() {
        if origin == .inApp {
            // inside the app: the reception page is right behind this screen and is already polling for the answer
            status.show(.good, title: tr("sent"), body: tr("sentBody"))
            let token = captureToken
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) {
                if token == self.captureToken && self.visible { self.close() }
            }
        } else if let back = cfg.back {
            status.show(.good, title: tr("sent"), body: tr("sentBody"),
                        primary: tr("back"), onPrimary: { UIApplication.shared.open(back) },
                        secondary: tr("again"), onSecondary: { [weak self] in self?.scanAgain() })
        } else {
            // iOS gives an app no way to go back to the app that opened it: the ◀ Safari mark at the top left does it
            status.show(.good, title: tr("sent"), body: tr("sentBody"), note: tr("sentNote"),
                        secondary: tr("again"), onSecondary: { [weak self] in self?.scanAgain() })
        }
    }

    private func showFailed(_ detail: String) {
        say("upload failed: \(detail)")
        if origin == .inApp {
            status.show(.bad, title: tr("failed"), body: tr("failedBody"),
                        primary: tr("retry"), onPrimary: { [weak self] in self?.retryUpload() },
                        secondary: tr("backWeb"), onSecondary: { [weak self] in self?.close() })
        } else {
            status.show(.bad, title: tr("failed"), body: tr("failedBody"),
                        primary: tr("retry"), onPrimary: { [weak self] in self?.retryUpload() },
                        secondary: tr("shareFile"), onSecondary: { [weak self] in self?.shareLast() })
        }
    }

    private func showNoDepth() {
        status.show(.info, title: tr("noDepth"), body: tr("noDepthBody"))
    }

    private func showDenied() {
        status.show(.info, title: tr("denied"), body: tr("deniedBody"), primary: tr("settings"), onPrimary: {
            if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) }
        })
    }

    private func scanAgain() {
        status.hide()
        startCapture()
    }

    /// Leaves the scan screen (the shell shows the reception again); whatever was being captured is dropped.
    @objc private func close() {
        captureToken += 1
        countingDown = false
        captureButton.isEnabled = true
        queue.async { self.gate.cancel() }
        onClose?()
    }

    /// Opened by hand from the server panel: the manual capture tool, default values.
    func openManual() {
        captureToken += 1
        cfg = ScanConfig()
        savedName = nil
        status.hide()
        applyTexts()
        showIdle()
    }

    private func retryUpload() {
        guard let file = lastFile, let target = cfg.upload else { return }
        showSending()
        upload(file, to: target, wheel: cfg.wheel)
    }

    // MARK: camera

    private func configure() {
        guard let device = AVCaptureDevice.default(.builtInTrueDepthCamera, for: .video, position: .front) else {
            say("*** NO TrueDepth camera on this device ***")
            DispatchQueue.main.async { self.showNoDepth() }
            return
        }
        deviceName = device.localizedName
        do {
            let input = try AVCaptureDeviceInput(device: device)
            session.beginConfiguration()
            session.sessionPreset = .vga640x480
            guard session.canAddInput(input) else {
                say("cannot add the camera input")
                session.commitConfiguration()
                return
            }
            session.addInput(input)
            if session.canAddOutput(videoOutput) {
                session.addOutput(videoOutput)  // depth is only delivered while video is flowing
                videoOutput.alwaysDiscardsLateVideoFrames = true
                videoOutput.setSampleBufferDelegate(self, queue: queue)   // one colour frame per view (foto=1)
            }
            guard session.canAddOutput(depthOutput) else {
                say("cannot add the depth output")
                session.commitConfiguration()
                return
            }
            session.addOutput(depthOutput)
            depthOutput.isFilteringEnabled = false  // RAW depth: no smoothing, no hole filling
            depthOutput.alwaysDiscardsLateDepthData = true
            depthOutput.setDelegate(self, callbackQueue: queue)
            session.commitConfiguration()

            let formats = device.activeFormat.supportedDepthDataFormats
            var lines: [String] = []
            var best: AVCaptureDevice.Format?
            var bestWidth: Int32 = 0
            for f in formats {
                let type = CMFormatDescriptionGetMediaSubType(f.formatDescription)
                let dim = CMVideoFormatDescriptionGetDimensions(f.formatDescription)
                lines.append("\(fourCC(type)) \(dim.width)x\(dim.height)")
                if type == kCVPixelFormatType_DepthFloat32 && dim.width > bestWidth {
                    best = f
                    bestWidth = dim.width
                }
            }
            if let best = best {
                try device.lockForConfiguration()
                device.activeDepthDataFormat = best
                device.unlockForConfiguration()
            }
            say("\(UIDevice.current.model) \(machine()) iOS \(UIDevice.current.systemVersion) · \(deviceName)")
            say("depth formats: " + lines.joined(separator: ", "))
            configured = true
            if visible { session.startRunning() }   // otherwise viewWillAppear starts it
            say("camera ready (filtering off)")
        } catch {
            say("camera error: \(error.localizedDescription)")
        }
    }

    private func fourCC(_ code: FourCharCode) -> String {
        let bytes = [UInt8((code >> 24) & 255), UInt8((code >> 16) & 255), UInt8((code >> 8) & 255), UInt8(code & 255)]
        return String(bytes: bytes, encoding: .ascii) ?? "\(code)"
    }

    /// Hardware identifier ("iPhone14,7"): the depth calibration differs between models.
    private func machine() -> String {
        var info = utsname()
        uname(&info)
        let bytes = Mirror(reflecting: info.machine).children.compactMap { $0.value as? Int8 }.filter { $0 != 0 }
        return String(bytes: bytes.map { UInt8(bitPattern: $0) }, encoding: .ascii) ?? "?"
    }

    // MARK: frames (depth queue)

    func depthDataOutput(_ output: AVCaptureDepthDataOutput, didOutput depthData: AVDepthData, timestamp: CMTime,
                         connection: AVCaptureConnection) {
        let data = depthData.depthDataType == kCVPixelFormatType_DepthFloat32
            ? depthData : depthData.converting(toDepthDataType: kCVPixelFormatType_DepthFloat32)
        let buffer = data.depthDataMap
        CVPixelBufferLockBaseAddress(buffer, .readOnly)
        let w = CVPixelBufferGetWidth(buffer)
        let h = CVPixelBufferGetHeight(buffer)
        let rowBytes = CVPixelBufferGetBytesPerRow(buffer)
        guard let base = CVPixelBufferGetBaseAddress(buffer) else {
            CVPixelBufferUnlockBaseAddress(buffer, .readOnly)
            return
        }
        var out = [UInt16](repeating: 0, count: w * h)  // 0.1 mm units, 0 = no depth
        var valid = 0
        for y in 0..<h {
            let row = base.advanced(by: y * rowBytes).assumingMemoryBound(to: Float32.self)
            let offset = y * w
            for x in 0..<w {
                let m = row[x]
                if m.isFinite && m > 0.03 && m < 6.0 {
                    out[offset + x] = UInt16(m * 10000.0 + 0.5)
                    valid += 1
                }
            }
        }
        CVPixelBufferUnlockBaseAddress(buffer, .readOnly)

        if calibration.isEmpty, let c = depthData.cameraCalibrationData {
            let k = c.intrinsicMatrix
            let ref = c.intrinsicMatrixReferenceDimensions
            focal = Double(k.columns.0.x) * Double(w) / max(1.0, Double(ref.width))
            calibration = [
                "intrinsics": [Double(k.columns.0.x), Double(k.columns.1.y), Double(k.columns.2.x), Double(k.columns.2.y), 0.0],
                "pre_correction_array": [0.0, 0.0, Double(ref.width), Double(ref.height)],
                "pixel_size_mm": Double(c.pixelSize),
                "accuracy": depthData.depthDataAccuracy == .absolute ? "absolute" : "relative",
                "quality": depthData.depthDataQuality == .high ? "high" : "low",
                "filtered": depthData.isDepthDataFiltered,
                "native_type": fourCC(depthData.depthDataType),
                "device": deviceName,
                "machine": machine(),
            ]
            say("calibration: fx \(k.columns.0.x) fy \(k.columns.1.y) cx \(k.columns.2.x) cy \(k.columns.2.y) "
                + "ref \(Int(ref.width))x\(Int(ref.height)) · accuracy \(calibration["accuracy"] ?? "?") · "
                + "native \(calibration["native_type"] ?? "?")")
        }
        handle(out, valid: valid, w, h, CMTimeGetSeconds(timestamp))
    }

    /// One colour frame per view, taken right when the view starts (same sensor orientation as the depth map).
    func captureOutput(_ output: AVCaptureOutput, didOutput sampleBuffer: CMSampleBuffer,
                       from connection: AVCaptureConnection) {
        guard photoFor >= 0, let buffer = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }
        let index = photoFor
        photoFor = -1
        let image = CIImage(cvPixelBuffer: buffer)
        if let space = CGColorSpace(name: CGColorSpace.sRGB),
           let jpeg = imageContext.jpegRepresentation(of: image, colorSpace: space, options: [:]) {
            photos[index] = jpeg
        }
    }

    /// Every depth frame, from the camera or from the mock source: the gate decides, this keeps what it says.
    private func handle(_ out: [UInt16], valid: Int, _ w: Int, _ h: Int, _ t: Double) {
        if lastTime > 0 && t > lastTime {
            fps = 0.8 * fps + 0.2 / (t - lastTime)
        }
        lastTime = t
        counter += 1

        let stats = frameStats(out, w, h, focal: focal, valid: valid)
        let step = gate.feed(stats, at: t)
        if step.newView {
            let index = gate.views.count - 1
            if gate.cfg.photo { photoFor = index }
            if let g = motionManager.deviceMotion?.gravity { gravity[index] = [g.x, g.y, g.z] }
        }
        if step.record {
            frames.append(out.withUnsafeBufferPointer { Data(buffer: $0) })
            stamps.append(t)
            if step.tag >= 0 { tags.append(step.tag) }
        }
        switch step.sound {
        case .tick:
            AudioServicesPlaySystemSound(1103)
        case .view:
            AudioServicesPlaySystemSound(1113)
            AudioServicesPlaySystemSound(1519)
        case .end:
            AudioServicesPlaySystemSound(1114)
            AudioServicesPlaySystemSound(kSystemSoundID_Vibrate)
        case .none:
            break
        }
        if step.finished {
            let grabbed = frames
            let times = stamps
            let marks = tags
            let seen = gate.views
            let pictures = photos
            let downs = gravity
            let label = pendingLabel
            let note = pendingNote
            let cal = calibration
            let used = gate.cfg
            frames = []
            stamps = []
            tags = []
            photos = [:]
            gravity = [:]
            DispatchQueue.main.async {
                if used.upload != nil { self.showSending() }
            }
            DispatchQueue.global(qos: .userInitiated).async {
                self.save(grabbed, times, w, h, label, note, cal, marks, seen, pictures, downs, used)
            }
        }

        if counter % 3 == 0 || step.record {
            let image = counter % 3 == 0 ? depthImage(out, w, h, centre: stats.centreMM) : nil
            let phase = gate.phase
            let hint = gate.hint
            let seen = gate.views.count
            let rate = fps
            DispatchQueue.main.async {
                self.render(phase: phase, hint: hint, seen: seen, centre: stats.centreMM, validPct: stats.validPct,
                            rate: rate, image: image)
            }
        }
    }

    /// Grey preview: ±25 mm around the centre distance (near = bright); no depth = the sunken surface colour.
    private func depthImage(_ d: [UInt16], _ w: Int, _ h: Int, centre: Double) -> UIImage? {
        var rgba = [UInt8](repeating: 255, count: w * h * 4)
        let c = centre * 10.0
        for i in 0..<(w * h) {
            let v = d[i]
            if v == 0 {
                rgba[4 * i] = 0x35
                rgba[4 * i + 1] = 0x36
                rgba[4 * i + 2] = 0x3a
            } else {
                let s = max(0.0, min(1.0, (c + 250.0 - Double(v)) / 500.0))
                let g = UInt8(40.0 + s * 215.0)
                rgba[4 * i] = g
                rgba[4 * i + 1] = g
                rgba[4 * i + 2] = g
            }
        }
        let space = CGColorSpaceCreateDeviceRGB()
        guard let provider = CGDataProvider(data: Data(rgba) as CFData),
              let cg = CGImage(width: w, height: h, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: w * 4,
                               space: space, bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipLast.rawValue),
                               provider: provider, decode: nil, shouldInterpolate: false, intent: .defaultIntent)
        else { return nil }
        return UIImage(cgImage: cg, scale: 1, orientation: .right)
    }

    // MARK: opened from the web app

    func openedFromWeb(_ url: URL) {
        captureToken += 1
        cfg = ScanConfig.parse(url)
        if !cfg.lang.isEmpty { tr = Strings(lang: cfg.lang) }
        countingDown = false
        captureButton.isEnabled = true
        savedName = nil
        status.hide()
        applyTexts()
        showIdle()
        say("link: \(url.absoluteString)")
        guard cfg.upload != nil else { return }   // a link without a drop box only sets the values: manual capture
        // camera session may still be starting on a cold launch: give it a moment, then the countdown
        let token = captureToken
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) {
            if token == self.captureToken { self.startCapture() }
        }
    }

    private func upload(_ file: URL, to target: URL, wheel: String) {
        let boundary = "rodi-\(UUID().uuidString)"
        var req = URLRequest(url: target)
        req.httpMethod = "POST"
        req.timeoutInterval = 60
        req.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        var body = Data()
        func add(_ s: String) { body.append(s.data(using: .utf8)!) }
        add("--\(boundary)\r\nContent-Disposition: form-data; name=\"posicion\"\r\n\r\n\(wheel)\r\n")
        add("--\(boundary)\r\nContent-Disposition: form-data; name=\"escaneo\"; filename=\"\(file.lastPathComponent)\"\r\n")
        add("Content-Type: application/octet-stream\r\n\r\n")
        body.append((try? Data(contentsOf: file)) ?? Data())
        add("\r\n--\(boundary)--\r\n")
        say(String(format: "sending %.1f MB to %@", Double(body.count) / 1e6, target.host ?? "?"))
        let began = Date()
        URLSession.shared.uploadTask(with: req, from: body) { _, resp, err in
            let code = (resp as? HTTPURLResponse)?.statusCode ?? 0
            DispatchQueue.main.async {
                if err == nil && code == 200 {
                    AudioServicesPlaySystemSound(1407)
                    self.say(String(format: "sent in %.1f s", Date().timeIntervalSince(began)))
                    self.showDone()
                } else {
                    self.showFailed("\(code) \(err?.localizedDescription ?? "")")
                }
            }
        }.resume()
    }

    // MARK: capture + save

    @objc private func startCapture() {
        view.endEditing(true)
        var used = cfg
        if used.upload == nil { used.guided = modeControl.selectedSegmentIndex == 0 }
        var label = (labelField.text ?? "").trimmingCharacters(in: .whitespaces)
        label = String(label.map { $0.isLetter || $0.isNumber || $0 == "_" || $0 == "-" ? $0 : "_" })
        if label.isEmpty { label = used.wheel == "-" ? "TD" : used.wheel }
        let note = noteField.text ?? ""
        captureButton.isEnabled = false
        savedName = nil
        countingDown = true
        guidedNow = used.guided
        segments.isHidden = !guidedNow
        segments.set(total: used.views, done: 0, active: false)
        titleLabel.text = tr("place")
        helpLabel.text = String(format: tr("placeHelp"), distanceText)
        captureToken += 1
        let token = captureToken
        DispatchQueue.main.asyncAfter(deadline: .now() + used.countdown) {
            guard token == self.captureToken else { return }
            self.countingDown = false
            self.queue.async {   // the start beep sounds when the gate opens (ScanGate.feed)
                self.pendingLabel = label
                self.pendingNote = note
                self.frames = []
                self.stamps = []
                self.tags = []
                self.photos = [:]
                self.gravity = [:]
                self.photoFor = -1
                self.gate.cfg = used
                self.gate.arm()
            }
        }
    }

    private func save(_ grabbed: [Data], _ times: [Double], _ w: Int, _ h: Int, _ label: String, _ note: String,
                      _ cal: [String: Any], _ marks: [Int], _ seen: [[Double]], _ pictures: [Int: Data],
                      _ downs: [Int: [Double]], _ used: ScanConfig) {
        var saved: URL?
        do {
            var caps: [[String: Any]] = []
            caps.reserveCapacity(grabbed.count)
            for (i, f) in grabbed.enumerated() {
                var mapa: [String: Any] = ["t": times[i] * 1000.0, "ancho": w, "alto": h, "raw_to_m": 0.0001,
                                           "formato": "luminance-alpha", "rafaga": true,
                                           "datos_b64": f.base64EncodedString()]
                if i < marks.count { mapa["vista"] = marks[i] }   // guided scan: which view this frame belongs to
                caps.append(["mapa": mapa])
            }
            let iso = ISO8601DateFormatter().string(from: Date())
            var doc: [String: Any] = [
                "dispositivo": "\(UIDevice.current.model) iOS \(UIDevice.current.systemVersion) rodidepth/3 \(machine())",
                "etiqueta": ["neumatico": label, "rueda": used.wheel, "nota": note, "fecha": iso],
                "camara": cal,
                "config": used.echo,
                "capturas": caps,
            ]
            if !marks.isEmpty && !seen.isEmpty {
                var list: [[String: Any]] = []
                for (i, v) in seen.enumerated() {
                    var entry: [String: Any] = ["inclinacion_x": v[0], "inclinacion_y": v[1], "distancia_mm": v[2]]
                    if let down = downs[i] { entry["gravedad"] = down }
                    list.append(entry)
                }
                doc["vistas"] = list
            }
            if !pictures.isEmpty {
                var list: [[String: Any]] = []
                for index in pictures.keys.sorted() {
                    if let jpeg = pictures[index] {
                        list.append(["vista": index, "jpeg_b64": jpeg.base64EncodedString()])
                    }
                }
                doc["fotos"] = list
            }
            let json = try JSONSerialization.data(withJSONObject: doc)
            let packed = try (json as NSData).compressed(using: .zlib) as Data  // raw DEFLATE (zlib.decompress(d, -15))
            let stamp = DateFormatter()
            stamp.dateFormat = "HHmmss"
            let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            let url = dir.appendingPathComponent("\(label)_td_\(stamp.string(from: Date())).json.zz")
            try packed.write(to: url)
            saved = url
            let span = times.count > 1 ? times[times.count - 1] - times[0] : 0
            say(String(format: "SAVED %@ · %d frames %dx%d in %.1f s · %.1f MB", url.lastPathComponent, grabbed.count,
                       w, h, span, Double(packed.count) / 1e6)
                + (marks.isEmpty ? "" : " · \(seen.count) views · \(pictures.count) photos"))
        } catch {
            say("SAVE FAILED: \(error.localizedDescription)")
        }
        DispatchQueue.main.async {
            self.captureButton.isEnabled = true
            if let url = saved {
                self.lastFile = url
                if let target = used.upload {
                    self.upload(url, to: target, wheel: used.wheel)
                } else {
                    self.savedName = url.lastPathComponent
                    self.showIdle()
                }
            } else if used.upload != nil {
                self.showFailed("save failed")
            }
        }
    }

    @objc private func shareLast() {
        guard let url = lastFile else {
            helpLabel.text = tr("nothing")
            return
        }
        present(UIActivityViewController(activityItems: [url], applicationActivities: nil), animated: true)
    }

    // MARK: mock source (simulator, CI screenshots)

    private func startMock() {
        say("mock state: \(mock)")
        switch mock {
        case "uploading":
            showSending()
        case "done":
            showDone()
        case "error":
            showFailed("mock")
        case "nodepth":
            showNoDepth()
        case "denied":
            showDenied()
        case "scan":
            // the web app's link, with the timeouts stretched so the scan stays at 2 of 5 views for the screenshot
            let link = "rodidepth://capturar?rueda=DI&subir=http%3A%2F%2F127.0.0.1%3A9%2Fapi%2Fescaneo%2Fmock"
                + "&cuenta=0&pausa=999&total=999&espera=999"
            startMockSource(hold: 2)
            if let url = URL(string: link) { openedFromWeb(url) }
        case "web", "setup":
            startMockSource(hold: 5)   // the scan opened inside the shell by the page: a view every second
        default:
            startMockSource(hold: 0)
        }
    }

    /// Feeds one recorded depth frame (Resources/mock.bin: uint32 width, uint32 height, uint16 samples; a synthetic
    /// tread when the file is not bundled) through `handle` 12 times a second. The frame is tilted 4° further for
    /// every view already taken, until `hold` views: what a hand does between views.
    private func startMockSource(hold: Int) {
        var w = 640
        var h = 480
        var base: [UInt16] = []
        if let url = Bundle.main.url(forResource: "mock", withExtension: "bin"), let data = try? Data(contentsOf: url),
           data.count > 8 {
            let b = [UInt8](data.prefix(8))
            let fw = Int(b[0]) | Int(b[1]) << 8 | Int(b[2]) << 16 | Int(b[3]) << 24
            let fh = Int(b[4]) | Int(b[5]) << 8 | Int(b[6]) << 16 | Int(b[7]) << 24
            if fw > 20 && fh > 20 && data.count >= 8 + fw * fh * 2 {
                w = fw
                h = fh
                base = [UInt16](repeating: 0, count: w * h)
                let end = 8 + fw * fh * 2
                _ = base.withUnsafeMutableBufferPointer { data.copyBytes(to: $0, from: 8..<end) }
            }
        }
        if base.isEmpty {
            base = [UInt16](repeating: 0, count: w * h)
            for y in 0..<h {
                let bend = Double((y - h / 2) * (y - h / 2)) * 0.004
                for x in 0..<w {
                    let groove = (x % 110) >= 40 && (x % 110) < 58
                    base[y * w + x] = UInt16(2000.0 + bend + (groove ? 60.0 : 0.0))
                }
            }
        }
        let fx = 420.0 * Double(w) / 640.0
        let began = Date()
        let frame = base
        let width = w
        let height = h
        mockTimer = Timer.scheduledTimer(withTimeInterval: 1.0 / 12.0, repeats: true) { [weak self] _ in
            guard let self = self else { return }
            let t = Date().timeIntervalSince(began) + 1.0
            self.queue.async {
                self.focal = fx
                let seen = self.gate.views.count
                let stepIndex = hold > 0 ? min(seen, hold - 1) : 0
                let slope = tan(Double(stepIndex) * 4.0 * Double.pi / 180.0) * (200.0 / fx) * 10.0
                var out = frame
                var valid = 0
                for y in 0..<height {
                    let row = y * width
                    for x in 0..<width {
                        let v = frame[row + x]
                        if v > 0 {
                            valid += 1
                            if slope != 0 {
                                let shifted = Double(v) + Double(x - width / 2) * slope
                                out[row + x] = UInt16(max(1.0, min(65000.0, shifted)))
                            }
                        }
                    }
                }
                self.handle(out, valid: valid, width, height, t)
            }
        }
    }
}
