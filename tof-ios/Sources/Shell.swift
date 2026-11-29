import UIKit
import WebKit

// The integrated app (D-050, T-209): the Rodi Vision reception flow — the web app, served by the demo server —
// runs inside this shell, and its "3D scan" button opens the native guided Face ID scan in the same app:
// the rodidepth://capturar link the web app navigates to is intercepted here, the scan is shown over the web view,
// uploads to the drop box of the link and gives the screen back to the same page, which is still polling for the
// answer. No Safari, no app switching. The same links coming from Safari keep working (AppDelegate → `handle`).
//
// The server address changes whenever the tunnel restarts, so it is never compiled in: asked on the first start,
// changed from the panel (shake the phone, or automatically when the page cannot be loaded) and set by a link:
//   rodidepth://servidor?url=https%3A%2F%2F<host>
final class ShellViewController: UIViewController, WKNavigationDelegate, WKUIDelegate, UITextFieldDelegate {
    static let serverKey = "servidor"   // UserDefaults; `-servidor <url>` on the command line overrides it (CI)

    private var webView: WKWebView!
    private let scan = CaptureViewController()
    private let spinner = UIActivityIndicatorView(style: .large)

    // server panel
    private let panel = WashView()
    private let panelTitle = UILabel()
    private let panelBody = UILabel()
    private let panelNote = PaddedLabel()
    private let serverField = UITextField()
    private let openButton = PillButton()
    private let manualButton = PlainButton()
    private let backButton = PlainButton()

    private var tr = Strings(lang: "")
    private var mock = ""
    private var started = false
    private var loaded = false          // a page of the server is on screen
    private var pending: (URL, CaptureViewController.Origin)?   // a link that arrived before the first appearance

    override func viewDidLoad() {
        super.viewDidLoad()
        mock = UserDefaults.standard.string(forKey: "mock") ?? ""
        tr = Strings(lang: UserDefaults.standard.string(forKey: "idioma") ?? "")
        view.backgroundColor = Theme.ground

        let config = WKWebViewConfiguration()
        config.allowsInlineMediaPlayback = true                 // the in-page 360 recorder and camera previews
        config.mediaTypesRequiringUserActionForPlayback = []
        webView = WKWebView(frame: .zero, configuration: config)
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.isOpaque = false
        webView.backgroundColor = Theme.ground
        webView.scrollView.backgroundColor = Theme.ground
        webView.allowsBackForwardNavigationGestures = true
        webView.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(webView)
        spinner.color = Theme.ink
        spinner.hidesWhenStopped = true
        spinner.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(spinner)
        buildPanel()
        NSLayoutConstraint.activate([
            webView.topAnchor.constraint(equalTo: view.topAnchor),
            webView.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            webView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            webView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            spinner.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            spinner.centerYAnchor.constraint(equalTo: view.centerYAnchor),
        ])
        scan.onClose = { [weak self] in self?.closeScan() }
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        becomeFirstResponder()
        if started { return }
        started = true
        switch mock {
        case "", "setup", "web":
            openServer(storedServer())
        default:
            showScan()   // screenshots of the scan screens: the scan handles its own mock state
        }
        if let link = pending {   // cold start from a rodidepth:// link: shown now that the shell is on screen
            pending = nil
            handle(link.0, origin: link.1)
        }
    }

    // MARK: server panel

    private func buildPanel() {
        panel.set(top: Theme.yellowWash, soft: Theme.yellowSoft)
        panel.translatesAutoresizingMaskIntoConstraints = false
        panel.isHidden = true
        view.addSubview(panel)
        let brand = UILabel()
        brand.attributedText = NSAttributedString(string: "RODI VISION", attributes: [
            .font: Theme.font(20, .black), .foregroundColor: Theme.ink, .kern: 0.2,
        ])
        panelTitle.font = Theme.font(32, .black)
        panelTitle.textColor = Theme.ink
        panelTitle.textAlignment = .center
        panelTitle.numberOfLines = 0
        panelBody.font = Theme.font(17, .medium)
        panelBody.textColor = Theme.ink
        panelBody.textAlignment = .center
        panelBody.numberOfLines = 0
        panelNote.font = Theme.font(15, .bold)
        panelNote.textColor = Theme.bad
        panelNote.backgroundColor = Theme.badSoft
        panelNote.textAlignment = .center
        panelNote.numberOfLines = 0
        panelNote.insets = UIEdgeInsets(top: 10, left: 16, bottom: 10, right: 16)
        panelNote.isHidden = true
        serverField.placeholder = "https://….trycloudflare.com"
        serverField.autocorrectionType = .no
        serverField.autocapitalizationType = .none
        serverField.keyboardType = .URL
        serverField.returnKeyType = .go
        serverField.clearButtonMode = .whileEditing
        serverField.delegate = self
        serverField.backgroundColor = Theme.surface
        serverField.textColor = Theme.ink
        serverField.font = Theme.mono(16, .medium)
        serverField.layer.cornerRadius = 18
        serverField.layer.borderWidth = 1.5
        serverField.layer.borderColor = Theme.border.cgColor
        serverField.leftView = UIView(frame: CGRect(x: 0, y: 0, width: 16, height: 10))
        serverField.leftViewMode = .always
        serverField.heightAnchor.constraint(equalToConstant: 56).isActive = true
        openButton.addTarget(self, action: #selector(openTapped), for: .touchUpInside)
        manualButton.addTarget(self, action: #selector(manualTapped), for: .touchUpInside)
        backButton.addTarget(self, action: #selector(backTapped), for: .touchUpInside)

        let top = UIStackView(arrangedSubviews: [brand, panelTitle, panelBody, serverField, panelNote])
        top.axis = .vertical
        top.spacing = 14
        top.setCustomSpacing(28, after: brand)
        top.setCustomSpacing(22, after: panelBody)
        top.translatesAutoresizingMaskIntoConstraints = false
        let buttons = UIStackView(arrangedSubviews: [openButton, backButton, manualButton])
        buttons.axis = .vertical
        buttons.spacing = 10
        buttons.translatesAutoresizingMaskIntoConstraints = false
        panel.addSubview(top)
        panel.addSubview(buttons)
        let g = panel.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            panel.topAnchor.constraint(equalTo: view.topAnchor),
            panel.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            panel.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            panel.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            top.topAnchor.constraint(equalTo: g.topAnchor, constant: 14),
            top.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 20),
            top.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -20),
            buttons.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 20),
            buttons.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -20),
            buttons.bottomAnchor.constraint(equalTo: g.bottomAnchor, constant: -14),
        ])
    }

    /// `problem` = why the page could not be opened (nil: first start, or asked for with a shake).
    private func showPanel(problem: String?) {
        spinner.stopAnimating()
        panelTitle.text = tr(problem == nil ? "server" : "serverFail")
        panelBody.text = tr(problem == nil ? "serverBody" : "serverFailBody")
        panelNote.text = problem
        panelNote.isHidden = problem == nil
        if (serverField.text ?? "").isEmpty { serverField.text = storedServer()?.absoluteString }
        openButton.setTitle(tr(problem == nil ? "open" : "retryOpen"), for: .normal)
        manualButton.setTitle(tr("manual"), for: .normal)
        backButton.setTitle(tr("backWeb"), for: .normal)
        backButton.isHidden = !loaded
        panel.isHidden = false
    }

    private func storedServer() -> URL? {
        return ShellViewController.webURL(UserDefaults.standard.string(forKey: ShellViewController.serverKey) ?? "")
    }

    /// What a person types ("abc.trycloudflare.com", "192.168.1.20:8000", a full URL) as an http(s) URL, or nil.
    static func webURL(_ typed: String) -> URL? {
        return serverURL(typed)   // Config.swift (tested on the command line)
    }

    private func openServer(_ url: URL?) {
        guard let url = url else {
            showPanel(problem: nil)
            return
        }
        UserDefaults.standard.set(url.absoluteString, forKey: ShellViewController.serverKey)
        serverField.text = url.absoluteString
        panel.isHidden = true
        view.endEditing(true)
        spinner.startAnimating()
        webView.load(URLRequest(url: url, cachePolicy: .reloadRevalidatingCacheData, timeoutInterval: 20))
    }

    @objc private func openTapped() {
        guard let url = ShellViewController.webURL(serverField.text ?? "") else {
            panelNote.text = tr("serverBad")
            panelNote.isHidden = false
            return
        }
        loaded = false
        openServer(url)
    }

    @objc private func manualTapped() {
        view.endEditing(true)
        showScan(manual: true)
    }

    @objc private func backTapped() {
        view.endEditing(true)
        panel.isHidden = true
    }

    func textFieldShouldReturn(_ textField: UITextField) -> Bool {
        openTapped()
        return true
    }

    // shake the phone: the server panel
    override var canBecomeFirstResponder: Bool { return true }

    override func motionEnded(_ motion: UIEvent.EventSubtype, with event: UIEvent?) {
        if motion == .motionShake && presentedViewController == nil { showPanel(problem: nil) }
    }

    // MARK: links (from the web view and from Safari)

    /// rodidepth://capturar?… = scan a wheel; rodidepth://servidor?url=… = change the server.
    func handle(_ url: URL, origin: CaptureViewController.Origin) {
        if !started {
            pending = (url, origin)
            return
        }
        if (url.host ?? "").lowercased() == "servidor" {
            let items = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? []
            let typed = items.first { $0.name == "url" }?.value ?? ""
            if let server = ShellViewController.webURL(typed) {
                if presentedViewController != nil { dismiss(animated: false) }
                loaded = false
                openServer(server)
            } else {
                showPanel(problem: tr("serverBad"))
            }
            return
        }
        showScan(link: url, origin: origin)
    }

    private func showScan(link: URL? = nil, origin: CaptureViewController.Origin = .safari, manual: Bool = false) {
        scan.loadViewIfNeeded()
        if manual {
            scan.origin = .manual
            scan.openManual()
        } else if let link = link {
            scan.origin = origin
            scan.openedFromWeb(link)
        }
        if presentedViewController === scan { return }
        if presentedViewController != nil { dismiss(animated: false) }
        scan.modalPresentationStyle = .overFullScreen   // the web view stays in the window: its page keeps running
        present(scan, animated: link == nil || origin == .inApp)
    }

    private func closeScan() {
        if presentedViewController === scan { dismiss(animated: true) }
        if !loaded && panel.isHidden { showPanel(problem: nil) }
    }

    // MARK: WKNavigationDelegate

    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url, let scheme = url.scheme?.lowercased() else {
            decisionHandler(.allow)
            return
        }
        if scheme == "rodidepth" {
            decisionHandler(.cancel)
            handle(url, origin: .inApp)
            return
        }
        if ["http", "https", "about", "blob", "data"].contains(scheme) {
            decisionHandler(.allow)
            return
        }
        decisionHandler(.cancel)   // tel:, mailto:, other apps
        UIApplication.shared.open(url)
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        spinner.stopAnimating()
        loaded = true
        panel.isHidden = true
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        failed(error)
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        failed(error)
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        webView.reload()
    }

    private func failed(_ error: Error) {
        let e = error as NSError
        // -999 = cancelled (a new load replaced it); 102 = "frame load interrupted" (our own cancel of rodidepth://)
        if e.code == NSURLErrorCancelled || (e.domain == "WebKitErrorDomain" && e.code == 102) { return }
        spinner.stopAnimating()
        if loaded { return }   // a later request of a page that is already on screen: the page shows its own error
        let host = storedServer()?.host ?? "?"
        showPanel(problem: "\(host): \(e.localizedDescription)")
    }

    // MARK: WKUIDelegate

    /// The app already holds the camera / microphone permission: the page is not asked a second time.
    func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin,
                 initiatedByFrame frame: WKFrameInfo, type: WKMediaCaptureType,
                 decisionHandler: @escaping (WKPermissionDecision) -> Void) {
        decisionHandler(.grant)
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        if presentedViewController != nil {
            completionHandler()
            return
        }
        let alert = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        present(alert, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        if presentedViewController != nil {
            completionHandler(false)
            return
        }
        let alert = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
        alert.addAction(UIAlertAction(title: tr("cancel"), style: .cancel) { _ in completionHandler(false) })
        present(alert, animated: true)
    }

    /// target="_blank" and window.open: in the same view.
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if navigationAction.targetFrame == nil { webView.load(navigationAction.request) }
        return nil
    }
}
