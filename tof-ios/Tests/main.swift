import Foundation

// Command-line tests of the link parser (Config.swift) and of the capture gate (Gating.swift), run in CI on the
// macOS runner — no phone, no simulator (D-048: an install is scarce, so the logic is checked before it):
//   swiftc -O Sources/Config.swift Sources/Gating.swift Tests/main.swift -o gate-tests && ./gate-tests <fixtures>
// <fixtures> = folder of .bin files made by Tests/fixtures.py from the recorded scans in data/propio/nivel3/tof/.

var failures = 0
var checks = 0

func check(_ ok: Bool, _ what: String) {
    checks += 1
    if ok {
        print("ok    \(what)")
    } else {
        failures += 1
        print("FAIL  \(what)")
    }
}

func near(_ a: Double, _ b: Double, _ tolerance: Double = 1e-9) -> Bool {
    return abs(a - b) <= tolerance
}

// ---------------------------------------------------------------------------------------------- link parser

func linkTests() {
    let none = ScanConfig()
    // exactly what app/src/api.ts `enlaceRodiDepth` produces (token of crypto.randomUUID, encodeURIComponent)
    let web = "rodidepth://capturar?rueda=DI&subir=https%3A%2F%2Futc-alone-championships-lectures.trycloudflare.com"
        + "%2Fapi%2Fescaneo%2F3f0c9a52-7d1e-4c2b-9a41-0e6f5b7c8d90&idioma=ca"
    let a = ScanConfig.parse(URL(string: web)!)
    check(a.wheel == "DI", "web link: wheel")
    check(a.upload?.absoluteString
          == "https://utc-alone-championships-lectures.trycloudflare.com/api/escaneo/3f0c9a52-7d1e-4c2b-9a41-0e6f5b7c8d90",
          "web link: upload URL decoded")
    check(a.lang == "ca", "web link: language")
    check(a.guided && a.back == nil, "web link: guided by default, no back URL")
    var expected = none
    expected.wheel = "DI"
    expected.upload = a.upload
    expected.lang = "ca"
    check(a == expected, "web link: every gate keeps its compiled default")
    check(none.minMM == 165 && none.maxMM == 230 && none.views == 5 && none.viewFrames == 6 && none.tiltStep == 3
          && none.steady == 1.5 && none.idleEnd == 6 && none.totalEnd == 30 && none.waitPlaced == 10
          && none.countdown == 3 && none.burstFrames == 60 && none.photo, "compiled defaults")

    // every value that may need tuning after the install comes from the link
    let tuned = "rodidepth://capturar?rueda=td&subir=http%3A%2F%2F192.168.1.20%3A8000%2Fapi%2Fescaneo%2Fabc"
        + "&volver=https%3A%2F%2Fexample.org%2F%23recepcion&modo=simple&idioma=ES&min=150&max=260&valido=30"
        + "&paso=2,5&abanico=15&frontal=25&quieto=4&vistas=4&fotogramas=8&rafaga=40&cuenta=1&espera=5&pausa=4"
        + "&total=20&foto=0"
    let b = ScanConfig.parse(URL(string: tuned)!)
    check(b.wheel == "TD" && b.upload?.port == 8000 && b.upload?.scheme == "http", "tuned: wheel + LAN upload URL")
    check(b.back?.absoluteString == "https://example.org/#recepcion", "tuned: back URL")
    check(!b.guided && b.lang == "es", "tuned: mode and language")
    check(b.minMM == 150 && b.maxMM == 260 && b.validPct == 30, "tuned: distance window and valid share")
    check(near(b.tiltStep, 2.5) && b.tiltFan == 15 && b.frontal == 25 && b.steady == 4, "tuned: tilt gates (comma decimal)")
    check(b.views == 4 && b.viewFrames == 8 && b.burstFrames == 40, "tuned: counts")
    check(b.countdown == 1 && b.waitPlaced == 5 && b.idleEnd == 4 && b.totalEnd == 20, "tuned: timeouts")
    check(!b.photo, "tuned: colour frame off")
    check((b.echo["vistas"] as? Int) == 4 && (b.echo["modo"] as? String) == "simple", "tuned: echoed into the file")

    // junk never breaks the capture
    let junk = "rodidepth://capturar?rueda=XX&subir=javascript%3Aalert(1)&vistas=99&fotogramas=abc&min=500&max=100"
        + "&paso=-3&pausa=&idioma=fr&total=1e9&quieto=nan"
    let c = ScanConfig.parse(URL(string: junk)!)
    check(c.wheel == "-" && c.upload == nil, "junk: unknown wheel, non-web upload URL refused")
    check(c.views == 8 && c.viewFrames == none.viewFrames, "junk: clamped / not a number keeps the default")
    check(c.minMM == none.minMM && c.maxMM == none.maxMM, "junk: an empty distance window keeps the default one")
    check(near(c.tiltStep, 0.5) && c.idleEnd == none.idleEnd && c.lang == "" && c.totalEnd == 999
          && c.steady == none.steady, "junk: clamps, empty value, unknown language, nan")
    // the server address typed in the app's panel or sent by rodidepth://servidor?url=…
    check(serverURL("utc-alone.trycloudflare.com")?.absoluteString == "https://utc-alone.trycloudflare.com",
          "server: a bare tunnel host gets https")
    check(serverURL(" 192.168.1.20:8000 ")?.absoluteString == "http://192.168.1.20:8000",
          "server: a LAN address with a port gets http, spaces trimmed")
    check(serverURL("https://x.example.org/app/")?.absoluteString == "https://x.example.org/app/"
          && serverURL("HTTP://10.0.0.5:8000")?.host == "10.0.0.5", "server: a full URL is kept")
    check(serverURL("") == nil && serverURL("   ") == nil && serverURL("https://") == nil
          && serverURL("javascript://x") == nil, "server: empty, no host and other schemes are refused")
    let bare = ScanConfig.parse(URL(string: "rodidepth://capturar")!)
    check(bare == none, "bare link = defaults")
}

// ---------------------------------------------------------------------------------------------- synthetic frames

let W = 640
let H = 480
let FOCAL = 420.0

/// A flat surface `distance` mm away, tilted `degrees` about the vertical axis.
func plane(_ distance: Double, _ degrees: Double, valid: Bool = true) -> [UInt16] {
    var d = [UInt16](repeating: 0, count: W * H)
    if !valid { return d }
    let slope = tan(degrees * Double.pi / 180.0)
    for y in 0..<H {
        for x in 0..<W {
            // z = distance + X·slope with X = (x - W/2)·z/f  →  z = distance / (1 - (x - W/2)·slope/f)
            let z = distance / (1.0 - Double(x - W / 2) * slope / FOCAL)
            d[y * W + x] = UInt16(max(1.0, min(65000.0, z * 10.0)))
        }
    }
    return d
}

struct Outcome {
    var views = 0
    var recorded = 0
    var tagged = 0
    var ticks = 0
    var firstView = -1       // frames after arming
    var finished = -1
    var perView: [Int: Int] = [:]
    var hint = GateHint.far
    var tilts: [[Double]] = []
}

/// Feeds `frame(i)` at `fps`, arms the gate after `warm` frames, stops when it finishes or after `seconds`.
func run(_ cfg: ScanConfig, seconds: Double, fps: Double = 25.0, warm: Int = 20,
         frame: (Int) -> FrameStats) -> Outcome {
    var gate = ScanGate()
    gate.cfg = cfg
    var out = Outcome()
    var i = 0
    while Double(i) / fps < seconds {
        if i == warm { gate.arm() }
        let step = gate.feed(frame(i), at: Double(i) / fps)
        if step.record { out.recorded += 1 }
        if step.tag >= 0 {
            out.tagged += 1
            out.perView[step.tag, default: 0] += 1
        }
        if step.sound == .tick { out.ticks += 1 }
        if step.newView && out.firstView < 0 { out.firstView = i - warm }
        if step.finished {
            out.finished = i - warm
            break
        }
        i += 1
    }
    out.views = gate.views.count
    out.hint = gate.hint
    out.tilts = gate.views
    return out
}

func syntheticTests() {
    let cfg = ScanConfig()
    var cache: [String: FrameStats] = [:]
    func stats(_ distance: Double, _ degrees: Double, valid: Bool = true) -> FrameStats {
        let key = "\(distance)/\(degrees)/\(valid)"
        if let s = cache[key] { return s }
        let s = frameStats(plane(distance, degrees, valid: valid), W, H, focal: FOCAL)
        cache[key] = s
        return s
    }
    let flat = stats(200, 0)
    check(near(flat.centreMM, 200, 0.2) && flat.validPct > 99, "plane: centre distance and valid share")
    check(near(flat.tilt?[0] ?? 99, 0, 0.1) && near(flat.tilt?[1] ?? 99, 0, 0.1), "plane: no tilt")
    let turned = stats(200, 8)
    check(near(turned.tilt?[0] ?? 99, 8, 0.3) && near(turned.tilt?[2] ?? 0, 200, 1.0), "plane: 8 degrees read as 8")

    // five tilts held 30 frames each = five views of 6 frames, and the scan ends by itself
    let angles = [0.0, 4.0, 8.0, -4.0, -8.0]
    let five = run(cfg, seconds: 30) { i in stats(200, angles[min(angles.count - 1, max(0, i - 20) / 30)]) }
    check(five.views == 5 && five.finished > 0, "guided: 5 tilts = 5 views, finished (\(five.views), \(five.finished))")
    check(five.recorded == 30 && five.tagged == 30, "guided: 6 frames per view, all tagged (\(five.recorded))")
    check((0..<5).allSatisfy { five.perView[$0] == 6 }, "guided: every view has its 6 frames")
    check(five.firstView == 0, "guided: the first view starts at once when the phone is already placed")

    // one view, then the phone does not move: ends after `pausa` with that view
    let still = run(cfg, seconds: 30) { _ in flat }
    check(still.views == 1 && still.recorded == 6, "guided: a still phone gives one view")
    check(still.finished > Int(cfg.idleEnd * 25) && still.finished < Int((cfg.idleEnd + 1.5) * 25),
          "guided: ends \(cfg.idleEnd) s after the last view (frame \(still.finished))")

    // 2 degrees is not a new view with the default step of 3, it is with paso=1.5; 16 degrees is outside the fan
    let small = run(cfg, seconds: 12) { i in stats(200, i < 60 ? 0 : 2) }
    check(small.views == 1, "guided: a 2 degree turn is not a new view (step 3)")
    var fine = cfg
    fine.tiltStep = 1.5
    let smallFine = run(fine, seconds: 12) { i in stats(200, i < 60 ? 0 : 2) }
    check(smallFine.views == 2, "guided: with paso=1.5 from the link, 2 degrees is a new view")
    let wide = run(cfg, seconds: 12) { i in stats(200, i < 60 ? 0 : 16) }
    check(wide.views == 1, "guided: 16 degrees from the first view is outside the fan, not taken")

    // too far: ticks, no view, falls back to a single burst after `espera`
    let far = run(cfg, seconds: 30) { _ in stats(300, 0) }
    check(far.views == 0 && far.ticks > 5 && far.hint == .far, "guided, too far: ticks and no view")
    check(far.recorded == cfg.burstFrames && far.tagged == 0 && far.finished > 250,
          "guided, too far: single burst after \(cfg.waitPlaced) s (frame \(far.finished), \(far.recorded) frames)")
    let close = run(cfg, seconds: 3) { _ in stats(120, 0) }
    check(close.hint == .near && close.recorded == 0, "too close: nothing recorded, hint near")
    let blind = run(cfg, seconds: 3) { _ in stats(0, 0, valid: false) }
    check(blind.hint == .far && blind.recorded == 0, "no depth at all: nothing recorded")

    // the distance window comes from the link
    var loose = cfg
    loose.maxMM = 320
    let farOk = run(loose, seconds: 10) { _ in stats(300, 0) }
    check(farOk.views == 1, "with max=320 from the link, 300 mm is a good view")

    // single burst: starts after 8 placed frames, records `rafaga` frames
    var single = cfg
    single.guided = false
    single.burstFrames = 20
    let burst = run(single, seconds: 10) { _ in flat }
    check(burst.recorded == 20 && burst.tagged == 0 && burst.finished == 27,
          "single burst: 8 placed frames, then 20 frames (finished at \(burst.finished))")
    let burstFar = run(single, seconds: 12) { _ in stats(300, 0) }
    check(burstFar.recorded == 20 && burstFar.finished > 150, "single burst, badly placed: starts anyway after 6 s")

    // armed while the camera delivers nothing (permission dialog on the first launch), frames arrive 40 s later:
    // the timeouts must count from the first frame, not from the arming
    var late = ScanGate()
    late.cfg = cfg
    late.arm()
    var lateRecorded = 0
    var lateTagged = 0
    for i in 0..<100 {
        let step = late.feed(flat, at: 5000.0 + Double(i) / 25.0)
        if step.record { lateRecorded += 1 }
        if step.tag >= 0 { lateTagged += 1 }
    }
    check(late.views.count == 1 && lateRecorded == cfg.viewFrames && lateTagged == cfg.viewFrames
          && late.phase == .guided, "armed before the first frame: a guided view, not an instant burst")
    var lateSingle = ScanGate()
    lateSingle.cfg = single
    lateSingle.arm()
    var early = 0
    for i in 0..<5 {
        let step = lateSingle.feed(stats(300, 0), at: 5000.0 + Double(i) / 25.0)
        if step.record { early += 1 }
    }
    check(early == 0 && lateSingle.phase == .waiting, "armed before the first frame, single burst: waits for the distance")

    // the scan screen is closed in the middle of a view: nothing more is kept, and a new capture starts clean
    var closed = ScanGate()
    closed.cfg = cfg
    for i in 0..<20 { _ = closed.feed(flat, at: Double(i) / 25.0) }
    closed.arm()
    var kept = 0
    for i in 20..<23 {
        let step = closed.feed(flat, at: Double(i) / 25.0)
        if step.record { kept += 1 }
    }
    closed.cancel()
    var after = 0
    for i in 23..<60 {
        let step = closed.feed(flat, at: Double(i) / 25.0)
        if step.record { after += 1 }
    }
    check(kept == 2 && after == 0 && closed.phase == .idle, "closed in the middle of a view: nothing more is recorded")
    closed.arm()
    var again = 0
    for i in 60..<80 {
        let step = closed.feed(flat, at: Double(i) / 25.0)
        if step.record { again += 1 }
    }
    check(closed.views.count == 1 && again == cfg.viewFrames, "after closing: a new capture starts clean")

    // shaky hand: the tilt jumps 1 degree every frame — not steady, no view
    let shaky = run(cfg, seconds: 5) { i in stats(200, i % 2 == 0 ? 0 : 1) }
    check(shaky.views == 0 && shaky.hint == .moving, "shaky phone: not steady, no view")
}

// ---------------------------------------------------------------------------------------------- recorded scans

struct Recording {
    var w = 0
    var h = 0
    var focal = 0.0
    var frames: [[UInt16]] = []
}

/// "RDF1", uint32 width, height, count, float64 focal (depth pixels), then count frames of uint16 (0.1 mm).
func load(_ url: URL) -> Recording? {
    guard let data = try? Data(contentsOf: url), data.count > 24 else { return nil }
    let b = [UInt8](data.prefix(24))
    guard b[0] == 0x52, b[1] == 0x44, b[2] == 0x46, b[3] == 0x31 else { return nil }
    func u32(_ at: Int) -> Int {
        return Int(b[at]) | Int(b[at + 1]) << 8 | Int(b[at + 2]) << 16 | Int(b[at + 3]) << 24
    }
    var bits: UInt64 = 0
    for k in 0..<8 { bits |= UInt64(b[16 + k]) << UInt64(8 * k) }
    var r = Recording()
    r.w = u32(4)
    r.h = u32(8)
    r.focal = Double(bitPattern: bits)
    let n = u32(12)
    let size = r.w * r.h * 2
    guard r.w > 20, r.h > 20, n > 0, data.count >= 24 + n * size else { return nil }
    for k in 0..<n {
        var frame = [UInt16](repeating: 0, count: r.w * r.h)
        let from = 24 + k * size
        _ = frame.withUnsafeMutableBufferPointer { data.copyBytes(to: $0, from: from..<(from + size)) }
        r.frames.append(frame)
    }
    return r
}

/// The recorded burst tilted `degrees` more about the vertical axis (what a turn of the wrist does to the map).
func tilted(_ d: [UInt16], _ w: Int, _ h: Int, _ focal: Double, _ degrees: Double) -> [UInt16] {
    if degrees == 0 { return d }
    let slope = tan(degrees * Double.pi / 180.0) * (200.0 / focal) * 10.0
    var out = d
    for y in 0..<h {
        for x in 0..<w where d[y * w + x] > 0 {
            out[y * w + x] = UInt16(max(1.0, min(65000.0, Double(d[y * w + x]) + Double(x - w / 2) * slope)))
        }
    }
    return out
}

func recordedTests(_ folder: URL) {
    let cfg = ScanConfig()
    // name → (well placed and frontal?, why not)
    let expected: [(String, Bool, GateHint)] = [
        ("R01_DI_td_r3", true, .ok),       // 176 mm, frontal: the scans that measured well
        ("R01_DI_td_r7", true, .ok),       // 172 mm, the shakiest hand of the good ones
        ("R03_C_td_r1", true, .ok),        // 209 mm, tread tilted 14 degrees
        ("R03_C_td_r2", true, .ok),        // 174 mm
        ("R01_DI_td_r1", false, .far),     // 238 mm from below: outside the 17-23 cm window
        ("R02_NEW_td_r1", false, .face),   // tread tilted 55 degrees and the phone moving
    ]
    var found = 0
    for (name, good, hint) in expected {
        guard let rec = load(folder.appendingPathComponent(name + ".bin")) else {
            print("skip  \(name): no fixture")
            continue
        }
        found += 1
        var cache: [String: FrameStats] = [:]
        func stats(_ i: Int, _ degrees: Double = 0) -> FrameStats {
            let k = i % rec.frames.count
            let key = "\(k)/\(degrees)"
            if let s = cache[key] { return s }
            let s = frameStats(tilted(rec.frames[k], rec.w, rec.h, rec.focal, degrees), rec.w, rec.h, focal: rec.focal)
            cache[key] = s
            return s
        }
        // the burst played in a loop as a continuous stream (the seam between loops is a small jump)
        let still = run(cfg, seconds: 40) { i in stats(i) }
        if good {
            check(still.views == 1 && still.firstView >= 0 && still.firstView <= 12 && still.recorded == cfg.viewFrames,
                  "\(name): hand-held real frames give a first view at once (frame \(still.firstView), \(still.views) view)")
            let first = still.tilts.first ?? [99, 99, 0]
            check(abs(first[0]) <= cfg.frontal && abs(first[1]) <= cfg.frontal && first[2] >= cfg.minMM
                  && first[2] <= cfg.maxMM, "\(name): view at \(Int(first[2])) mm, tilt \(Int(first[0])) / \(Int(first[1]))")
            // the same frames with the wrist turned 4 degrees every 30 frames: new views, all with their frames
            let angles = [0.0, 4.0, -4.0, 8.0, -8.0]
            let turned = run(cfg, seconds: 40) { i in stats(i, angles[min(angles.count - 1, max(0, i - 20) / 30)]) }
            check(turned.views >= 3 && turned.tagged == turned.views * cfg.viewFrames && turned.finished > 0,
                  "\(name): turning the wrist gives \(turned.views) views of \(cfg.viewFrames) frames, and it ends")
            // the old steadiness limit (1.0) on the same frames, for the record in the log
            var strict = cfg
            strict.steady = 1.0
            let old = run(strict, seconds: 40) { i in stats(i) }
            print("      \(name): with quieto=1.0 the first view comes at frame \(old.firstView)")
        } else {
            check(still.views == 0 && still.tagged == 0 && still.hint == hint,
                  "\(name): not a good view (hint \(still.hint)), no guided frames")
            check(still.recorded == cfg.burstFrames && still.finished > 0,
                  "\(name): falls back to a single burst instead of hanging")
        }
    }
    check(found >= 4, "recorded scans: \(found) of \(expected.count) fixtures found")
}

linkTests()
syntheticTests()
if CommandLine.arguments.count > 1 {
    recordedTests(URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true))
} else {
    print("skip  recorded scans: no fixtures folder given")
}
print("\(checks - failures) of \(checks) checks passed")
exit(failures == 0 ? 0 : 1)
