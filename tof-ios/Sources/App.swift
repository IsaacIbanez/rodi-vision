import AVFoundation
import AudioToolbox
import UIKit

// Rodi Depth — raw TrueDepth capture (role tof, D-034).
// Reads the iPhone's front TrueDepth camera (Face ID sensor) with filtering OFF and saves N consecutive depth frames
// + the camera calibration as a deflate-compressed JSON (same shape as escaneo.html / tof-android):
//   {dispositivo, etiqueta, camara:{intrinsics, pre_correction_array, …}, capturas:[{mapa:{ancho, alto, raw_to_m,
//    formato:"luminance-alpha" (uint16 LE, 0.1 mm units, 0 = no depth), rafaga:true, datos_b64}}]}
// The screen faces away from the user while scanning, so the capture is guided by sound: 3 s after the tap it waits
// until the tread is at 17-23 cm (a tick every half second while it is not, T-182), beeps, records, and beeps again.

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.rootViewController = CaptureViewController()
        w.makeKeyAndVisible()
        window = w
        application.isIdleTimerDisabled = true
        return true
    }

    /// rodidepth://capturar?rueda=DI&subir=<server>/api/escaneo/<token> (from the web app's "Escaneig 3D" button)
    func application(_ app: UIApplication, open url: URL, options: [UIApplication.OpenURLOptionsKey: Any] = [:]) -> Bool {
        (window?.rootViewController as? CaptureViewController)?.openedFromWeb(url)
        return true
    }
}

final class CaptureViewController: UIViewController, AVCaptureDepthDataOutputDelegate, UITextFieldDelegate {
    private let session = AVCaptureSession()
    private let queue = DispatchQueue(label: "cat.rodi.depth")
    private let depthOutput = AVCaptureDepthDataOutput()
    private let videoOutput = AVCaptureVideoDataOutput()

    private let preview = UIImageView()
    private let live = UILabel()
    private let labelField = UITextField()
    private let noteField = UITextField()
    private let framesField = UITextField()
    private let modeControl = UISegmentedControl(items: ["Guided multi-view", "Single burst"])
    private let captureButton = UIButton(type: .system)
    private let shareButton = UIButton(type: .system)
    private let logView = UITextView()

    // state owned by the depth queue
    private var wanted = 0
    private var armed = false        // countdown over: the burst starts as soon as the distance is right
    private var target = 0           // frames to record once it starts
    private var waited = 0           // frames spent waiting for the right distance
    private var steady = 0           // consecutive frames at the right distance
    private static let minMM = 165.0 // the real tyre captures that measured well were taken at 172-210 mm …
    private static let maxMM = 230.0 // … and beyond 23 cm a groove gets too few depth samples
    // guided multi-view scan (D-044, T-187): the app takes a short burst by itself every time the view is good and
    // NEW, like enrolling a fingerprint; a view = how the tread is tilted against the phone (plane through the
    // depth map), which changes when the phone tilts and when it slides round the tyre
    private var multi = false            // this capture is a guided multi-view scan
    private var tags: [Int] = []         // view index of every recorded frame
    private var views: [[Double]] = []   // accepted views: [tilt x °, tilt y °, distance mm]
    private var viewLeft = 0             // frames still to record in the current view
    private var sessionStart = 0.0
    private var lastView = 0.0           // when the last view was completed (or the session started)
    private var lastTilt = [0.0, 0.0, 0.0]
    private var motion = 99.0            // smoothed change of the view per frame; below 1 = steady enough
    private var focal = 0.0              // fx in depth-map pixels
    private static let viewFrames = 10
    private static let maxViews = 5
    private var frames: [Data] = []
    private var stamps: [Double] = []
    private var pendingLabel = "TD"
    private var pendingNote = ""
    private var calibration: [String: Any] = [:]
    private var lastTime = 0.0
    private var fps = 0.0
    private var counter = 0
    private var deviceName = ""

    private var lastFile: URL?
    private var uploadURL: URL?      // set when opened from the web app: the scan is POSTed there after saving
    private var uploadWheel = "-"

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black
        buildUI()
        AVCaptureDevice.requestAccess(for: .video) { granted in
            if granted {
                self.queue.async { self.configure() }
            } else {
                self.say("Camera permission denied (Settings > Rodi Depth > Camera).")
            }
        }
    }

    // MARK: UI

    private func field(_ f: UITextField, _ placeholder: String, numeric: Bool = false) {
        f.placeholder = placeholder
        f.borderStyle = .roundedRect
        f.autocorrectionType = .no
        f.autocapitalizationType = .none
        f.keyboardType = numeric ? .numberPad : .asciiCapable
        f.returnKeyType = .done
        f.delegate = self
        f.backgroundColor = .white
        f.textColor = .black
    }

    private func buildUI() {
        preview.contentMode = .scaleAspectFit
        preview.backgroundColor = UIColor(white: 0.12, alpha: 1)
        preview.heightAnchor.constraint(equalToConstant: 300).isActive = true
        live.textColor = .white
        live.textAlignment = .center
        live.font = .monospacedDigitSystemFont(ofSize: 16, weight: .semibold)
        live.numberOfLines = 2
        live.text = "…"
        field(labelField, "File label: CAL01, R03_DI_r1 …")
        field(noteField, "Note: flat | step 3.8 | slot 8x3 | free text")
        field(framesField, "Frames", numeric: true)
        framesField.text = "60"
        modeControl.selectedSegmentIndex = 0
        modeControl.backgroundColor = .darkGray
        modeControl.selectedSegmentTintColor = .systemGreen
        captureButton.setTitle("CAPTURE (3 s, then waits for 17-23 cm)", for: .normal)
        captureButton.titleLabel?.font = .boldSystemFont(ofSize: 22)
        captureButton.backgroundColor = .systemGreen
        captureButton.setTitleColor(.white, for: .normal)
        captureButton.layer.cornerRadius = 10
        captureButton.heightAnchor.constraint(equalToConstant: 56).isActive = true
        captureButton.addTarget(self, action: #selector(startCapture), for: .touchUpInside)
        shareButton.setTitle("Share last file", for: .normal)
        shareButton.setTitleColor(.systemYellow, for: .normal)
        shareButton.addTarget(self, action: #selector(shareLast), for: .touchUpInside)
        logView.isEditable = false
        logView.backgroundColor = .black
        logView.textColor = .lightGray
        logView.font = .monospacedSystemFont(ofSize: 11, weight: .regular)
        let stack = UIStackView(arrangedSubviews: [preview, live, labelField, noteField, framesField, modeControl,
                                                   captureButton,
                                                   shareButton, logView])
        stack.axis = .vertical
        stack.spacing = 8
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        let g = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: g.topAnchor, constant: 8),
            stack.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 12),
            stack.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -12),
            stack.bottomAnchor.constraint(equalTo: g.bottomAnchor, constant: -8),
        ])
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

    // MARK: camera

    private func configure() {
        guard let device = AVCaptureDevice.default(.builtInTrueDepthCamera, for: .video, position: .front) else {
            say("*** NO TrueDepth camera on this device ***")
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
            say("\(UIDevice.current.model) iOS \(UIDevice.current.systemVersion) · \(deviceName)")
            say("depth formats: " + lines.joined(separator: ", "))
            session.startRunning()
            say("streaming (filtering off)")
        } catch {
            say("camera error: \(error.localizedDescription)")
        }
    }

    private func fourCC(_ code: FourCharCode) -> String {
        let bytes = [UInt8((code >> 24) & 255), UInt8((code >> 16) & 255), UInt8((code >> 8) & 255), UInt8(code & 255)]
        return String(bytes: bytes, encoding: .ascii) ?? "\(code)"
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

        let t = CMTimeGetSeconds(timestamp)
        if lastTime > 0 && t > lastTime {
            fps = 0.8 * fps + 0.2 / (t - lastTime)
        }
        lastTime = t
        counter += 1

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
            ]
            say("calibration: fx \(k.columns.0.x) fy \(k.columns.1.y) cx \(k.columns.2.x) cy \(k.columns.2.y) "
                + "ref \(Int(ref.width))x\(Int(ref.height)) · accuracy \(calibration["accuracy"] ?? "?") · "
                + "native \(calibration["native_type"] ?? "?")")
        }

        // centre distance: median of the central 11x11 valid samples
        var centre: [UInt16] = []
        centre.reserveCapacity(121)
        for y in (h / 2 - 5)...(h / 2 + 5) {
            for x in (w / 2 - 5)...(w / 2 + 5) {
                let v = out[y * w + x]
                if v > 0 { centre.append(v) }
            }
        }
        centre.sort()
        let centreMM = centre.isEmpty ? 0.0 : Double(centre[centre.count / 2]) / 10.0

        let validPct = 100 * valid / max(1, w * h)
        let near = centreMM > 0 && centreMM < CaptureViewController.minMM
        let far = centreMM == 0 || centreMM > CaptureViewController.maxMM
        // 45 %: a loose tyre against a far background fills ~60 % of the map at 20-23 cm (ray-cast check, T-187)
        let placed = !near && !far && validPct >= 45

        // how the tread is tilted against the phone, and how fast that is changing
        let tilt = planeTilt(out, w, h)
        let tx = tilt?[0] ?? 99.0
        let ty = tilt?[1] ?? 99.0
        if let now = tilt {
            let turned = abs(now[0] - lastTilt[0]) + abs(now[1] - lastTilt[1])
            let moved = abs(now[2] - lastTilt[2])
            motion = 0.7 * motion + 0.3 * (turned / 0.4 + moved / 1.5)   // limits: 0.4 ° and 1.5 mm per frame
            lastTilt = now
        } else {
            motion = 99.0
        }
        let frontal = abs(tx) <= 20.0 && abs(ty) <= 20.0

        // guided multi-view scan: a 10-frame burst for every good view that is new; ends by itself
        if armed && multi {
            waited += 1
            let idle = t - lastView
            if viewLeft > 0 {
                frames.append(out.withUnsafeBufferPointer { Data(buffer: $0) })
                stamps.append(t)
                tags.append(views.count - 1)
                viewLeft -= 1
                if viewLeft == 0 {
                    lastView = t
                    AudioServicesPlaySystemSound(1113)
                    AudioServicesPlaySystemSound(1519)
                    if views.count >= CaptureViewController.maxViews {
                        finishMulti(w, h)
                    }
                }
            } else if views.isEmpty && idle > 10.0 {
                multi = false   // never well placed: plain burst, the gate below starts it at once
            } else if !views.isEmpty && (idle > 6.0 || t - sessionStart > 30.0) {
                finishMulti(w, h)
            } else if placed && frontal && motion < 1.0 && (views.isEmpty || idle > 0.5) && isNewView(tx, ty) {
                views.append([tx, ty, centreMM])
                viewLeft = CaptureViewController.viewFrames
            } else if !(placed && frontal) && waited % 15 == 0 {
                AudioServicesPlaySystemSound(1103)
            }
        }
        let guided = armed && multi
        let seenViews = views.count
        let taking = viewLeft > 0

        // distance gate: start once the phone has been well placed for 8 frames, or after 6 s anyway
        if armed && !multi {
            waited += 1
            steady = placed ? steady + 1 : 0
            if steady >= 8 || waited >= 180 {
                armed = false
                frames = []
                stamps = []
                wanted = target
                AudioServicesPlaySystemSound(1113)
            } else if !placed && waited % 15 == 0 {
                AudioServicesPlaySystemSound(1103)
            }
        }
        let waiting = armed

        var recording = 0
        let total = wanted
        if wanted > 0 {
            frames.append(out.withUnsafeBufferPointer { Data(buffer: $0) })
            stamps.append(t)
            recording = frames.count
            if frames.count >= wanted {
                let grabbed = frames
                let times = stamps
                let label = pendingLabel
                let note = pendingNote
                let cal = calibration
                frames = []
                stamps = []
                wanted = 0
                AudioServicesPlaySystemSound(1114)
                AudioServicesPlaySystemSound(kSystemSoundID_Vibrate)
                DispatchQueue.global(qos: .userInitiated).async {
                    self.save(grabbed, times, w, h, label, note, cal)
                }
            }
        }

        if counter % 3 == 0 || recording > 0 {
            let image = counter % 3 == 0 ? depthImage(out, w, h, centre: centreMM) : nil
            var hint = "distance OK (17-23 cm)"
            if near {
                hint = "TOO CLOSE: move back to 17-23 cm"
            } else if far {
                hint = "TOO FAR: move closer, 17-23 cm"
            } else if !placed {
                hint = "aim at the tread"
            }
            var second = hint
            if recording > 0 {
                second = "REC \(recording)/\(total) — HOLD STILL"
            } else if guided {
                var what = "move or tilt a little for the next view"
                if taking {
                    what = "taking it, steady"
                } else if !placed {
                    what = hint
                } else if !frontal {
                    what = "face the tread"
                }
                second = "VIEW \(seenViews)/\(CaptureViewController.maxViews) — " + what
            } else if waiting {
                second = "WAITING — " + hint
            }
            let text = String(format: "centre %.1f mm · valid %d %% · %.0f fps", centreMM, validPct, fps) + "\n" + second
            let colour: UIColor = placed ? .systemGreen : .systemOrange
            DispatchQueue.main.async {
                if let image = image { self.preview.image = image }
                self.live.text = text
                self.live.textColor = colour
            }
        }
    }

    /// Least-squares plane z = a·X + b·Y + c through the central half of the depth map (every 8th sample, camera
    /// millimetres): [tilt about the vertical axis °, tilt about the horizontal axis °, distance at the centre mm].
    private func planeTilt(_ d: [UInt16], _ w: Int, _ h: Int) -> [Double]? {
        let f = focal > 0 ? focal : 0.657 * Double(w)
        var sxx = 0.0
        var sxy = 0.0
        var sx = 0.0
        var syy = 0.0
        var sy = 0.0
        var sxz = 0.0
        var syz = 0.0
        var sz = 0.0
        var n = 0.0
        var y = h / 4
        while y < 3 * h / 4 {
            var x = w / 4
            while x < 3 * w / 4 {
                let v = d[y * w + x]
                if v > 0 {
                    let z = Double(v) / 10.0
                    let px = (Double(x) - Double(w) / 2.0) * z / f
                    let py = (Double(y) - Double(h) / 2.0) * z / f
                    sxx += px * px
                    sxy += px * py
                    sx += px
                    syy += py * py
                    sy += py
                    sxz += px * z
                    syz += py * z
                    sz += z
                    n += 1.0
                }
                x += 8
            }
            y += 8
        }
        if n < 200.0 { return nil }
        // normal equations [sxx sxy sx; sxy syy sy; sx sy n] · [a b c] = [sxz syz sz], by Cramer's rule
        let m1 = syy * n - sy * sy
        let m2 = sxy * n - sy * sx
        let m3 = sxy * sy - syy * sx
        let det = sxx * m1 - sxy * m2 + sx * m3
        if abs(det) < 1e-6 { return nil }
        let a1 = syz * n - sy * sz
        let a2 = syz * sy - syy * sz
        let b2 = sxy * sz - syz * sx
        let a = (sxz * m1 - sxy * a1 + sx * a2) / det
        let b = (sxx * a1 - sxz * m2 + sx * b2) / det
        let c = (sxz * m3 - sxx * a2 - sxy * b2) / det
        return [atan(a) * 180.0 / Double.pi, atan(b) * 180.0 / Double.pi, c]
    }

    /// A view is new when the tread is tilted at least 3° away from every view already taken (a 15 mm slide round
    /// the tyre or a small turn of the wrist; ray-cast check: 10 mm = 2.0°, 20 mm = 4.0°, still phone 0.03°); views further than
    /// 12° from the first one are not taken (a groove seen from the side reads shallow).
    private func isNewView(_ tx: Double, _ ty: Double) -> Bool {
        guard let first = views.first else { return true }
        if abs(tx - first[0]) > 12.0 || abs(ty - first[1]) > 12.0 { return false }
        for v in views {
            let dx = tx - v[0]
            let dy = ty - v[1]
            if (dx * dx + dy * dy).squareRoot() < 3.0 { return false }
        }
        return true
    }

    /// End of a guided scan (depth queue): every view goes into ONE file, each frame tagged with its view.
    private func finishMulti(_ w: Int, _ h: Int) {
        armed = false
        multi = false
        let grabbed = frames
        let times = stamps
        let marks = tags
        let seen = views
        let label = pendingLabel
        let note = pendingNote
        let cal = calibration
        frames = []
        stamps = []
        tags = []
        views = []
        viewLeft = 0
        AudioServicesPlaySystemSound(1114)
        AudioServicesPlaySystemSound(kSystemSoundID_Vibrate)
        DispatchQueue.global(qos: .userInitiated).async {
            self.save(grabbed, times, w, h, label, note, cal, marks, seen)
        }
    }

    /// Grey preview: ±25 mm around the centre distance (near = bright), red = no depth.
    private func depthImage(_ d: [UInt16], _ w: Int, _ h: Int, centre: Double) -> UIImage? {
        var rgba = [UInt8](repeating: 255, count: w * h * 4)
        let c = centre * 10.0
        for i in 0..<(w * h) {
            let v = d[i]
            if v == 0 {
                rgba[4 * i] = 90
                rgba[4 * i + 1] = 0
                rgba[4 * i + 2] = 0
            } else {
                let s = max(0.0, min(1.0, (c + 250.0 - Double(v)) / 500.0))
                let g = UInt8(s * 255.0)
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
        let items = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? []
        let value = { (k: String) in items.first { $0.name == k }?.value }
        let wheel = (value("rueda") ?? "-").uppercased()
        uploadWheel = ["DI", "DD", "TI", "TD"].contains(wheel) ? wheel : "-"
        uploadURL = value("subir").flatMap { URL(string: $0) }
        labelField.text = uploadWheel == "-" ? "TD" : uploadWheel
        modeControl.selectedSegmentIndex = value("modo") == "simple" ? 1 : 0   // guided multi-view unless asked
        say("Opened from Rodi Vision · wheel \(uploadWheel) · the scan will be sent to the app")
        // camera session may still be starting on a cold launch: give it a moment, then the usual 3 s countdown
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { self.startCapture() }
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
        say("sending the scan to Rodi Vision…")
        URLSession.shared.uploadTask(with: req, from: body) { _, resp, err in
            let code = (resp as? HTTPURLResponse)?.statusCode ?? 0
            DispatchQueue.main.async {
                // `live` is rewritten by every depth frame, so the outcome goes in an alert that stays on screen
                let ok = err == nil && code == 200
                if ok {
                    AudioServicesPlaySystemSound(1407)
                    self.say("sent to Rodi Vision (wheel \(wheel)). Go back to Safari: the result is there.")
                    self.uploadURL = nil
                } else {
                    self.say("upload failed (\(code) \(err?.localizedDescription ?? "")): share the file instead")
                }
                let alert = UIAlertController(
                    title: ok ? "Enviat ✓" : "No s'ha pogut enviar",
                    message: ok ? "Torna a Safari (◀ a dalt a l'esquerra): el resultat ja hi és."
                                : "Comparteix el fitxer amb «Share last file» o torna-ho a provar.",
                    preferredStyle: .alert)
                alert.addAction(UIAlertAction(title: "OK", style: .default))
                self.present(alert, animated: true)
            }
        }.resume()
    }

    // MARK: capture + save

    @objc private func startCapture() {
        view.endEditing(true)
        let n = max(1, min(300, Int(framesField.text ?? "") ?? 60))
        var label = (labelField.text ?? "").trimmingCharacters(in: .whitespaces)
        label = String(label.map { $0.isLetter || $0.isNumber || $0 == "_" || $0 == "-" ? $0 : "_" })
        if label.isEmpty { label = "TD" }
        let note = noteField.text ?? ""
        let guidedScan = modeControl.selectedSegmentIndex == 0
        captureButton.isEnabled = false
        captureButton.backgroundColor = .systemGray
        live.text = "starting in 3 s — place the phone"
        DispatchQueue.main.asyncAfter(deadline: .now() + 3.0) {
            self.queue.async {   // the start beep sounds when the distance gate opens (depthDataOutput)
                self.pendingLabel = label
                self.pendingNote = note
                self.frames = []
                self.stamps = []
                self.target = n
                self.waited = 0
                self.steady = 0
                self.multi = guidedScan
                self.tags = []
                self.views = []
                self.viewLeft = 0
                self.sessionStart = self.lastTime
                self.lastView = self.lastTime
                self.armed = true
            }
        }
    }

    private func save(_ grabbed: [Data], _ times: [Double], _ w: Int, _ h: Int, _ label: String, _ note: String,
                      _ cal: [String: Any], _ marks: [Int] = [], _ seen: [[Double]] = []) {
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
                "dispositivo": "\(UIDevice.current.model) iOS \(UIDevice.current.systemVersion) rodidepth/2",
                "etiqueta": ["neumatico": label, "rueda": "-", "nota": note, "fecha": iso],
                "camara": cal,
                "capturas": caps,
            ]
            if !seen.isEmpty {
                doc["vistas"] = seen.map { ["inclinacion_x": $0[0], "inclinacion_y": $0[1], "distancia_mm": $0[2]] }
            }
            let json = try JSONSerialization.data(withJSONObject: doc)
            let packed = try (json as NSData).compressed(using: .zlib) as Data  // raw DEFLATE (zlib.decompress(d, -15))
            let stamp = DateFormatter()
            stamp.dateFormat = "HHmmss"
            let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            let url = dir.appendingPathComponent("\(label)_td_\(stamp.string(from: Date())).json.zz")
            try packed.write(to: url)
            let span = times.count > 1 ? times[times.count - 1] - times[0] : 0
            say(String(format: "SAVED %@ · %d frames %dx%d in %.1f s · %.1f MB", url.lastPathComponent, grabbed.count,
                       w, h, span, Double(packed.count) / 1e6) + (seen.isEmpty ? "" : " · \(seen.count) views"))
            DispatchQueue.main.async {
                self.lastFile = url
                if let target = self.uploadURL { self.upload(url, to: target, wheel: self.uploadWheel) }
            }
        } catch {
            say("SAVE FAILED: \(error.localizedDescription)")
        }
        DispatchQueue.main.async {
            self.captureButton.isEnabled = true
            self.captureButton.backgroundColor = .systemGreen
        }
    }

    @objc private func shareLast() {
        guard let url = lastFile else {
            say("nothing captured yet")
            return
        }
        present(UIActivityViewController(activityItems: [url], applicationActivities: nil), animated: true)
    }
}
