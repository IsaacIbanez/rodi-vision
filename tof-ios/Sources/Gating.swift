import Foundation

// The capture gate of RodiDepth: when a depth frame is good enough to keep, when a view is new, when the scan ends.
// Pure logic on plain arrays (Foundation only), so the same code runs in the app, in the simulator's mock source
// and in the command-line tests on recorded scans (Tests/main.swift) — the phone is not needed to check it.
// Depth maps are [UInt16] in 0.1 mm units, 0 = no depth, row-major, as the camera delivers them.

/// What one depth frame says about how the phone is placed.
struct FrameStats {
    var centreMM = 0.0        // median of the central 11x11 samples, 0 = no depth there
    var validPct = 0.0        // share of the map that has depth
    var tilt: [Double]?       // [tilt about the vertical axis °, tilt about the horizontal axis °, distance mm]
}

/// Median of the central 11x11 valid samples, in millimetres (0 when there is none).
func centreDistance(_ d: [UInt16], _ w: Int, _ h: Int) -> Double {
    var centre: [UInt16] = []
    centre.reserveCapacity(121)
    for y in (h / 2 - 5)...(h / 2 + 5) {
        for x in (w / 2 - 5)...(w / 2 + 5) {
            let v = d[y * w + x]
            if v > 0 { centre.append(v) }
        }
    }
    centre.sort()
    return centre.isEmpty ? 0.0 : Double(centre[centre.count / 2]) / 10.0
}

/// Least-squares plane z = a·X + b·Y + c through the central half of the depth map (every 8th sample, camera
/// millimetres): [tilt about the vertical axis °, tilt about the horizontal axis °, distance at the centre mm].
func planeTilt(_ d: [UInt16], _ w: Int, _ h: Int, focal: Double) -> [Double]? {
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

/// `valid` = number of samples with depth when the caller already counted them (the camera loop does).
func frameStats(_ d: [UInt16], _ w: Int, _ h: Int, focal: Double, valid: Int = -1) -> FrameStats {
    var count = valid
    if count < 0 {
        count = 0
        for v in d where v > 0 { count += 1 }
    }
    return FrameStats(centreMM: centreDistance(d, w, h), validPct: 100.0 * Double(count) / Double(max(1, w * h)),
                      tilt: planeTilt(d, w, h, focal: focal))
}

enum GateHint { case ok, near, far, aim, face, moving }
enum GateSound { case none, tick, view, end }
enum GatePhase { case idle, waiting, guided, taking, burst }

/// What to do with the frame that was just fed.
struct GateStep {
    var record = false            // keep this frame
    var tag = -1                  // its view in a guided scan; -1 in a single burst
    var newView = false           // a view starts with this frame (its frames follow)
    var sound = GateSound.none
    var finished = false          // the capture is complete: save it
}

/// Guided multi-view scan (D-044): a short burst for every view that is good (distance, facing the tread, steady)
/// and NEW (tilted `tiltStep` degrees away from every view taken), like enrolling a fingerprint; it ends by itself.
/// Single burst: starts once the phone has been well placed for 8 frames, or after 6 s anyway.
struct ScanGate {
    var cfg = ScanConfig()
    private(set) var views: [[Double]] = []     // accepted views: [tilt x °, tilt y °, distance mm]
    private(set) var hint = GateHint.far
    private(set) var placed = false
    private(set) var motion = 99.0              // smoothed change of the view per frame; below cfg.steady = steady
    private var armed = false
    private var anchored = false                // the timeouts count from the first frame fed after arming
    private var multi = false
    private var viewLeft = 0
    private var burstLeft = 0
    private var waited = 0
    private var steadyFrames = 0
    private var start = 0.0
    private var lastView = 0.0
    private var lastTilt = [0.0, 0.0, 0.0]

    var phase: GatePhase {
        if !armed { return .idle }
        if multi { return viewLeft > 0 ? .taking : .guided }
        return burstLeft > 0 ? .burst : .waiting
    }

    /// Starts a capture with the current `cfg`. The timeouts count from the first frame fed after this, not from
    /// now: on a first launch the camera may deliver nothing for a while (permission dialog, cold start), and a
    /// capture armed meanwhile must not find its timeouts already over when the frames arrive.
    mutating func arm() {
        views = []
        viewLeft = 0
        burstLeft = 0
        waited = 0
        steadyFrames = 0
        anchored = false
        multi = cfg.guided
        armed = true
    }

    /// Drops the capture in progress (the scan screen was closed).
    mutating func cancel() {
        armed = false
        viewLeft = 0
        burstLeft = 0
    }

    /// Views further than `tiltFan` from the first one are not taken: a groove seen from the side reads shallow.
    func isNewView(_ tx: Double, _ ty: Double) -> Bool {
        guard let first = views.first else { return true }
        if abs(tx - first[0]) > cfg.tiltFan || abs(ty - first[1]) > cfg.tiltFan { return false }
        for v in views {
            let dx = tx - v[0]
            let dy = ty - v[1]
            if (dx * dx + dy * dy).squareRoot() < cfg.tiltStep { return false }
        }
        return true
    }

    /// Every depth frame of the stream goes through here, armed or not (the steadiness needs the history).
    mutating func feed(_ s: FrameStats, at t: Double) -> GateStep {
        var step = GateStep()
        let near = s.centreMM > 0 && s.centreMM < cfg.minMM
        let far = s.centreMM == 0 || s.centreMM > cfg.maxMM
        placed = !near && !far && s.validPct >= cfg.validPct
        var tx = 99.0
        var ty = 99.0
        if let now = s.tilt {
            tx = now[0]
            ty = now[1]
            let turned = abs(now[0] - lastTilt[0]) + abs(now[1] - lastTilt[1])
            let moved = abs(now[2] - lastTilt[2])
            motion = min(99.0, 0.7 * motion + 0.3 * (turned / 0.4 + moved / 1.5))
            lastTilt = now
        } else {
            motion = 99.0
        }
        let frontal = abs(tx) <= cfg.frontal && abs(ty) <= cfg.frontal
        let still = motion < cfg.steady
        if near {
            hint = .near
        } else if far {
            hint = .far
        } else if !placed {
            hint = .aim
        } else if !frontal {
            hint = .face
        } else {
            hint = still ? .ok : .moving
        }
        if !armed { return step }
        if !anchored {
            anchored = true
            start = t
            lastView = t
        }
        waited += 1
        if multi {
            let idle = t - lastView
            if viewLeft > 0 {
                step.record = true
                step.tag = views.count - 1
                viewLeft -= 1
                if viewLeft == 0 {
                    lastView = t
                    step.sound = .view
                    if views.count >= cfg.views {
                        armed = false
                        step.finished = true
                        step.sound = .end
                    }
                }
            } else if views.isEmpty && idle > cfg.waitPlaced {
                multi = false               // never well placed: a plain burst, starting now
                burstLeft = cfg.burstFrames
                step.sound = .view
            } else if !views.isEmpty && (idle > cfg.idleEnd || t - start > cfg.totalEnd) {
                armed = false
                step.finished = true
                step.sound = .end
            } else if placed && frontal && still && (views.isEmpty || idle > 0.5) && isNewView(tx, ty) {
                views.append([tx, ty, s.centreMM])
                viewLeft = cfg.viewFrames
                step.newView = true
            } else if !(placed && frontal) && waited % 15 == 0 {
                step.sound = .tick
            }
        } else if burstLeft > 0 {
            step.record = true
            burstLeft -= 1
            if burstLeft == 0 {
                armed = false
                step.finished = true
                step.sound = .end
            }
        } else {
            steadyFrames = placed ? steadyFrames + 1 : 0
            if steadyFrames >= 8 || t - start > 6.0 {
                burstLeft = cfg.burstFrames
                step.sound = .view
            } else if !placed && waited % 15 == 0 {
                step.sound = .tick
            }
        }
        return step
    }
}
