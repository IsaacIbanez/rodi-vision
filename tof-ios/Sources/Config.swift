import Foundation

// Everything that may need tuning after the install (D-048.3: an install is scarce, a link is free).
// The web app opens   rodidepth://capturar?rueda=DI&subir=<server>/api/escaneo/<token>[&name=value…]
// and every gate, count and timeout of the scan can be overridden there; the values below are only defaults.
// Foundation only: compiled into the app and into the command-line tests (Tests/main.swift).
//
//   name        default  meaning
//   rueda       -        DI | DD | TI | TD
//   subir       -        http(s) URL the scan is POSTed to
//   volver      -        http(s) URL opened by the "back to the reception" button (none: the ◀ Safari hint)
//   modo        guiado   guiado (multi-view) | simple (one burst)
//   idioma      phone    ca | es | en
//   min, max    165,230  distance window, mm
//   valido      45       minimum share of the depth map with depth, %
//   paso        3        a view is new when the tread is tilted this many degrees away from every view taken
//   abanico     12       views further than this many degrees from the first one are not taken
//   frontal     20       maximum tilt of the tread against the phone, degrees
//   quieto      1.5      steadiness limit (1 = 0.4 degrees or 1.5 mm of change per frame)
//   vistas      5        views of a guided scan
//   fotogramas  6        depth frames per view
//   rafaga      60       depth frames of a single burst
//   cuenta      3        seconds between the tap (or the link) and the start
//   espera      10       seconds without a good view before a guided scan falls back to a single burst
//   pausa       6        seconds without a new view before a guided scan ends
//   total       30       longest guided scan, seconds
//   foto        1        1 = also save one colour frame per view (0 = depth only)
/// The server address as a person types it ("abc.trycloudflare.com", "192.168.1.20:8000", a full URL) as an
/// http(s) URL, or nil. A bare address with a port or on the LAN is the laptop (http); anything else, the tunnel.
func serverURL(_ typed: String) -> URL? {
    var text = typed.trimmingCharacters(in: .whitespacesAndNewlines)
    if text.isEmpty { return nil }
    let lower = text.lowercased()
    if !lower.hasPrefix("http://") && !lower.hasPrefix("https://") {
        if lower.contains("://") { return nil }
        let first = text.split(separator: "/").first.map(String.init) ?? text
        let local = first.contains(":") || first.hasPrefix("192.168.") || first.hasPrefix("10.")
            || first.hasPrefix("172.") || first.hasPrefix("localhost") || first.hasSuffix(".local")
        text = (local ? "http://" : "https://") + text
    }
    guard let url = URL(string: text), let host = url.host, !host.isEmpty else { return nil }
    return url
}

struct ScanConfig: Equatable {
    var wheel = "-"
    var upload: URL?
    var back: URL?
    var guided = true
    var lang = ""
    var minMM = 165.0
    var maxMM = 230.0
    var validPct = 45.0
    var tiltStep = 3.0
    var tiltFan = 12.0
    var frontal = 20.0
    var steady = 1.5
    var views = 5
    var viewFrames = 6
    var burstFrames = 60
    var countdown = 3.0
    var waitPlaced = 10.0
    var idleEnd = 6.0
    var totalEnd = 30.0
    var photo = true

    /// The link of the web app over `base`. Unknown names are ignored; a value that is not a number keeps the
    /// default; numbers are clamped to a range that cannot break the capture.
    static func parse(_ url: URL, over base: ScanConfig = ScanConfig()) -> ScanConfig {
        var c = base
        let items = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? []
        func text(_ name: String) -> String? {
            let value = items.last { $0.name == name }?.value?.trimmingCharacters(in: .whitespaces)
            return (value ?? "").isEmpty ? nil : value
        }
        func number(_ name: String, _ low: Double, _ high: Double, _ current: Double) -> Double {
            guard let raw = text(name), let v = Double(raw.replacingOccurrences(of: ",", with: ".")), v.isFinite
            else { return current }
            return min(high, max(low, v))
        }
        func web(_ name: String) -> URL? {
            guard let raw = text(name), let u = URL(string: raw), let scheme = u.scheme?.lowercased(),
                  scheme == "http" || scheme == "https", u.host != nil else { return nil }
            return u
        }
        let wheel = (text("rueda") ?? "-").uppercased()
        c.wheel = ["DI", "DD", "TI", "TD"].contains(wheel) ? wheel : "-"
        c.upload = web("subir")
        c.back = web("volver")
        if let mode = text("modo")?.lowercased() {
            if mode == "simple" { c.guided = false }
            if mode == "guiado" { c.guided = true }
        }
        if let lang = text("idioma")?.lowercased(), ["ca", "es", "en"].contains(lang) { c.lang = lang }
        c.minMM = number("min", 80, 400, c.minMM)
        c.maxMM = number("max", 100, 600, c.maxMM)
        if c.maxMM < c.minMM + 10 {   // an empty window would never start: keep the one we had
            c.minMM = base.minMM
            c.maxMM = base.maxMM
        }
        c.validPct = number("valido", 5, 95, c.validPct)
        c.tiltStep = number("paso", 0.5, 15, c.tiltStep)
        c.tiltFan = number("abanico", 2, 45, c.tiltFan)
        c.frontal = number("frontal", 5, 60, c.frontal)
        c.steady = number("quieto", 0.2, 50, c.steady)
        c.views = Int(number("vistas", 1, 8, Double(c.views)))
        c.viewFrames = Int(number("fotogramas", 2, 30, Double(c.viewFrames)))
        c.burstFrames = Int(number("rafaga", 4, 300, Double(c.burstFrames)))
        c.countdown = number("cuenta", 0, 10, c.countdown)
        c.waitPlaced = number("espera", 2, 999, c.waitPlaced)
        c.idleEnd = number("pausa", 1, 999, c.idleEnd)
        c.totalEnd = number("total", 5, 999, c.totalEnd)
        if let photo = text("foto") { c.photo = photo != "0" }
        return c
    }

    /// The values used for a capture, saved inside the scan file (`config`) so the server knows how it was taken.
    var echo: [String: Any] {
        return ["modo": guided ? "guiado" : "simple", "min": minMM, "max": maxMM, "valido": validPct,
                "paso": tiltStep, "abanico": tiltFan, "frontal": frontal, "quieto": steady, "vistas": views,
                "fotogramas": viewFrames, "rafaga": burstFrames, "cuenta": countdown, "espera": waitPlaced,
                "pausa": idleEnd, "total": totalEnd, "foto": photo ? 1 : 0]
    }
}
