"""T-063 (D-029/D-030) — tread depth of the 3 grooves from WebXR/ARCore depth maps (ToF phone).

    medir_xr(capturas, exterior_right=True) -> {"profundidad_mm": {interior, centro, exterior}, ...}
    load_captures(path_or_dict) -> list of capture dicts (format of app/src/escaneo/profundidad.ts)

Capture format (one per "Capturar" press in escaneo.html, saved as JSON {dispositivo, capturas: [{resumen, mapa}]}):
  mapa = {ancho, alto, raw_to_m, formato ('luminance-alpha' = uint16 | 'float32'), datos_b64,
          norm_depth_from_norm_view (4x4 column-major), proyeccion (4x4 column-major), pose_vista, vista_px}
Method per capture:
  1. depth buffer → metres → 3D points in the camera frame (inverse of normDepthBufferFromNormView, then the
     projection matrix: X = (ndc_x + P[8]) · d / P[0], Y = (ndc_y + P[9]) · d / P[5], Z = −d).
  2. tread surface = RANSAC plane (ToF noise ~1 % of range → threshold scales with distance).
  3. profile across the tread (direction with the highest contrast); grooves = depressed segments; groove depth =
     MEDIAN of the floor bins (robust to ToF noise; averaging along the groove beats the per-pixel noise).
  4. order across the tread: by default the exterior groove is on the right of the depth image
     (`exterior_right`, protocol: phone in portrait, outer sidewall on the right).
Across captures: per-zone median; spread between captures → confidence and a warning.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path

import numpy as np

ZONES = ("interior", "centro", "exterior")
MAX_PLAUSIBLE_MM = 9.0
# iPhone TrueDepth (structured light): how the READING (peak P of the across-tread profile, rib-relative) relates to
# the real groove depth. Calibrated on a SIMULATED sensor, not on tyre labels: a ray-cast tyre with rectangular
# grooves of known width and depth, seen hand-held through a Gaussian blur of 2.25 mm and 1.3 mm of static speckle
# (the noise and the minimum profile width, 6.5 mm, of the real captures), run through this same pipeline
# (test_profundidad_xr.py::_tyre_burst). With an ideal sensor the reading IS the depth (±0.15 mm, any pose).
#   real = P · k(FWHM), table TRUEDEPTH_K_SIM: a wide groove (>= ~9 mm at half depth) is read almost directly, a narrow one is smoothed
#   away and needs a large k; at FWHM <= 6.5 mm the width is no longer identifiable (k between 1.6 and 2.0).
# Real tyres with caliper truth (2026-11-29, labels confirmed by Isaac): the simulated table is right for R02
# (4.6 mm, narrow → 4.5-4.7) and R03 (4.6 mm, wide, 2 captures → +0.4), but tyre R01 (5.5 mm, wide, 7 captures) reads
# 3.3-4.8 (mean 3.95), 1.3 mm below its label, for a reason the depth map does not show. The sensor reads the 5.5 mm
# tyre LOWER than the 4.6 mm one (R03: mean 4.55), so no correction can be right on both.
# DECISION (Isaac, 2026-11-29 01:30): on wide grooves use the least-squares gain of those two tyres, 1.18, as a
# floor of the table → R01 −0.8 mm, R03 +0.8 mm on average (per groove up to ±1.5), R02 unchanged. Trade-off
# accepted: the route no longer errs only on the safe side. Published accuracy: about ±1 mm, orientative.
# Re-check with `python -m nivel3.profundidad_xr --gain data/propio/nivel3/tof`.
TRUEDEPTH_K_SIM = ((6.5, 1.78), (7.1, 1.50), (7.5, 1.33), (8.1, 1.17), (8.8, 1.12), (9.8, 1.09), (11.2, 1.04), (12.7, 1.04))
TRUEDEPTH_K_MIN = 1.18
TRUEDEPTH_K = tuple((w, max(k, TRUEDEPTH_K_MIN)) for w, k in TRUEDEPTH_K_SIM)
TRUEDEPTH_TYRES = 2  # real tyres whose caliper truth agrees with the result: < 3 → flagged as orientative
TRUEDEPTH_MAX_FRAMES = 12  # frames measured one by one, evenly spread over the burst
# Repeatability of ONE groove in ONE still capture (1 sigma, mm of reading): the same groove of tyre R01 over its 7
# captures reads with sd 0.19-0.33, R03 over 2 captures the same. It is the sensor's static speckle (1.3 mm at
# ~10 mm scale) left after the median along ~150 mm of groove; frames of a still burst repeat it (sd between frames
# 0.08), so more frames of the SAME view add nothing. Only another view averages it down: the phone moving during
# the burst (frames then differ by 0.2-0.3 mm) or several scans (`combinar_medidas`). T-182, 2026-11-29.
TRUEDEPTH_VIEW_SD = 0.3
# Calibration ambiguity (mm): the two wide-groove tyres with caliper truth sit at -0.86 and +0.78 of the agreed gain.
TRUEDEPTH_CAL_MM = 0.8
TRUEDEPTH_MAX_ANGLE = 20.0  # degrees across the tread: beyond it a wall hides the floor (simulated: -5 % on a wide groove, -15 % on a narrow one)
TRUEDEPTH_MAX_DIST = 230.0  # mm: further away the grooves are sampled too coarsely
# "Scan again" (T-182 D): beyond these the number is not shown as a measurement — the answer carries `repetir`
# and the reason first in `avisos`. Looser than the warnings above on purpose: a refusal must be rare on good scans.
TRUEDEPTH_REDO_SD = 0.6      # mm, robust scatter of one groove between frames / views
TRUEDEPTH_REDO_DIST = 260.0  # mm
TRUEDEPTH_REDO_ANGLE = 30.0  # degrees


# ---------------------------------------------------------------- input
def read_doc(path):
    """JSON document of a capture file: escaneo.html `.json`, tof-android `.json.gz`, tof-ios `.json.zz`
    (raw DEFLATE, what NSData.compressed(using: .zlib) writes)."""
    path = Path(path)
    limit = 500 * 1024 * 1024  # a 60-frame burst inflates to ~50 MB; refuse decompression bombs

    def inflate(raw: bytes, wbits: int) -> bytes:
        import zlib
        d = zlib.decompressobj(wbits)
        out = d.decompress(raw, limit)
        if d.unconsumed_tail:
            raise ValueError("capture file too large once decompressed")
        return out

    if path.suffix == ".zz":
        import zlib
        raw = path.read_bytes()
        try:
            return json.loads(inflate(raw, -15))
        except zlib.error:
            return json.loads(inflate(raw, 15))
    if path.suffix == ".gz":
        return json.loads(inflate(path.read_bytes(), 31))
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_captures(src) -> list[dict]:
    """Captures from a file/dict saved by escaneo.html or tof-android (or a bare list of `mapa` dicts). The
    file-level camera calibration of tof-android (`camara`) is attached to every capture."""
    if isinstance(src, (str, Path)):
        src = read_doc(src)
    cam = src.get("camara") if isinstance(src, dict) else None
    if isinstance(src, dict):
        src = src.get("capturas", [src])
    caps = [c.get("mapa", c) for c in src]
    if cam:
        caps = [c if "camara" in c else {**c, "camara": cam} for c in caps]
    return caps


MIN_CONFIDENCE = 3  # DEPTH16 confidence code (0 = 100 %, 1 = 0 %, 2…7 = 1/7…6/7): keep 0 and >= this


def _raw(cap: dict) -> np.ndarray:
    w, h = int(cap["ancho"]), int(cap["alto"])
    fmt = cap.get("formato", "luminance-alpha")
    return np.frombuffer(base64.b64decode(cap["datos_b64"]), dtype="<f4" if fmt == "float32" else "<u2",
                         count=w * h).reshape(h, w)


def depth_metres(cap: dict) -> np.ndarray:
    """Depth buffer (alto × ancho) in metres; NaN = no data / low confidence.
    Formats: 'luminance-alpha' (uint16, WebXR), 'float32' (WebXR), 'depth16' (Android DEPTH16: 13 bits of mm +
    3 bits of confidence; raw ToF from tof-android). `_d` = precomputed map (fused bursts)."""
    if "_d" in cap:
        return np.array(cap["_d"], dtype=np.float64)
    raw = _raw(cap)
    if cap.get("formato") == "depth16":
        conf = (raw >> 13) & 7
        d = (raw & 0x1FFF).astype(np.float64)
        d[(conf != 0) & (conf < MIN_CONFIDENCE)] = 0
    else:
        d = raw.astype(np.float64)
    d = d * float(cap.get("raw_to_m", 0.001))
    d[(d <= 0.03) | (d > 3.0) | ~np.isfinite(d)] = np.nan
    return d


def _pinhole(cap: dict, w: int, h: int):
    """(fx, fy, cx, cy) in depth-image pixels from the Camera2 calibration saved by tof-android, or None."""
    cam = cap.get("camara") or {}
    k = cam.get("intrinsics") or []
    ref = cam.get("pre_correction_array") or cam.get("active_array")
    if len(k) >= 4 and k[0] > 0 and k[1] > 0 and ref:
        rw, rh = float(ref[2] - ref[0]), float(ref[3] - ref[1])
        if rw > 0 and rh > 0:
            return k[0] * w / rw, k[1] * h / rh, k[2] * w / rw, k[3] * h / rh
    f, size = cam.get("focal_lengths_mm") or [], cam.get("physical_size_mm") or []
    if f and len(size) == 2 and f[0] > 0 and size[0] > 0 and size[1] > 0:
        return f[0] * w / size[0], f[0] * h / size[1], w / 2.0, h / 2.0
    if cap.get("formato") == "depth16":  # no calibration at all: typical phone ToF, 72° horizontal field of view
        fx = (w / 2.0) / np.tan(np.radians(36.0))
        return fx, fx, w / 2.0, h / 2.0
    return None


def _mat(col_major) -> np.ndarray:
    return np.asarray(col_major, float).reshape(4, 4).T  # WebXR matrices are column-major


def tread_mask(d: np.ndarray, band_mm: float = 60.0) -> np.ndarray:
    """Real captures see the whole scene (tyre ~30 cm, background up to 1-3 m). Keep the largest connected
    region of pixels within `band_mm` behind the nearest part of the scene: that is the tread."""
    import cv2
    ok = np.isfinite(d)
    if ok.sum() < 50:
        return ok
    near = np.nanpercentile(d[ok], 2)
    m = (ok & (d < near + band_mm / 1000.0)).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    if n <= 1:
        return m > 0
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return lab == big


def points_mm(cap: dict, crop: bool = True) -> np.ndarray:
    """(N, 3) points in mm in the camera frame (OpenGL axes: x right, y up, z towards the viewer).
    With `crop`, only the tread region (see `tread_mask`)."""
    d = depth_metres(cap)
    if crop:
        d = np.where(tread_mask(d), d, np.nan)
    g = points_grid(cap, d)
    return g[np.isfinite(g[..., 2])]


def points_grid(cap: dict, d: np.ndarray | None = None) -> np.ndarray:
    """Organised (alto, ancho, 3) points in mm in the camera frame (NaN where there is no depth). `d` = depth map
    in metres to unproject (default: the capture's own; pass a filtered/averaged one to reuse the intrinsics)."""
    if d is None:
        d = depth_metres(cap)
    h, w = d.shape
    jj, ii = np.meshgrid(np.arange(w), np.arange(h))
    z = d * 1000.0
    if "proyeccion" not in cap:  # native ToF camera: plain pinhole model
        k = _pinhole(cap, w, h)
        if k is None:
            raise ValueError("capture without projection matrix or camera intrinsics")
        fx, fy, cx, cy = k
        return np.dstack([(jj + 0.5 - cx) / fx * z, -(ii + 0.5 - cy) / fy * z, -z])
    ud, vd = ((jj + 0.5) / w).ravel(), ((ii + 0.5) / h).ravel()  # normalised depth-buffer coordinates
    # normalised view coordinates: inverse of normDepthBufferFromNormView (acts on (u, v, 0, 1))
    M = np.linalg.inv(_mat(cap.get("norm_depth_from_norm_view", np.eye(4).ravel())))
    q = M @ np.vstack([ud, vd, np.zeros_like(ud), np.ones_like(ud)])
    uv, vv = q[0] / q[3], q[1] / q[3]
    P = _mat(cap["proyeccion"])
    ndc_x, ndc_y = 2 * uv - 1, 1 - 2 * vv  # view coords: origin top-left, y down
    z = z.ravel()
    X = (ndc_x + P[0, 2]) * z / P[0, 0]
    Y = (ndc_y + P[1, 2]) * z / P[1, 1]
    return np.c_[X, Y, -z].reshape(h, w, 3)


def is_burst(caps: list[dict]) -> bool:
    """Raw depth burst from tof-android (DEPTH16) or tof-ios (`rafaga`): many frames of the SAME view, phone
    resting (not hand-held WebXR captures)."""
    return len(caps) >= 3 and all(c.get("formato") == "depth16" or c.get("rafaga") for c in caps) and len({(c.get("ancho"), c.get("alto")) for c in caps}) == 1


def fuse_burst(caps: list[dict], min_share: float = 0.6) -> dict:
    """One low-noise capture from a still burst: per-pixel TRIMMED MEAN over time (mean of the frames within
    3 robust sigmas of the temporal median). The mean, not the median: the sensor quantises to 1 mm and its own
    noise dithers, so the mean recovers fractions of a mm. Pixels valid in < `min_share` of the frames → NaN.
    Extra keys: `_noise_mm` (median per-pixel temporal sigma), `_drift_mm` (first half vs second half), `_n`."""
    D = np.array([depth_metres(c) * 1000.0 for c in caps], dtype=np.float32)  # float32: 60 × 640×480 frames
    ok = np.isfinite(D)
    share = ok.mean(axis=0)
    with np.errstate(all="ignore"):
        import warnings as _w
        with _w.catch_warnings():
            _w.simplefilter("ignore")
            med = np.nanmedian(D, axis=0)
            sig = 1.4826 * np.nanmedian(np.abs(D - med), axis=0)
            keep = ok & (np.abs(D - med) <= np.maximum(3.0 * sig, 2.0))
            cnt = keep.sum(axis=0)
            mean = np.where(keep, D, 0.0).sum(axis=0) / np.maximum(cnt, 1)
            mean[(share < min_share) | (cnt < 2)] = np.nan
            half = len(caps) // 2
            drift = float(np.nanmedian(np.abs(np.nanmean(D[:half], axis=0) - np.nanmean(D[half:], axis=0))))                 if half >= 2 else 0.0
            noise = float(np.nanmedian(sig[np.isfinite(mean)])) if np.isfinite(mean).any() else float("nan")
    out = {k: v for k, v in caps[0].items() if k != "_d"}
    out.update({"_d": mean.astype(np.float64) / 1000.0, "_noise_mm": noise, "_drift_mm": drift, "_n": len(caps)})
    return out


# ---------------------------------------------------------------- geometry
def fit_plane(p, threshold, iterations=300, seed=0):
    rnd = np.random.default_rng(seed)
    best, best_n = None, -1
    for _ in range(iterations):
        a, b, c = p[rnd.choice(len(p), 3, replace=False)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-9:
            continue
        n /= np.linalg.norm(n)
        k = int((np.abs((p - a) @ n) < threshold).sum())
        if k > best_n:
            best, best_n = (n, a), k
    n, a = best
    sel = np.abs((p - a) @ n) < threshold
    for _ in range(3):
        c0 = p[sel].mean(axis=0)
        _, _, vt = np.linalg.svd(p[sel] - c0, full_matrices=False)
        n = vt[2]
        if n[2] < 0:  # normal towards the camera (camera at the origin, looking down −z)
            n = -n
        # refit with the tread surface only: noise from the MAD of the inliers; points clearly below the
        # surface (shallow grooves inside the noise band) are left out so they do not pull the plane down
        r = (p - c0) @ n
        sigma = 1.4826 * float(np.median(np.abs(r[sel] - np.median(r[sel])))) + 1e-6
        sel = np.abs(r) < 2.0 * sigma
    return n, c0


def tread_profile_points(p_mm: np.ndarray, geometry: bool = False):
    """(u, depth): for every point kept, its position ACROSS the tread (mm, + = right of the depth image) and how
    far it sinks below the tread surface (mm, perpendicular to it). Surface = RANSAC plane + robust polynomial;
    across = the in-plane direction whose binned profile has the most contrast (grooves run along the other).
    `geometry=True` adds a third value, the frame of the tread in camera coordinates (mm): `normal` (towards the
    camera), `centre` (u = 0) and `across` (+u) — what `view_geometry` needs — and `along`, the position of every
    point kept ALONG the grooves (mm), for a 2D map of the tread (`tread_map`)."""
    dist = float(np.median(-p_mm[:, 2]))
    n, c0 = fit_plane(p_mm, threshold=max(0.8, 0.006 * dist))
    depth = -((p_mm - c0) @ n)  # > 0 below the tread surface
    rel = p_mm - c0
    # in-plane axes; "across the tread" = direction whose binned profile has the most contrast
    e1 = np.cross(n, [0, 1.0, 0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    # A tyre tread is CURVED (radius ~300 mm): over a 10-20 cm window a plane leaves several mm of sag at the
    # edges that look like grooves. Remove a robust quadratic surface (fitted on surface points only).
    # A dense map that sees a long arc of the tyre (TrueDepth at 25 cm: ±35° of the circumference, 60 mm of sag)
    # needs a QUARTIC surface: a quadratic leaves several mm there. Sparse/small windows keep the quadratic.
    a, b = rel @ e1 / 100.0, rel @ e2 / 100.0  # in units of 100 mm: well-conditioned powers
    span = max(float(np.ptp(a)), float(np.ptp(b))) * 100.0
    deg = 4 if len(p_mm) >= 5000 and span >= 80.0 else 2
    terms = [(i, j) for i in range(deg + 1) for j in range(deg + 1 - i)]
    A = np.stack([a ** i * b ** j for i, j in terms], axis=1)
    sel = np.abs(depth) < 3 * (1.4826 * np.median(np.abs(depth - np.median(depth))) + 1e-6)
    coef, res = None, depth
    for _ in range(6 if deg > 2 else 4):
        if sel.sum() < max(30, 2 * len(terms)):
            break
        coef, *_ = np.linalg.lstsq(A[sel], depth[sel], rcond=None)
        res = depth - A @ coef
        sig = 1.4826 * float(np.median(np.abs(res[sel]))) + 1e-6
        sel = np.abs(res) < 2.0 * sig
    if coef is not None:
        # `res` is measured along the plane normal; where the surface is tilted by φ against the plane (the tyre
        # curving away) the perpendicular depth is res·cos φ. Points seen too obliquely (> ~37° between the view
        # ray and the local normal) are dropped: the groove floor is hidden there and the sensor rounds it.
        sa = sum(c * i * a ** (i - 1) * b ** j for c, (i, j) in zip(coef, terms) if i) / 100.0
        sb = sum(c * j * a ** i * b ** (j - 1) for c, (i, j) in zip(coef, terms) if j) / 100.0
        cosphi = 1.0 / np.sqrt(1.0 + sa * sa + sb * sb)
        res = res * cosphi
        local_n = (n[None, :] + sa[:, None] * e1[None, :] + sb[:, None] * e2[None, :]) * cosphi[:, None]
        view = -p_mm / np.linalg.norm(p_mm, axis=1, keepdims=True)
        frontal = np.einsum("ij,ij->i", view, local_n) > 0.8
        if frontal.sum() >= max(500, 0.25 * len(p_mm)) and not frontal.all():
            p_mm, rel, res = p_mm[frontal], rel[frontal], res[frontal]
    depth = res
    best_var, across = -1.0, e1
    for ang in np.radians(np.arange(0, 180, 3)):
        dvec = np.cos(ang) * e1 + np.sin(ang) * e2
        u = rel @ dvec
        b = np.floor((u - u.min()) / 2.0).astype(int)
        cnt = np.bincount(b)
        mean = np.bincount(b, weights=depth) / np.maximum(cnt, 1)
        var = float(np.var(mean[cnt >= 15])) if (cnt >= 15).sum() > 5 else 0.0
        if var > best_var:
            best_var, across = var, dvec
    if len(p_mm) >= 5000:  # dense map: 1.5° off over a 150 mm groove smears it by 4 mm → refine to 0.25°
        base = np.arctan2(across @ e2, across @ e1)
        for ang in base + np.radians(np.arange(-3.0, 3.01, 0.25)):
            dvec = np.cos(ang) * e1 + np.sin(ang) * e2
            u = rel @ dvec
            b = np.floor((u - u.min()) / 1.0).astype(int)
            cnt = np.bincount(b)
            mean = np.bincount(b, weights=depth) / np.maximum(cnt, 1)
            var = float(np.var(mean[cnt >= 15])) if (cnt >= 15).sum() > 5 else 0.0
            if var > best_var:
                best_var, across = var, dvec
    if np.dot(across, [1.0, 0, 0]) < 0:
        across = -across  # +u = right of the depth image
    if geometry:
        return rel @ across, depth, {"normal": n, "centre": c0, "across": across,
                                     "along": rel @ np.cross(n, across)}
    return rel @ across, depth


def view_geometry(geo: dict, u_mm: float) -> tuple[float, float]:
    """How the camera (at the origin) sees the point of the tread at `u_mm` across: (distance in mm, angle in degrees
    between the view ray and the tread normal, measured ACROSS the tread). 0° = the phone is right in front of that
    groove; at an angle one wall hides part of the floor and the sensor reads the groove shallower."""
    pt = geo["centre"] + u_mm * geo["across"]
    dist = float(np.linalg.norm(pt))
    view = -pt / dist
    return dist, float(np.degrees(np.arctan2(view @ geo["across"], view @ geo["normal"])))


def grooves(p_mm: np.ndarray, exterior_right: bool = True, bin_mm: float = 1.0, min_depth: float = 1.0):
    """Depth (mm) of up to 3 grooves in one capture + the profile (for plots/debug)."""
    u, depth = tread_profile_points(p_mm)
    edges = np.arange(np.percentile(u, 1), np.percentile(u, 99) + bin_mm, bin_mm)
    idx = np.digitize(u, edges)
    prof = np.full(len(edges), np.nan)
    for i in range(1, len(edges)):
        sel = idx == i
        if sel.sum() >= 8:
            prof[i - 1] = np.median(depth[sel])
    # light smoothing of the profile (ToF noise), ignoring gaps
    sm = prof.copy()
    for i in range(len(prof)):
        win = prof[max(0, i - 1): i + 2]
        if np.isfinite(win).any():
            sm[i] = np.nanmean(win)
    sunk = np.nan_to_num(sm, nan=0) > min_depth
    valid = np.nonzero(np.isfinite(sm))[0]
    first, last = (valid[0], valid[-1]) if len(valid) else (0, len(sm) - 1)
    segs, i = [], 0
    while i < len(sunk):
        if sunk[i]:
            j = i
            while j < len(sunk) and sunk[j]:
                j += 1
            width = (j - i) * bin_mm
            if 3.0 <= width <= 25.0 and i > first + 1 and j - 1 < last - 1:
                core = prof[i + max(1, (j - i) // 4): j - max(1, (j - i) // 4)]  # floor, without the walls
                # each bin is already a median of many points along the groove (noise averaged out); the
                # 75th percentile of the floor bins counters the depth-map smoothing that rounds the floor
                core = core if np.isfinite(core).any() else prof[i:j]
                floor = float(np.nanpercentile(core, 75))
                # like a depth gauge: relative to the ribs on both sides of the groove (2-14 mm from its edges),
                # not to the global fitted surface, which the grooves themselves pull down a little
                ribs = [sm[k] for k in list(range(max(0, i - 14), max(0, i - 2))) + list(range(min(len(sm), j + 2), min(len(sm), j + 14)))
                        if np.isfinite(sm[k]) and not sunk[k]]
                if len(ribs) >= 6:
                    floor -= float(np.median(ribs))
                segs.append(((edges[i] + edges[j - 1]) / 2, floor, width))
            i = j
        else:
            i += 1
    # resolvable? a groove must stand out from the profile noise (MAD of bin-to-bin differences on the surface)
    surf = sm[np.isfinite(sm) & (np.nan_to_num(sm) < min_depth)]
    noise = 1.4826 * float(np.median(np.abs(np.diff(surf)))) if len(surf) > 5 else 0.0
    segs = [sg for sg in segs if max(min_depth, 4.0 * noise) < sg[1] <= 12.0]  # > 12 mm: not a groove
    segs = sorted(segs, key=lambda s: -s[2])[:3]
    segs.sort(key=lambda s: s[0])  # left → right in the depth image
    if not exterior_right:
        segs = segs[::-1]
    out = {z: None for z in ZONES}
    names = ZONES if len(segs) == 3 else (("interior", "exterior") if len(segs) == 2 else ("exterior",))
    found = []
    for z, sg in zip(names, segs):
        out[z] = sg[1]
        found.append({"zone": z, "u_mm": float(sg[0]), "depth_mm": float(sg[1]), "width_mm": float(sg[2])})
    return out, {"u_mm": edges.tolist(), "depth_mm": np.nan_to_num(prof, nan=0).tolist(), "grooves": found}


# ---------------------------------------------------------------- public API
def is_truedepth(caps: list[dict]) -> bool:
    """Captures from the iPhone front TrueDepth camera (tof-ios)."""
    cam = (caps[0].get("camara") or {}) if caps else {}
    return "truedepth" in str(cam.get("device", "")).lower() or cam.get("native_type") in ("fdep", "hdep", "fdis", "hdis")


def medir_xr(capturas, exterior_right: bool = True, corregir: bool = True) -> dict:
    """`corregir=False` → raw sensor reading, without the TrueDepth correction (used to calibrate it)."""
    caps = load_captures(capturas) if not isinstance(capturas, list) else [c.get("mapa", c) for c in capturas]
    if is_truedepth(caps) and is_burst(caps):
        return medir_truedepth(caps, exterior_right=exterior_right, corregir=corregir)
    per = []
    first = None
    warnings: list[str] = []
    frames = len(caps)
    burst = is_burst(caps)
    if burst:
        # raw ToF burst (phone resting): fuse over time. 4 interleaved sub-bursts = 4 independent measurements of
        # the same view → their spread is the real repeatability (confidence), their median the result.
        try:
            whole = fuse_burst(caps)
            if whole["_drift_mm"] > 1.5:
                warnings.append("El móvil se ha movido durante el escaneo: apóyalo en algo fijo y repite.")
            k = 4 if frames >= 12 else 2 if frames >= 6 else 1
            caps = [fuse_burst(caps[i::k]) for i in range(k)] if k > 1 else [whole]
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Ráfaga ToF ilegible ({type(e).__name__}).")
            caps = []
    for c in caps:
        try:
            p = points_mm(c)
            if len(p) < 500:
                continue
            g, prof_info = grooves(p, exterior_right=exterior_right)
            if all(v is None for v in g.values()):
                continue  # this capture does not resolve any groove
            per.append(g)
            if first is None:
                first = (c, prof_info)
        except Exception as e:  # noqa: BLE001 — one bad capture must not break the rest
            warnings.append(f"Captura descartada ({type(e).__name__}).")
    if not per:
        return {"profundidad_mm": {z: None for z in ZONES}, "confianza": 0.0, "origen": "auto",
                "avisos": ["El sensor de profundidad no distingue las estrías en estas capturas: acerca el móvil a "
                           "un palmo (~15 cm) con la banda llenando la pantalla, o usa la foto del testigo de "
                           "desgaste."], "metodo_usado": "tof"}
    prof, spread = {}, {}
    need = max(3, int(np.ceil(0.5 * len(caps)))) if len(caps) >= 3 else len(caps)
    for z in ZONES:
        vals = [g[z] for g in per if g[z] is not None]
        prof[z] = float(np.median(vals)) if vals else None
        spread[z] = float(np.ptp(vals)) if len(vals) >= 2 else None
        if vals:  # consensus: enough captures must see this groove, and agree (honest when ToF cannot resolve)
            mad = 1.4826 * float(np.median(np.abs(np.asarray(vals) - prof[z])))
            if len(vals) < need or mad > 0.7:
                warnings.append(f"Estría {z}: las capturas no coinciden ({len(vals)} de {len(caps)}), el sensor no la "
                                "distingue bien.")
                prof[z] = None
        if prof[z] is not None and prof[z] > MAX_PLAUSIBLE_MM:
            warnings.append(f"Estría {z}: {prof[z]:.1f} mm no es creíble: repite el escaneo.".replace(".", ",", 1))
            prof[z] = None
        if prof[z] is None:
            warnings.append(f"Estría {z} sin medida: repite el escaneo o usa la foto del testigo.")
    spreads = [s for s in spread.values() if s is not None]
    conf = 0.8 if len(per) >= 3 else 0.6
    if spreads and max(spreads) > 1.0:
        conf -= 0.3
        warnings.append("Las capturas no coinciden (más de 1 mm): escanea más quieto, a un palmo de la banda.")
    final = {z: (round(v, 1) if v is not None else None) for z, v in prof.items()}
    if all(v is None for v in final.values()):
        conf = 0.0
        warnings.insert(0, "El sensor de profundidad no distingue las estrías en estas capturas: acerca el móvil a "
                           "un palmo (~15 cm) con la banda llenando la pantalla, o usa la foto del testigo de desgaste.")
    out = {"profundidad_mm": final, "confianza": round(max(0.1, conf), 2) if conf > 0 else 0.0, "origen": "auto",
           "avisos": warnings,
           "metodo_usado": "tof", "capturas_validas": len(per),
           "explicacion": explain(final, frames if burst else len(per))}
    if burst:
        out["frames"] = frames
    try:
        out["anotada"] = annotate(first[0], first[1], final) if first else None
    except Exception:  # noqa: BLE001 — the picture is a bonus; never break the measurement
        out["anotada"] = None
    return out


def truedepth_grooves(u: np.ndarray, depth: np.ndarray, bin_mm: float = 0.5) -> tuple[list[dict], dict]:
    """Grooves of ONE TrueDepth frame from its (u, depth) points: for each dip of the across-tread profile, the
    peak P above the ribs on both sides and the width at half depth (FWHM). Also the profile (for the picture)."""
    edges = np.arange(np.percentile(u, 1), np.percentile(u, 99), bin_mm)
    cen = edges[:-1] + bin_mm / 2
    order = np.argsort(u)
    us, ds = u[order], depth[order]
    cuts = np.searchsorted(us, edges)
    prof = np.array([np.median(ds[a:b]) if b - a >= 8 else np.nan for a, b in zip(cuts[:-1], cuts[1:])])
    sm = np.convolve(np.nan_to_num(prof), np.ones(3) / 3, mode="same")
    w, near, far = int(8 / bin_mm), int(4 / bin_mm), int(14 / bin_mm)
    found = []
    for j in range(w, len(sm) - w):
        if sm[j] != sm[j - w:j + w + 1].max() or sm[j] <= 0.7:
            continue
        left, right = sm[max(0, j - far):j - near], sm[j + near:j + far]
        if len(left) < 6 or len(right) < 6:
            continue  # at the edge of the map: no rib on one side to measure from
        rib = (np.percentile(left, 25) + np.percentile(right, 25)) / 2
        peak = float(sm[j] - rib)
        a = b = j
        while a > 0 and sm[a] > rib + peak / 2:
            a -= 1
        while b < len(sm) - 1 and sm[b] > rib + peak / 2:
            b += 1
        fwhm = (b - a) * bin_mm
        if peak >= 0.8 and 3.0 <= fwhm <= 25.0:
            found.append({"u_mm": float(cen[j]), "peak_mm": peak, "fwhm_mm": float(fwhm)})
    return found, {"u_mm": cen.tolist(), "depth_mm": np.nan_to_num(prof).tolist()}


def truedepth_factor(fwhm: float) -> float:
    """real depth / reading for a tyre whose grooves are `fwhm` mm wide at half depth (table TRUEDEPTH_K)."""
    w, k = zip(*TRUEDEPTH_K)
    return float(np.interp(fwhm, w, k))


def _match_frames(per: list[list[dict]], max_shift: float = 15.0, share: float = 0.75) -> list[list[dict]]:
    """Same groove across frames. u is relative to each frame's own plane, so frames are shifted against each
    other by a few mm (more if the phone moved): find the shift to the reference frame, then nearest groove.
    The views of a guided scan are further apart than the frames of one burst: wider `max_shift`, and a groove at
    the edge of the tread may be missing in some views (`share` of the frames it must be in)."""
    counts = [len(f) for f in per]
    most = max(counts)
    ref = np.array([g["u_mm"] for g in per[counts.index(most)]])  # the frame that sees the most candidates
    groups: list[list[dict]] = [[] for _ in ref]
    for f in per:
        if not f:
            continue
        uu = np.array([g["u_mm"] for g in f])
        best = (-1, -1e9, 0.0)
        for sh in np.arange(-max_shift, max_shift + 0.01, 0.5):
            dmin = np.abs(uu[:, None] + sh - ref[None, :]).min(axis=1)
            score = (int((dmin < 2.5).sum()), -float(dmin[dmin < 2.5].sum()))
            if score > best[:2]:
                best = (score[0], score[1], float(sh))
        for g in f:
            k = int(np.argmin(np.abs(g["u_mm"] + best[2] - ref)))
            if abs(g["u_mm"] + best[2] - ref[k]) < 3.0:
                groups[k].append(g)
    # a real groove is there in (almost) every frame; the shoulder blocks give a shallow dip in some frames only
    # (test5: 0.9 mm at the shoulder in 4 of 8 frames → reported as a 1.4 mm "groove" before this rule)
    return [g for g in groups if len(g) >= max(2, int(np.ceil(share * sum(1 for f in per if f))))]


def truedepth_repeatability(sd_frames: float, n: int) -> float:
    """1-sigma repeatability (mm) of a groove measured as the median of `n` frames that differ by `sd_frames` between
    them. Frames that agree (still phone) are ONE view: TRUEDEPTH_VIEW_SD. Frames that differ as much as two separate
    captures do are independent views and average down as 1/sqrt(n); in between, the independent share is
    (sd_frames / TRUEDEPTH_VIEW_SD)^2. Never better than the frames' own scatter allows."""
    share = min(1.0, (sd_frames / TRUEDEPTH_VIEW_SD) ** 2)
    rep = TRUEDEPTH_VIEW_SD * float(np.sqrt((1.0 - share) + share / max(n, 1)))
    return max(rep, sd_frames / float(np.sqrt(max(n, 1))))


RELIEF_CELL_MM = 2.0
RELIEF_SHAPE = (64, 96)   # rows across the tread, columns along the grooves: 128 x 192 mm


def tread_relief(u: np.ndarray, depth: np.ndarray, along: np.ndarray, grooves=()) -> dict | None:
    """The scanned tread as a small height map for the 3D view of the web app (D-050, optional `relieve` of the
    Level 3 answer): `z_mm[row][column]` = millimetres BELOW the rib surface as the sensor read them in one frame
    (before the gain; a groove is positive, null = not seen), rows across the tread, columns along the grooves,
    `celda_mm` per cell. `u0_mm` / `v0_mm` = centre of row 0 / column 0 in the tread frame of that view.
    `grooves` = [{"u_mm", "profundidad_mm", "zona"}] → `estrias` with the row each groove falls on, so the
    frontend can label them with the reported depth. None when less than a quarter of the map was seen."""
    rows, cols = RELIEF_SHAPE
    c = RELIEF_CELL_MM
    ok = np.isfinite(u) & np.isfinite(depth) & np.isfinite(along)
    u, depth, along = u[ok], depth[ok], along[ok]
    if len(u) < 500:
        return None
    u0 = float(np.percentile(u, 2) + np.percentile(u, 98)) / 2 - rows * c / 2      # lower edge of row 0
    v0 = float(np.percentile(along, 2) + np.percentile(along, 98)) / 2 - cols * c / 2
    iu, iv = np.floor((u - u0) / c).astype(int), np.floor((along - v0) / c).astype(int)
    inside = (iu >= 0) & (iu < rows) & (iv >= 0) & (iv < cols)
    acc, cnt = np.zeros(RELIEF_SHAPE), np.zeros(RELIEF_SHAPE)
    np.add.at(acc, (iu[inside], iv[inside]), depth[inside])
    np.add.at(cnt, (iu[inside], iv[inside]), 1)
    # single empty cells take the mean of their 3 x 3 neighbourhood when at least 3 neighbours were seen
    pa, pc, ps = np.pad(acc, 1), np.pad(cnt, 1), np.pad((cnt > 0).astype(float), 1)
    box = lambda m: sum(m[i:i + rows, j:j + cols] for i in range(3) for j in range(3))  # noqa: E731
    near_acc, near_cnt, near_cells = box(pa), box(pc), box(ps)
    z = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.where(near_cells >= 3, near_acc / np.maximum(near_cnt, 1), np.nan))
    seen = float(np.isfinite(z).mean())
    if seen < 0.25:
        return None
    z = np.clip(z, -2.0, 15.0)
    marks = []
    for g in grooves:
        row = int(np.floor((g["u_mm"] - u0) / c))
        if 0 <= row < rows:
            marks.append({"fila": row, "u_mm": round(float(g["u_mm"]), 1), "profundidad_mm": g.get("profundidad_mm"),
                          "zona": g.get("zona")})
    return {"celda_mm": c, "filas": rows, "columnas": cols, "u0_mm": round(u0 + c / 2, 1), "v0_mm": round(v0 + c / 2, 1),
            "cobertura": round(seen, 2), "estrias": marks,
            "z_mm": [[None if not np.isfinite(v) else round(float(v), 1) for v in line] for line in z]}


def medir_truedepth(caps: list[dict], exterior_right: bool = True, corregir: bool = True) -> dict:
    """iPhone TrueDepth burst (tof-ios). Each frame is measured on its own (no fusing: robust to a phone that moved;
    fusing the registered frames was tried in T-182 and changes nothing) and the per-groove median over frames is
    corrected for the sensor's smoothing (`truedepth_factor`: ~1 for wide grooves, large for narrow ones). Any
    number of grooves: interior = first, exterior = last, centro = the shallowest of the ones in between; all of
    them in `estrias`, each with its scatter between frames and the angle it was seen at. `calibracion` carries the
    repeatability and the total uncertainty (1 sigma) the confidence is built from.
    Guided multi-view scan (D-044, T-187): frames tagged `vista` by RodiDepth come from several views taken in one
    go. Each view is measured on its own (median of its frames), grooves are matched across views and the answer
    of a groove is the mean of its views without the outliers; the scatter BETWEEN VIEWS is what the repeatability
    is built from (`vistas`, `dispersion_mm`)."""
    frames = len(caps)
    view_of = truedepth_views(caps)
    if view_of:  # a few frames of every view (they repeat each other), every view counted once
        pick = []
        for v in sorted(set(view_of.values())):
            mine = [i for i in range(frames) if view_of[i] == v]
            pick += [mine[int(round(k))] for k in np.linspace(0, len(mine) - 1, min(len(mine), TRUEDEPTH_VIEW_FRAMES))]
        pick = sorted(set(pick))
    else:
        pick = sorted({int(round(i)) for i in np.linspace(0, frames - 1, min(frames, TRUEDEPTH_MAX_FRAMES))})
    per, shown, warnings = [], {}, []
    clouds: dict = {}   # frame → (u, depth, along) of the flattened tread, for the optional relief

    def measure(indices):
        for i in indices:
            try:
                p = points_mm(caps[i])
                if len(p) < 5000:
                    continue
                if len(p) > 60000:  # plenty for a profile; 4x faster (the noise is spatially correlated anyway)
                    p = p[np.random.default_rng(0).choice(len(p), 60000, replace=False)]
                u, depth, geo = tread_profile_points(p, geometry=True)
                found, prof_info = truedepth_grooves(u, depth)
                for g in found:
                    g["frame"] = i
                    g["dist_mm"], g["angle"] = view_geometry(geo, g["u_mm"])
                per.append(found)
                shown[i] = prof_info
                clouds[i] = (u.astype(np.float32), depth.astype(np.float32), np.asarray(geo["along"], np.float32))
            except Exception as e:  # noqa: BLE001 — one bad frame must not break the rest
                warnings.append(f"Captura descartada ({type(e).__name__}).")

    # one frame in three first; the rest only if the frames differ (phone moving = new views worth measuring):
    # the frames of a still burst repeat each other to 0.1 mm
    measure(pick if view_of else pick[::3])
    if view_of:
        groups = _match_frames(per, max_shift=25.0, share=0.5) if any(per) else []
    else:
        groups = _match_frames(per) if any(per) else []
    if not view_of and len(pick) > len(pick[::3]):
        scatter = [float(np.std([q["peak_mm"] for q in g])) for g in groups if len(g) >= 3]
        if not scatter or float(np.median(scatter)) >= 0.12:
            measure([i for k, i in enumerate(pick) if k % 3])
            per.sort(key=lambda f: f[0]["frame"] if f else -1)
            groups = _match_frames(per) if any(per) else []
    width = float(np.median([np.median([q["fwhm_mm"] for q in g]) for g in groups])) if groups else 0.0
    factor = truedepth_factor(width) if corregir and width > 0 else 1.0
    gs = []
    for g in groups:
        if view_of:  # one sample per view: the median of its frames
            by_view: dict = {}
            for q in g:
                by_view.setdefault(view_of[q["frame"]], []).append(q["peak_mm"])
            samples = np.array([float(np.median(v)) for v in by_view.values()])
        else:
            samples = np.array([q["peak_mm"] for q in g])
        vals = factor * samples
        med = float(np.median(vals))
        sd = 1.4826 * float(np.median(np.abs(vals - med))) if len(vals) >= 3 else float(np.ptp(vals)) / 2
        if view_of:  # mean of the views that agree (a view that saw the groove badly is left out)
            keep = np.abs(vals - med) <= max(0.6, 3.0 * sd) if len(vals) >= 4 else np.ones(len(vals), bool)
            med = float(vals[keep].mean())
            sd = float(np.std(vals[keep], ddof=1)) if keep.sum() >= 2 else TRUEDEPTH_VIEW_SD
            vals = vals[keep]
        gs.append({"depth": med, "peak": med / factor if view_of else float(np.median([q["peak_mm"] for q in g])),
                   "fwhm": float(np.median([q["fwhm_mm"] for q in g])), "spread": float(np.ptp(vals)), "n": len(vals),
                   "sd": sd, "rep": truedepth_repeatability(sd, len(vals)),
                   "dist": float(np.median([q["dist_mm"] for q in g])), "angle": float(np.median([q["angle"] for q in g])),
                   "members": {q["frame"]: q for q in g}})
    pooled = 0.0
    if view_of and gs:
        # the scatter between 3-5 views of ONE groove is a poor estimate of itself: pool the grooves
        pooled = float(np.sqrt(np.mean([q["sd"] ** 2 for q in gs])))
        for q in gs:
            q["rep"] = truedepth_repeatability(pooled, q["n"])
    if not exterior_right:
        gs = gs[::-1]
    final = {z: None for z in ZONES}
    raw = {z: None for z in ZONES}
    if len(gs) >= 3:
        mid = min(gs[1:-1], key=lambda q: q["depth"])
        chosen = {"interior": gs[0], "centro": mid, "exterior": gs[-1]}
    elif len(gs) == 2:
        chosen = {"interior": gs[0], "exterior": gs[1]}
    else:
        chosen = {"exterior": gs[0]} if gs else {}
    for z, q in chosen.items():
        if q["depth"] > MAX_PLAUSIBLE_MM:
            warnings.append(f"Estría {z}: {q['depth']:.1f} mm no es creíble: repite el escaneo.".replace(".", ",", 1))
            continue
        final[z], raw[z] = round(q["depth"], 1), round(q["peak"], 1)
    if all(v is None for v in final.values()):
        why = ("El sensor de profundidad no distingue las estrías en estas capturas: pon el móvil de frente a la "
               "banda, a 17-23 cm, con la banda llenando la pantalla, y repite el escaneo.")
        return {"profundidad_mm": final, "confianza": 0.0, "origen": "auto", "metodo_usado": "tof", "frames": frames,
                "repetir": True, "repetir_motivo": why, "avisos": [why, *warnings]}
    used = [q for z, q in chosen.items() if final[z] is not None]
    conf = 0.8 if len(per) >= 3 else 0.6
    penalty = 0.0
    redo = None   # the reason to scan again, if any (the first one found)
    if max(q["sd"] for q in used) > TRUEDEPTH_REDO_SD:  # robust scatter (the range grows with the number of frames)
        conf -= 0.3
        redo = (("Las vistas" if view_of else "Las capturas")
                + " no coinciden (más de 1 mm entre ellas): repite el escaneo.")
        warnings.append(redo)
    if len(gs) > 3:
        warnings.append(f"El neumático tiene {len(gs)} estrías: «centro» es la más gastada de las centrales.")
    # capture geometry (T-182): the reading is only as good as the view of each groove
    dist = float(np.median([q["dist"] for q in used]))
    if dist > TRUEDEPTH_MAX_DIST:
        penalty += 0.1
        warnings.append(f"El móvil estaba a {dist / 10:.0f} cm de la banda: acércalo a 17-23 cm y repite para afinar.")
    if dist > TRUEDEPTH_REDO_DIST and redo is None:
        redo = warnings[-1] = (f"El móvil estaba demasiado lejos de la banda ({dist / 10:.0f} cm): acércalo a "
                               "17-23 cm y repite el escaneo.")
    side = max(used, key=lambda q: abs(q["angle"]))
    if abs(side["angle"]) > TRUEDEPTH_REDO_ANGLE and redo is None:
        redo = (f"La banda se ha visto muy de lado ({abs(side['angle']):.0f}°): pon el móvil de frente a las "
                "estrías y repite el escaneo.")
        warnings.append(redo)
        penalty += 0.1
    elif abs(side["angle"]) > TRUEDEPTH_MAX_ANGLE:
        penalty += 0.1
        z_side = next(z for z, q in chosen.items() if q is side)
        warnings.append(f"La estría {z_side} se ha visto de lado ({abs(side['angle']):.0f}°) y puede leerse algo menos "
                        "profunda: centra el móvil sobre la banda y repite para afinar.")
    rep = max(q["rep"] for q in used)
    n_views = len({view_of[f[0]["frame"]] for f in per if f}) if view_of else 0
    if view_of and n_views < 3:
        warnings.append(f"Solo {n_views} vista(s) válida(s): mueve o inclina un poco el móvil entre pitido y pitido "
                        "para que el escaneo tome más.")
    out = {"profundidad_mm": final, "confianza": round(max(0.1, conf), 2), "origen": "auto", "avisos": warnings,
           "metodo_usado": "tof", "capturas_validas": len([f for f in per if f]), "frames": frames,
           "explicacion": explain(final, len([f for f in per if f]), sensor="Face ID del iPhone"),
           **({"vistas": n_views, "vistas_dispersion_mm": round(pooled, 2)} if view_of else {}),
           "estrias": [{"profundidad_mm": round(q["depth"], 1), "lectura_mm": round(q["peak"], 1),
                        "ancho_mm": round(q["fwhm"], 1), "dispersion_mm": round(q["sd"], 2),
                        "angulo_grados": round(q["angle"], 1)} for q in gs]}
    if view_of:
        out["explicacion"] = out["explicacion"].replace(
            f"{out['capturas_validas']} captura(s), mediana", f"{n_views} vistas distintas en un solo escaneo, media")
    if corregir:
        out["calibracion"] = {"sensor": "truedepth", "modelo": "simulacion", "neumaticos": TRUEDEPTH_TYRES,
                              "ancho_mm": round(width, 1), "factor": round(factor, 2), "lectura_mm": raw,
                              "distancia_mm": round(dist), "repetibilidad_mm": round(rep, 2),
                              "incertidumbre_mm": round(float(np.hypot(rep, TRUEDEPTH_CAL_MM)), 1)}
        if factor > 1.25:
            out["confianza"] = min(out["confianza"], 0.4)
            out["avisos"].append(f"Estrías estrechas (~{width:.0f} mm): el sensor Face ID las suaviza y la corrección "
                                 f"es grande (×{factor:.2f}); medida orientativa.".replace(".", ",", 1))
        else:
            out["confianza"] = min(out["confianza"], 0.5)
            out["avisos"].append("Medida con el sensor de profundidad Face ID del iPhone: orientativa (±1 mm).")
        out["confianza"] = round(max(0.1, out["confianza"] - penalty), 2)
    if redo:  # T-182 D: not good enough to show as a measurement — the reason goes first
        out["repetir"], out["repetir_motivo"] = True, redo
        out["avisos"] = [redo] + [a for a in out["avisos"] if a != redo]
        out["confianza"] = min(out["confianza"], 0.2)
    try:
        zones = [z for z in ZONES if final[z] is not None]
        fr = next(i for i in pick if all(i in chosen[z]["members"] for z in zones))  # a frame with all of them
        info = {**shown[fr], "grooves": [{"zone": z, "u_mm": chosen[z]["members"][fr]["u_mm"], "depth_mm": final[z],
                                          "width_mm": chosen[z]["members"][fr]["fwhm_mm"]} for z in zones]}
        out["anotada"] = annotate(caps[fr], info, final, title="Perfil a lo ancho de la banda (Face ID)")
    except Exception:  # noqa: BLE001 — the picture is a bonus; never break the measurement
        out["anotada"] = None
    if os.environ.get("RODI_N3_RELIEVE", "1") != "0":   # optional height map for the 3D view (D-050)
        try:
            zone_of = {id(q): z for z, q in chosen.items()}
            best = max(clouds, key=lambda i: sum(i in q["members"] for q in gs))   # the frame that saw most grooves
            marks = [{"u_mm": q["members"][best]["u_mm"], "profundidad_mm": round(q["depth"], 1),
                      "zona": zone_of.get(id(q))} for q in gs if best in q["members"]]
            rel = tread_relief(*clouds[best], grooves=marks)
            if rel:
                out["relieve"] = rel
        except Exception:  # noqa: BLE001 — a bonus for the 3D view; never break the measurement
            pass
    return out


TRUEDEPTH_VIEW_FRAMES = 4   # frames measured per view of a guided scan (the frames of one view repeat each other)


def truedepth_views(caps: list[dict]) -> dict:
    """{frame index: view} when the burst is a guided multi-view scan of tof-ios (every frame tagged `vista`, at
    least two views); {} for a plain burst."""
    tags = [c.get("vista") for c in caps]
    if any(t is None for t in tags) or len(set(tags)) < 2:
        return {}
    return {i: int(t) for i, t in enumerate(tags)}


def combinar_medidas(medidas: list[dict]) -> dict:
    """Several TrueDepth scans of the SAME tyre (phone lifted and placed again, same side on the right) → one
    answer: per zone the mean of the scans that measured it. Each scan is another view of the sensor's static
    speckle, so the repeatability improves as 1/sqrt(scans) (measured on the 7 captures of tyre R01, see
    `truedepth_scans`). The calibration uncertainty does not average out."""
    ok = [m for m in medidas if any(v is not None for v in (m.get("profundidad_mm") or {}).values())]
    if not ok:
        return medidas[0] if medidas else {"profundidad_mm": {z: None for z in ZONES}, "confianza": 0.0,
                                           "origen": "auto", "avisos": ["Sin escaneos."], "metodo_usado": "tof"}
    if len(ok) == 1:
        return ok[0]
    out = {k: v for k, v in ok[0].items() if k != "estrias"}
    final, spread = {}, []
    for z in ZONES:
        vals = [m["profundidad_mm"][z] for m in ok if m["profundidad_mm"].get(z) is not None]
        final[z] = round(float(np.mean(vals)), 1) if len(vals) > len(ok) / 2 else None
        if final[z] is not None and len(vals) >= 2:
            spread.append(float(np.ptp(vals)))
    out["profundidad_mm"] = final
    out["escaneos"] = len(ok)
    out["avisos"] = list(dict.fromkeys(a for m in ok for a in m.get("avisos", []) if "repite para afinar" not in a))
    out["confianza"] = min(m.get("confianza", 0.0) for m in ok)
    if spread and max(spread) > 1.5:
        out["avisos"].append("Los escaneos no coinciden (más de 1,5 mm): repítelos sobre el mismo tramo de banda.")
        out["confianza"] = round(max(0.1, out["confianza"] - 0.2), 2)
    cals = [m["calibracion"] for m in ok if m.get("calibracion")]
    if cals:
        rep = float(np.sqrt(np.mean([c.get("repetibilidad_mm", TRUEDEPTH_VIEW_SD) ** 2 for c in cals]) / len(cals)))
        out["calibracion"] = {**cals[0], "repetibilidad_mm": round(rep, 2),
                              "incertidumbre_mm": round(float(np.hypot(rep, TRUEDEPTH_CAL_MM)), 1)}
    out["explicacion"] = explain(final, len(ok), sensor="Face ID del iPhone").replace("captura(s)", "escaneo(s)")
    return out


def explain(prof: dict, n_caps: int, sensor: str = "ToF del móvil") -> str:
    """Short user-facing text (Spanish, like the rest of the N3 answers)."""
    vals = {z: v for z, v in prof.items() if v is not None}
    if not vals:
        return f"No se han podido medir las estrías con el sensor de profundidad {sensor}."
    txt = (f"Medido con el sensor de profundidad {sensor} ({n_caps} captura(s), mediana): la superficie de la "
           "banda es un plano y cada estría es lo que se hunde por debajo.")
    if len(set(vals.values())) > 1:
        z, v = min(vals.items(), key=lambda kv: kv[1])
        txt += f" Estría más gastada: {z} ({v:.1f} mm).".replace(".", ",", 1)
    return txt + " Diagnóstico rápido en recepción: orientativo, lo confirma el mecánico."


def _profile_plot(prof_info: dict, final: dict, H: int = 480, title: str = "Perfil a lo ancho de la banda (ToF)"):
    """Profile across the tread with the measured grooves (right half of the explanatory picture)."""
    import cv2
    # profile plot
    W = 640
    plot = np.full((H, W, 3), 30, np.uint8)
    u = np.asarray(prof_info["u_mm"], float)
    dep = np.asarray(prof_info["depth_mm"], float)
    if len(u) > 1:
        x = lambda v: int(40 + (v - u.min()) / max(np.ptp(u), 1e-6) * (W - 80))  # noqa: E731
        top, scale = 90, (H - 160) / max(10.0, float(np.nanmax(dep)) + 1)
        y = lambda mm: int(top + mm * scale)  # noqa: E731
        cv2.line(plot, (40, y(0)), (W - 40, y(0)), (90, 220, 240), 1, cv2.LINE_AA)  # tread surface
        pts = np.array([[x(a), y(max(b, 0))] for a, b in zip(u, dep)], np.int32)
        cv2.polylines(plot, [pts], False, (255, 255, 255), 2, cv2.LINE_AA)
        colours = {"ilegal": (40, 40, 220), "cambiar": (40, 140, 255), "planificar": (40, 210, 240), "correcto": (80, 200, 80)}
        for g in prof_info.get("grooves", []):
            mm = final.get(g["zone"])
            if mm is None:
                continue
            state = "ilegal" if mm < 1.6 else "cambiar" if mm < 3 else "planificar" if mm < 4 else "correcto"
            col = colours[state]
            cx = x(g["u_mm"])
            cv2.line(plot, (cx, y(0)), (cx, y(mm)), col, 3, cv2.LINE_AA)
            label = f"{g['zone'].upper()} {mm:.1f} mm".replace(".", ",")
            (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
            cv2.putText(plot, label, (max(5, min(W - tw - 5, cx - tw // 2)), y(mm) + 28), cv2.FONT_HERSHEY_SIMPLEX,
                        0.55, col, 2, cv2.LINE_AA)
    cv2.putText(plot, title, (20, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (255, 255, 255), 2, cv2.LINE_AA)
    return plot


def annotate(cap: dict, prof_info: dict, final: dict, title: str = "Perfil a lo ancho de la banda (ToF)") -> str | None:
    """Explanatory picture for the app/demo: coloured depth map (left) + profile across the tread with the 3
    grooves and their mm (right). Saved in data/cache/nivel3/, returned as "n3/<file>.jpg"."""
    import cv2
    import hashlib
    cache = Path(__file__).resolve().parent.parent / "data" / "cache" / "nivel3"
    d = depth_metres(cap) * 1000.0
    ok = np.isfinite(d)
    # colour = how far each pixel sinks below the tread surface (the phone's tilt is removed with a robust
    # plane fit in image coordinates), so the grooves stand out instead of the distance gradient
    ii, jj = np.nonzero(ok)
    A = np.c_[ii, jj, np.ones(len(ii))]
    sel = np.ones(len(ii), bool)
    for _ in range(3):
        coef, *_ = np.linalg.lstsq(A[sel], d[ok][sel], rcond=None)
        r = d[ok] - A @ coef
        sel = np.abs(r - np.median(r)) < 2.0 * 1.4826 * np.median(np.abs(r - np.median(r))) + 1e-6
    sink = np.zeros(d.shape)
    sink[ok] = np.clip(r, 0, None)
    sink = cv2.GaussianBlur(sink.astype(np.float32), (0, 0), 1.0)
    norm = np.clip(255 * sink / 8.0, 0, 255).astype(np.uint8)  # 0 … 8 mm below the surface
    heat = cv2.applyColorMap(255 - norm, cv2.COLORMAP_TURBO)  # deep = blue/dark, surface = red
    heat[~ok] = 30
    H = 480
    heat = cv2.resize(heat, (int(heat.shape[1] * H / heat.shape[0]), H), interpolation=cv2.INTER_NEAREST)
    plot = _profile_plot(prof_info, final, H, title=title)
    img = np.hstack([heat, np.full((H, 8, 3), 20, np.uint8), plot])
    cache.mkdir(parents=True, exist_ok=True)
    name = "tof_" + hashlib.sha1(cap["datos_b64"][:4000].encode()).hexdigest()[:12] + ".jpg"
    cv2.imwrite(str(cache / name), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return f"n3/{name}"


# ---------------------------------------------------------------- point clouds (iPhone TrueDepth scans: PLY / OBJ / XYZ)
CLOUD_EXT = (".ply", ".obj", ".xyz", ".pts", ".txt", ".pcd")
CAPTURE_EXT = (".json", ".json.gz", ".json.zz")
_PLY_TYPES = {"char": "i1", "int8": "i1", "uchar": "u1", "uint8": "u1", "short": "i2", "int16": "i2", "ushort": "u2",
              "uint16": "u2", "int": "i4", "int32": "i4", "uint": "u4", "uint32": "u4", "float": "f4", "float32": "f4",
              "double": "f8", "float64": "f8"}


def load_cloud(path) -> np.ndarray:
    """(N, 3) points in mm from a PLY (ascii / binary), OBJ ('v x y z') or text (x y z per line) file. Scanning
    apps export metres: a cloud spanning less than 10 units is taken as metres."""
    data = Path(path).read_bytes()
    if data[:3] == b"ply":
        end = data.index(b"end_header")
        start = data.index(b"\n", end) + 1
        fmt, elements = "ascii", []
        for line in data[:end].decode("ascii", "replace").splitlines():
            t = line.split()
            if not t:
                continue
            if t[0] == "format":
                fmt = t[1]
            elif t[0] == "element":
                elements.append((t[1], int(t[2]), []))
            elif t[0] == "property" and elements:
                elements[-1][2].append((t[-1], "list" if t[1] == "list" else _PLY_TYPES[t[1]]))
        if not elements or elements[0][0] != "vertex":
            raise ValueError("PLY without a leading vertex element")
        _, n, props = elements[0]
        names = [q[0] for q in props]
        if fmt == "ascii":
            rows = [r.split() for r in data[start:].split(b"\n")[:n] if r.strip()]
            arr = np.array([r[:len(props)] for r in rows], dtype=float)
            xyz = arr[:, [names.index(k) for k in "xyz"]]
        else:
            order = "<" if "little" in fmt else ">"
            v = np.frombuffer(data, dtype=np.dtype([(nm, order + ty) for nm, ty in props]), count=n, offset=start)
            xyz = np.c_[v["x"], v["y"], v["z"]].astype(float)
    else:
        pts = []
        for line in data.decode("utf-8", "replace").splitlines():
            t = line.replace(",", " ").replace(";", " ").split()
            if t and t[0] == "v":
                t = t[1:]
            if len(t) < 3:
                continue
            try:
                pts.append((float(t[0]), float(t[1]), float(t[2])))
            except ValueError:
                continue
        xyz = np.array(pts, dtype=float).reshape(-1, 3)
    xyz = xyz[np.isfinite(xyz).all(axis=1)]
    if len(xyz) and float(np.ptp(xyz, axis=0).max()) < 10.0:
        xyz = xyz * 1000.0
    return xyz


def cloud_grooves(p: np.ndarray, exterior_right: bool = True, bin_mm: float = 1.0, min_depth: float = 1.0,
                  window_mm: float = 110.0, slices: int = 6):
    """Grooves of a tread point cloud (mm, any orientation). Measured like a depth gauge: for each groove,
    floor minus the top of the two ribs beside it, in `slices` cuts along the groove → median and spread.
    Returns (zones dict, info) or (None, reason)."""
    rnd = np.random.default_rng(0)
    if len(p) > 300_000:
        p = p[rnd.choice(len(p), 300_000, replace=False)]
    if len(p) < 2000:
        return None, "too few points"
    c = np.median(p, axis=0)
    q = p
    for _ in range(2):  # tread-sized window around the centre of the scan
        q = p[np.linalg.norm(p - c, axis=1) < window_mm]
        if len(q) < 2000:
            return None, "too few points near the centre of the scan"
        c = np.median(q, axis=0)
    rel = q - c
    e1, e2, n = np.linalg.svd(rel[:: max(1, len(rel) // 50_000)], full_matrices=False)[2]
    a, b, h = rel @ e1, rel @ e2, rel @ n
    A = np.c_[np.ones_like(a), a, b, a * a, a * b, b * b]  # the tread is curved: robust quadratic surface
    sel = np.ones(len(h), bool)
    r = h
    for it in range(8):
        coef, *_ = np.linalg.lstsq(A[sel], h[sel], rcond=None)
        r = h - A @ coef
        sig = 1.4826 * float(np.median(np.abs(r[sel] - np.median(r[sel])))) + 1e-6
        if it == 2:  # which side is "down"? grooves (and shoulders) are the long tail of the residuals
            lo, hi = np.percentile(r, [3, 97])
            if hi > -lo:
                n, h, r = -n, -h, -r
        # first symmetric; once oriented keep the rib tops only (grooves must not pull the surface down)
        sel = (np.abs(r) < 2.5 * sig) if it < 2 else ((r > -1.5 * sig) & (r < 2.5 * sig))
        if sel.sum() < 500:
            return None, "no dominant surface"
    sink = -r  # > 0 below the tread surface
    best = (-1.0, e1)
    for ang in np.radians(np.arange(0, 180, 3)):  # across the tread = direction with the most profile contrast
        d = np.cos(ang) * e1 + np.sin(ang) * e2
        uu = rel @ d
        bb = np.floor((uu - uu.min()) / 2.0).astype(int)
        cnt = np.bincount(bb)
        mean = np.bincount(bb, weights=sink) / np.maximum(cnt, 1)
        var = float(np.var(mean[cnt >= 15])) if (cnt >= 15).sum() > 5 else 0.0
        if var > best[0]:
            best = (var, d)
    across = best[1]
    right = np.cross([0.0, 1.0, 0.0], n)  # viewer's right if the scan is gravity-aligned (y up, ARKit)
    ref = right if abs(float(across @ right)) > 0.3 else np.eye(3)[int(np.argmax(np.abs(across)))]
    if float(across @ ref) < 0:
        across = -across
    along = np.cross(n, across)
    u, v = rel @ across, rel @ along
    edges = np.arange(np.percentile(u, 1), np.percentile(u, 99) + bin_mm, bin_mm)
    idx = np.digitize(u, edges)
    prof = np.full(len(edges), np.nan)
    for i in range(1, len(edges)):
        m = idx == i
        if m.sum() >= 8:
            prof[i - 1] = np.median(sink[m])
    sm = prof.copy()
    for i in range(len(prof)):
        win = prof[max(0, i - 1): i + 2]
        if np.isfinite(win).any():
            sm[i] = np.nanmean(win)
    sunk = np.nan_to_num(sm, nan=0) > min_depth
    valid = np.nonzero(np.isfinite(sm))[0]
    first, last = (valid[0], valid[-1]) if len(valid) else (0, len(sm) - 1)
    surf = sm[np.isfinite(sm) & (np.nan_to_num(sm) < min_depth)]
    noise = 1.4826 * float(np.median(np.abs(np.diff(surf)))) if len(surf) > 5 else 0.0
    runs, i = [], 0
    while i < len(sunk):
        if sunk[i]:
            j = i
            while j < len(sunk) and sunk[j]:
                j += 1
            if 3.0 <= (j - i) * bin_mm <= 25.0 and i > first + 1 and j - 1 < last - 1 \
                    and max(min_depth, 4.0 * noise) < np.nanmax(prof[i:j]) <= 14.0:
                runs.append((float(edges[i]), float(edges[min(j, len(edges) - 1)])))
            i = j
        else:
            i += 1
    in_groove = np.zeros(len(u), bool)
    for u0, u1 in runs:
        in_groove |= (u > u0 - 1.0) & (u < u1 + 1.0)

    def gauge(mask, u0, u1):
        """Depth-gauge reading on the points of `mask`: groove floor minus the rib tops on both sides."""
        tops = [float(np.median(sink[m])) for m in (mask & ~in_groove & (u > u0 - 9.0) & (u < u0 - 1.0),
                                                   mask & ~in_groove & (u > u1 + 1.0) & (u < u1 + 9.0)) if m.sum() >= 12]
        w = u1 - u0
        core = mask & (u > u0 + w / 4) & (u < u1 - w / 4)
        if not tops or core.sum() < 12:
            return None
        k = np.floor((u[core] - u0) / bin_mm).astype(int)
        meds = [float(np.median(sink[core][k == b])) for b in np.unique(k) if (k == b).sum() >= 4]
        if not meds:
            return None
        return float(np.percentile(meds, 75)) - float(np.mean(tops))  # p75 of the floor bins: the floor is rounded

    found = []
    for u0, u1 in runs:
        near = (u > u0 - 9.0) & (u < u1 + 9.0)
        whole = gauge(near, u0, u1)
        if whole is None:
            continue
        cuts = np.quantile(v[near], np.linspace(0, 1, slices + 1))
        vals = [g for g in (gauge(near & (v >= cuts[k]) & (v <= cuts[k + 1]), u0, u1) for k in range(slices))
                if g is not None]
        depth = float(np.median(vals)) if len(vals) >= 3 else whole
        spread = 1.4826 * float(np.median(np.abs(np.asarray(vals) - depth))) if len(vals) >= 3 else None
        if depth > min_depth:
            found.append({"u_mm": (u0 + u1) / 2, "depth_mm": depth, "width_mm": u1 - u0, "spread_mm": spread,
                          "slices": len(vals)})
    found.sort(key=lambda g: g["u_mm"])  # left → right
    if not exterior_right:
        found = found[::-1]
    out = {z: None for z in ZONES}
    if len(found) >= 3:  # 4+ grooves: the centre zone is the most worn of the inner ones
        inner = min(found[1:-1], key=lambda g: g["depth_mm"])
        picked = list(zip(ZONES, (found[0], inner, found[-1])))
    else:
        picked = list(zip(("interior", "exterior") if len(found) == 2 else ("exterior",), found))
    for z, g in picked:
        out[z] = g["depth_mm"]
        g["zone"] = z
    info = {"u_mm": edges.tolist(), "depth_mm": np.nan_to_num(prof, nan=0).tolist(), "grooves": found,
            "points": int(len(q)), "noise_mm": noise,
            "_raster": (u, v, sink)}
    return out, info


def medir_nube(nube, exterior_right: bool = True, metodo: str = "truedepth") -> dict:
    """Same contract as `medir_xr`, from a 3D scan of the tread (file path or (N, 3) array; mm or metres)."""
    warnings: list[str] = []
    null = {"profundidad_mm": {z: None for z in ZONES}, "confianza": 0.0, "origen": "auto", "metodo_usado": metodo,
            "avisos": ["El escaneo 3D no distingue las estrías: escanea solo la banda de rodadura, a 25-30 cm, "
                       "despacio, o usa la foto del testigo de desgaste."]}
    try:
        p = load_cloud(nube) if isinstance(nube, (str, Path)) else np.asarray(nube, float)
        if len(p) and float(np.ptp(p, axis=0).max()) < 10.0:
            p = p * 1000.0
        g, info = cloud_grooves(p, exterior_right=exterior_right)
    except Exception as e:  # noqa: BLE001 — a broken file must never break the request
        null["avisos"].append(f"Nube de puntos ilegible ({type(e).__name__}).")
        return null
    if g is None or all(v is None for v in g.values()):
        return null
    conf = 0.8
    final = {}
    by_zone = {f.get("zone"): f for f in info["grooves"]}
    for z in ZONES:
        v = g[z]
        if v is not None and v > MAX_PLAUSIBLE_MM + 3:
            warnings.append(f"Estría {z}: {v:.1f} mm no es creíble: repite el escaneo.".replace(".", ",", 1))
            v = None
        if v is None:
            warnings.append(f"Estría {z} sin medida: repite el escaneo o usa la foto del testigo.")
            conf -= 0.15
        else:
            sp = by_zone.get(z, {}).get("spread_mm")
            if sp is None or sp > 0.7:
                conf -= 0.2
                warnings.append(f"Estría {z}: la medida varía a lo largo de la estría, tómala como orientativa.")
        final[z] = round(v, 1) if v is not None else None
    if all(v is None for v in final.values()):
        return null
    out = {"profundidad_mm": final, "confianza": round(max(0.1, conf), 2), "origen": "auto", "avisos": warnings,
           "metodo_usado": metodo, "puntos": info["points"],
           "explicacion": explain(final, 1).replace("sensor de profundidad ToF del móvil (1 captura(s), mediana)",
                                                    "escaneo 3D del sensor de profundidad del móvil")}
    try:
        out["anotada"] = annotate_cloud(info, final)
    except Exception:  # noqa: BLE001
        out["anotada"] = None
    return out


def annotate_cloud(info: dict, final: dict) -> str | None:
    """Picture for the app: the scan seen from above coloured by depth below the tread (left) + profile (right)."""
    import cv2
    import hashlib
    u, v, sink = info["_raster"]
    H = 480
    scale = 2.0  # px per mm
    w = int(np.clip(np.ptp(u) * scale, 60, 520))
    iu = np.clip(((u - u.min()) / max(np.ptp(u), 1e-6) * (w - 1)).astype(int), 0, w - 1)
    iv = np.clip(((v - v.min()) / max(np.ptp(v), 1e-6) * (H - 1)).astype(int), 0, H - 1)
    acc, cnt = np.zeros((H, w)), np.zeros((H, w))
    np.add.at(acc, (iv, iu), np.clip(sink, 0, None))
    np.add.at(cnt, (iv, iu), 1)
    mean = cv2.GaussianBlur((acc / np.maximum(cnt, 1)).astype(np.float32), (0, 0), 1.2)
    cover = cv2.GaussianBlur((cnt > 0).astype(np.float32), (0, 0), 1.2)
    val = np.where(cover > 0.05, mean / np.maximum(cover, 1e-3), 0)
    heat = cv2.applyColorMap(255 - np.clip(255 * val / 8.0, 0, 255).astype(np.uint8), cv2.COLORMAP_TURBO)
    heat[cover <= 0.05] = 30
    plot = _profile_plot(info, final, H, "Perfil a lo ancho de la banda (escaneo 3D)")
    img = np.hstack([heat, np.full((H, 8, 3), 20, np.uint8), plot])
    cache = Path(__file__).resolve().parent.parent / "data" / "cache" / "nivel3"
    cache.mkdir(parents=True, exist_ok=True)
    name = "nube_" + hashlib.sha1(np.round(sink[:2000], 3).tobytes()).hexdigest()[:12] + ".jpg"
    cv2.imwrite(str(cache / name), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return f"n3/{name}"


def medir_archivo(path, exterior_right: bool = True, corregir: bool = True) -> dict:
    """One entry point for every depth-sensor file: point cloud (PLY/OBJ/XYZ) or captures JSON (.json / .json.gz)."""
    if Path(path).suffix.lower() in CLOUD_EXT:
        return medir_nube(path, exterior_right=exterior_right)
    return medir_xr(load_captures(path), exterior_right=exterior_right, corregir=corregir)


def truedepth_gain(folder) -> dict:
    """Error of the TrueDepth route on every capture of `folder` with caliper/gauge truth in `medidas.csv`
    (nothing is fitted: the correction comes from the simulated sensor, see TRUEDEPTH_K). Per tyre: MAE and bias."""
    import csv
    folder = Path(folder)
    truth: dict = {}
    with open(folder / "medidas.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            zone = (row.get("zona") or "").strip().lower()
            if zone in ZONES and (row.get("metodo") or "").strip().lower() != "estimate":
                try:
                    truth.setdefault(_stem((row.get("archivo") or "").strip()), []).append(
                        float(str(row["mm_real"]).replace(",", ".")))
                except ValueError:
                    pass
    errs: dict = {}
    for f in sorted(folder.iterdir()):
        t = truth.get(_stem(f.name))
        if not t or not f.name.endswith(CAPTURE_EXT):
            continue
        caps = load_captures(f)
        if not (is_truedepth(caps) and is_burst(caps)):
            continue
        r = medir_truedepth(caps)
        real = float(np.median(t))  # every groove of these tyres has the same manual depth
        k = (r.get("calibracion") or {}).get("factor", 1.0)
        for g in r.get("estrias", []):
            errs.setdefault(_stem(f.name).split("_")[0], []).append(g["profundidad_mm"] - real)
            print(f"{f.name:<26} read {g['lectura_mm']:.1f} x{k:.2f} = {g['profundidad_mm']:.1f}   caliper {real:.1f}   "
                  f"error {g['profundidad_mm'] - real:+.1f}")
    out = {t: {"grooves": len(e), "mae_mm": round(float(np.mean(np.abs(e))), 2), "bias_mm": round(float(np.mean(e)), 2),
               "worst_mm": round(float(np.max(np.abs(e))), 2)} for t, e in errs.items()}
    for t, v in out.items():
        print(t, v)
    return out


def truedepth_scans(folder, k: int = 3) -> dict:
    """What several scans of the same tyre buy (T-182): for every tyre of `folder` with at least `k` TrueDepth
    captures, the scatter of one groove between single scans against the scatter between the means of `k` scans
    (`combinar_medidas`, every combination). Grooves are matched by position; a capture taken from the other side
    (its narrowest groove at the other end) is turned round first. Truth is not needed: this is repeatability."""
    from itertools import combinations
    folder = Path(folder)
    by_tyre: dict = {}
    for f in sorted(folder.iterdir()):
        if not f.name.endswith(CAPTURE_EXT):
            continue
        caps = load_captures(f)
        if not (is_truedepth(caps) and is_burst(caps)):
            continue
        r = medir_truedepth(caps)
        gs = r.get("estrias") or []
        if len(gs) != 3 or any(v is None for v in r["profundidad_mm"].values()):
            continue
        by_tyre.setdefault(_stem(f.name).split("_")[0], []).append(r)
    out = {}
    for tyre, rs in by_tyre.items():
        if len(rs) < k:
            continue
        narrow = [int(np.argmin([g["ancho_mm"] for g in r["estrias"]])) for r in rs]
        side = 0 if narrow.count(0) >= narrow.count(2) else 2
        for r, nw in zip(rs, narrow):
            if nw == 2 - side and nw != 1:  # seen from the other side: interior <-> exterior
                p = r["profundidad_mm"]
                p["interior"], p["exterior"] = p["exterior"], p["interior"]
        one = np.array([[r["profundidad_mm"][z] for z in ZONES] for r in rs])
        many = np.array([[combinar_medidas(list(c))["profundidad_mm"][z] for z in ZONES] for c in combinations(rs, k)])
        out[tyre] = {"scans": len(rs), "one_scan_sd_mm": [round(float(v), 2) for v in one.std(axis=0)],
                     f"{k}_scans_sd_mm": [round(float(v), 2) for v in many.std(axis=0)],
                     "one_scan_range_mm": [round(float(v), 1) for v in np.ptp(one, axis=0)],
                     f"{k}_scans_range_mm": [round(float(v), 1) for v in np.ptp(many, axis=0)],
                     "tyre_mean_sd_mm": [round(float(one.mean(axis=1).std()), 2), round(float(many.mean(axis=1).std()), 2)]}
        print(tyre, out[tyre])
    return out


def synthetic_cloud(depths=(6.0, 4.5, 3.0), seed=0, noise_mm=0.3, n=150_000, metres=True, sipes=True,
                    tilt_deg=12.0) -> np.ndarray:
    """Tread patch of a tyre as a 3D scan would see it: cylinder (radius 310 mm) with a crowned profile, three
    circumferential grooves 8 mm wide (interior at −x, exterior at +x for a viewer with y up), shallow lateral
    sipes on the shoulders, isotropic noise, a random small rotation, in metres like the scanning apps."""
    rnd = np.random.default_rng(seed)
    x = rnd.uniform(-85, 85, n)
    th = rnd.uniform(-0.3, 0.3, n)
    r = 310.0 - x * x / (2 * 600.0)
    for d, cx in zip(depths, (-45.0, 0.0, 45.0)):
        r = np.where(np.abs(x - cx) < 4.0, r - d, r)
    if sipes:
        arc = 310.0 * th
        r = np.where((np.abs(x) > 58) & (np.abs((arc % 30.0) - 15.0) < 1.5), r - 2.5, r)
    pts = np.c_[x, r * np.sin(th), r * np.cos(th)] + rnd.normal(0, noise_mm, (n, 3))
    ax, ay, az = np.radians(rnd.uniform(-tilt_deg, tilt_deg, 3))
    Rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    Ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
    Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
    pts = pts @ (Rz @ Ry @ Rx).T + rnd.uniform(-500, 500, 3)
    return pts / 1000.0 if metres else pts


def write_ply(path, pts: np.ndarray) -> None:
    """Binary little-endian PLY with float x y z (what the scanning apps export)."""
    pts = np.asarray(pts, "<f4")
    head = f"ply\nformat binary_little_endian 1.0\nelement vertex {len(pts)}\nproperty float x\nproperty float y\n" \
           "property float z\nend_header\n"
    Path(path).write_bytes(head.encode("ascii") + pts.tobytes())


# ---------------------------------------------------------------- synthetic ToF-like captures
def synthetic_burst(depths=(6.0, 4.5, 3.0), frames=60, seed=0, **kw) -> list[dict]:
    """A still raw-ToF burst (tof-android): `frames` DEPTH16 frames of one scene, 320×240, 1.5 % range noise."""
    kw = {"w": 320, "h": 240, "noise_rel": 0.015, "fov_deg": 72.0, **kw}
    return [synthetic_capture(depths, seed=seed, fmt="depth16", noise_seed=i, **kw) for i in range(frames)]


def synthetic_capture(depths=(6.0, 4.5, 3.0), seed=0, w=240, h=180, dist_mm=200.0, tilt_deg=None,
                      noise_rel=0.005, fov_deg=60.0, blur_px=0.0, fmt="luminance-alpha", noise_seed=None) -> dict:
    """One capture in the escaneo.html format: camera ~dist_mm above the tread, slight tilt; grooves run along the
    image y axis; interior on the left, exterior on the right. ToF-like noise: Gaussian ∝ distance, 1 mm
    quantisation (uint16 mm), smoothing and flying pixels on edges.
    `fmt="depth16"`: Android DEPTH16 samples (raw ToF, tof-android). `noise_seed`: same scene (`seed`), different
    noise → frames of a still burst."""
    rnd = np.random.default_rng(seed)
    tilt = np.radians(tilt_deg if tilt_deg is not None else rnd.uniform(-12, 12))
    f = 1 / np.tan(np.radians(fov_deg) / 2)  # NDC focal (P[0] = P[5])
    P = np.eye(4)
    P[0, 0], P[1, 1] = f, f * w / h
    P[2, 2], P[2, 3], P[3, 2], P[3, 3] = -1.0, -0.02, -1.0, 0.0
    jj, ii = np.meshgrid(np.arange(w), np.arange(h))
    ndc_x, ndc_y = 2 * (jj + 0.5) / w - 1, 1 - 2 * (ii + 0.5) / h
    rx, ry = ndc_x / P[0, 0], ndc_y / P[1, 1]  # ray direction (rx, ry, −1)
    # tread plane: z_world = 0, camera at height dist, tilted about the x axis
    ct, st = np.cos(tilt), np.sin(tilt)
    dy, dz = ry * ct - st, ry * st + ct  # ray direction in the world (camera looks down −z_world)
    xs = (-35.0, 0.0, 35.0)
    off = rnd.uniform(-5, 5)
    t = dist_mm / dz  # hit on the surface
    xw = rx * t
    floor = np.zeros_like(xw)
    for dmm, cx in zip(depths, xs):
        inside = np.abs(xw - (cx + off)) < 4.5
        floor = np.where(inside, dmm, floor)
    t = (dist_mm + floor) / dz  # hit on the groove floor where inside a groove
    z_cam = t  # depth along the camera axis (ARCore depth = perpendicular distance)
    if blur_px > 0:  # ARCore smooths the depth map spatially: narrow grooves lose contrast
        import cv2
        z_cam = cv2.GaussianBlur(z_cam.astype(np.float32), (0, 0), blur_px).astype(np.float64)
    if noise_seed is not None:
        rnd = np.random.default_rng(1_000_003 * seed + noise_seed)
    z_cam += rnd.normal(0, noise_rel * dist_mm, z_cam.shape)
    # flying pixels / mixed depth at groove walls
    edge = np.abs(np.diff(floor, axis=1, prepend=floor[:, :1])) > 0
    z_cam[edge] = z_cam[edge] - floor[edge] * rnd.uniform(0, 1, edge.sum())
    raw = np.clip(np.round(z_cam), 1, 65535).astype("<u2")  # uint16 millimetres
    raw[rnd.random(raw.shape) < 0.01] = 0  # dropouts
    if fmt == "depth16":  # 13 bits of mm + confidence in the top 3 bits (0 = 100 %, 1 = 0 %)
        raw = (raw & 0x1FFF).astype("<u2")
        junk = rnd.random(raw.shape) < 0.01  # wrong samples that the sensor itself flags as 0 % confidence
        raw[junk] = ((raw[junk] + 40) & 0x1FFF) | (1 << 13)
    return {"ancho": w, "alto": h, "raw_to_m": 0.001, "formato": fmt,
            "datos_b64": base64.b64encode(raw.tobytes()).decode(),
            "norm_depth_from_norm_view": np.eye(4).T.ravel().tolist(),
            "proyeccion": P.T.ravel().tolist(), "pose_vista": np.eye(4).ravel().tolist(), "vista_px": [w, h]}


def bench(n: int = 10, captures: int = 5, **kw):
    errs, missing = [], 0
    for k in range(n):
        truth = tuple(float(x) for x in np.random.default_rng(900 + k).uniform(1.8, 8.0, 3))
        caps = [synthetic_capture(truth, seed=100 * k + i, **kw) for i in range(captures)]
        r = medir_xr(caps)
        row = []
        for z, v in zip(ZONES, truth):
            m = r["profundidad_mm"][z]
            if m is None:
                missing += 1
                row.append(f"{z[:3]} —/{v:.1f}")
            else:
                errs.append(m - v)
                row.append(f"{z[:3]} {m:.1f}/{v:.1f}")
        print(f"{k:>2}  " + "  ".join(row))
    e = np.array(errs)
    print(f"\nMAE {np.abs(e).mean():.3f} mm · bias {e.mean():+.3f} · grooves {len(e)}/{3 * n} · missing {missing}")
    return e


TWI_MM = 1.6          # height of the wear indicators above the groove floor (legal limit)
TWI_CELL_MM = 0.5     # cell of the tread map


def tread_map(caps: list[dict], frames: int = 6) -> np.ndarray:
    """Depth below the tread surface (mm) on a regular grid: rows = across the tread, columns = along the grooves,
    `TWI_CELL_MM` per cell, NaN where nothing was seen. Mean of `frames` evenly spaced frames of a STILL burst (each
    frame is flattened on its own; they agree to 0.1 mm, so no registration)."""
    half_u, half_v = 90.0, 130.0
    shape = (int(2 * half_u / TWI_CELL_MM), int(2 * half_v / TWI_CELL_MM))
    acc, cnt = np.zeros(shape), np.zeros(shape)
    for i in sorted(set(np.linspace(0, len(caps) - 1, min(frames, len(caps))).round().astype(int).tolist())):
        try:
            u, depth, geo = tread_profile_points(points_mm(caps[i]), geometry=True)
        except (ValueError, np.linalg.LinAlgError):
            continue
        iu = np.round((u + half_u) / TWI_CELL_MM).astype(int)
        iv = np.round((geo["along"] + half_v) / TWI_CELL_MM).astype(int)
        ok = (iu >= 0) & (iu < shape[0]) & (iv >= 0) & (iv < shape[1])
        np.add.at(acc, (iu[ok], iv[ok]), depth[ok])
        np.add.at(cnt, (iu[ok], iv[ok]), 1)
    # 3 x 3 box: fills the single empty cells that the pixel grid leaves at 0.5 mm
    pad_a, pad_c = np.pad(acc, 1), np.pad(cnt, 1)
    acc = sum(pad_a[i:i + shape[0], j:j + shape[1]] for i in range(3) for j in range(3))
    cnt = sum(pad_c[i:i + shape[0], j:j + shape[1]] for i in range(3) for j in range(3))
    return np.where(cnt >= 2, acc / np.maximum(cnt, 1), np.nan)


def _box(x: np.ndarray, n: int) -> np.ndarray:
    """Running mean of n samples that ignores NaN."""
    k = np.ones(n)
    return np.convolve(np.nan_to_num(x), k, "same") / np.maximum(np.convolve(np.isfinite(x).astype(float), k, "same"), 1e-6)


def truedepth_twi(path, window_mm: float = 30.0, frames: int = 6) -> dict:
    """EXPERIMENTAL (T-182): the wear-indicator row as a built-in 1.6 mm reference. Every main groove has a bar
    1.6 mm high at the same place along the tread; if the scan sees the floor rise by `step` there, the sensor gain
    on this tyre is 1.6 / step and the depth is 1.6 · floor / step, with no caliper. The row must be in the centre
    of the picture (± `window_mm` along the grooves): the floor of a groove wanders by sd 0.4-0.5 mm at the scale
    of a bar, so a blind search over the whole groove picks noise as often as a bar (IDEAS, 2026-11-29).
    → {"grooves": [{u_mm, floor_mm, twi_mm, step_mm}], "step_mm", "gain", "depth_mm", "z"}; `z` = how many robust
    sigmas the joint rise stands out from the rest of the floor (below 3: do not trust it)."""
    with np.errstate(all="ignore"):
        return _truedepth_twi(tread_map(load_captures(read_doc(path)), frames), window_mm)


def _truedepth_twi(m: np.ndarray, window_mm: float) -> dict:
    import warnings as _w
    with _w.catch_warnings(), np.errstate(all="ignore"):
        _w.simplefilter("ignore", RuntimeWarning)  # all-NaN slices of the map are expected
        return _twi_from_map(m, window_mm)


def _twi_from_map(m: np.ndarray, window_mm: float) -> dict:
    none ={"grooves": [], "step_mm": None, "gain": None, "depth_mm": None, "z": None}
    prof = np.nanmedian(m, axis=1)
    prof[np.isfinite(m).sum(axis=1) < 60] = np.nan
    rows = [i for i in range(24, len(prof) - 24) if np.isfinite(prof[i]) and prof[i] > 1.2
            and prof[i] == np.nanmax(prof[i - 10:i + 11])]
    floors = []
    for i in rows:  # floor of each groove along it, following the groove in 10 mm steps (it may wander ±3 mm)
        fl = np.full(m.shape[1], np.nan)
        for c in range(0, m.shape[1], 20):
            blk = m[i - 6:i + 7, c:c + 20]
            if np.isfinite(blk).sum() < 100:
                continue
            j = int(np.nanargmax(np.nanmedian(blk, axis=1))) + i - 6
            fl[c:c + 20] = np.nanmedian(m[j - 2:j + 3, c:c + 20], axis=0)
        if np.isfinite(fl).sum() >= 120:
            floors.append((i, fl))
    if len(floors) < 2:
        return none
    bar = int(round(6.0 / TWI_CELL_MM))  # a bar is 5-10 mm long
    smooth = np.array([_box(fl - np.nanmedian(fl), bar) for _, fl in floors])
    seen = np.all([np.isfinite(fl) for _, fl in floors], axis=0)
    joint = np.where(seen, smooth.mean(axis=0), np.nan)
    cols = np.where(seen)[0]
    if len(cols) < 80:
        return none
    centre = int(np.median(cols))
    w = int(window_mm / TWI_CELL_MM)
    lo, hi = max(cols[0] + bar, centre - w), min(cols[-1] - bar, centre + w)
    if hi - lo < bar:
        return none
    k = lo + int(np.nanargmin(joint[lo:hi + 1]))
    rest = np.r_[joint[cols[0] + bar:max(cols[0] + bar, k - 2 * bar)], joint[k + 2 * bar:cols[-1] - bar]]
    rest = rest[np.isfinite(rest)]
    sigma = 1.4826 * float(np.median(np.abs(rest - np.median(rest)))) + 1e-6 if len(rest) > 20 else float("nan")
    grooves = []
    for (i, fl), sm in zip(floors, smooth):
        side = np.r_[fl[max(0, k - 70):max(0, k - 16)], fl[k + 16:k + 70]]  # the floor 8-35 mm either side
        kk = max(4, k - 8 + int(np.nanargmin(sm[max(0, k - 8):k + 9])))    # its own top within ±4 mm
        floor, top = float(np.nanmedian(side)), float(np.nanmean(fl[kk - 3:kk + 4]))
        grooves.append({"u_mm": round(i * TWI_CELL_MM - 90.0, 1), "floor_mm": round(floor, 2),
                        "twi_mm": round(top, 2), "step_mm": round(floor - top, 2)})
    step = float(np.median([g["step_mm"] for g in grooves]))
    floor = float(np.median([g["floor_mm"] for g in grooves]))
    out = {"grooves": grooves, "step_mm": round(step, 2), "gain": None, "depth_mm": None,
           "z": round(float((np.median(rest) - joint[k]) / sigma), 1) if np.isfinite(sigma) else None,
           "along_mm": round((k - centre) * TWI_CELL_MM, 1)}
    if step > 0.4:  # below that the "bar" is noise and 1.6 / step explodes
        out["gain"] = round(TWI_MM / step, 2)
        out["depth_mm"] = round(TWI_MM * floor / step, 1)
    return out


def truedepth_twi_folder(folder, pattern: str = "*_twi*") -> dict:
    """`truedepth_twi` on every capture of `folder` named `<tyre>_td_twi<N>` (HUMANOS T31d) and the pooled step
    and gain per tyre (median of the grooves of all its captures)."""
    out: dict = {}
    for f in sorted(Path(folder).glob(pattern)):
        if not f.name.endswith(CAPTURE_EXT):
            continue
        r = truedepth_twi(f)
        tyre = _stem(f.name).split("_td_")[0]
        out.setdefault(tyre, []).append(r)
        print(f"{f.name:<28} step {r['step_mm']} mm  gain {r['gain']}  depth {r['depth_mm']}  z {r['z']}  "
              f"grooves {[(g['floor_mm'], g['twi_mm']) for g in r['grooves']]}")
    pooled = {}
    for tyre, rs in out.items():
        steps = [g["step_mm"] for r in rs if (r["z"] or 0.0) >= 3.0 for g in r["grooves"]]
        if not steps:
            pooled[tyre] = {"captures": len(rs), "grooves": 0, "step_mm": None, "gain": None}
            print(tyre, "no capture shows the wear-indicator row clearly (z < 3): no gain")
        else:
            s = float(np.median(steps))
            pooled[tyre] = {"captures": len(rs), "grooves": len(steps), "step_mm": round(s, 2),
                            "step_sem_mm": round(float(1.25 * np.std(steps) / np.sqrt(len(steps))), 2),
                            "gain": round(TWI_MM / s, 2) if s > 0.4 else None}
            print(tyre, pooled[tyre])
    return pooled


def _stem(name: str) -> str:
    """File name without .json / .json.gz / cloud extension."""
    name = Path(name).name
    for ext in (".json.gz", ".json.zz", ".json", *CLOUD_EXT):
        if name.endswith(ext):
            return name[: -len(ext)]
    return Path(name).stem


def evaluate_folder(folder, exterior_right: bool = True) -> list[dict]:
    """Run medir_xr on every escaneo JSON in `folder`; compare with `medidas.csv` if present
    (columns: archivo,interior,centro,exterior,notas — mm, empty if unknown)."""
    import csv
    folder = Path(folder)
    truth = {}
    if (folder / "medidas.csv").is_file():
        with open(folder / "medidas.csv", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                name = (row.get("archivo") or "").strip()
                if "zona" in row:  # long format (T-081): archivo,zona,mm_real,metodo,notas — one row per groove
                    zone = (row.get("zona") or "").strip().lower()
                    if zone in ZONES:
                        try:
                            mm = float(str(row.get("mm_real", "")).replace(",", "."))
                        except ValueError:
                            continue
                        for key in (name, _stem(name)):
                            truth.setdefault(key, {z: None for z in ZONES})[zone] = mm
                    continue
                vals = {}
                for z in ZONES:
                    try:
                        vals[z] = float(str(row.get(z, "")).replace(",", "."))
                    except ValueError:
                        vals[z] = None
                truth[name] = vals
                truth[_stem(name)] = vals
    rows, errs = [], []
    files = [f for f in folder.iterdir() if f.name.endswith(CAPTURE_EXT) or f.suffix.lower() in CLOUD_EXT]
    for f in sorted(files):
        r = medir_archivo(f, exterior_right=exterior_right)
        t = truth.get(f.name) or truth.get(_stem(f.name)) or {}
        line = {"file": f.name, **r["profundidad_mm"], "captures": r.get("capturas_validas", r.get("puntos", 0)),
                "warnings": r["avisos"]}
        for z in ZONES:
            if t.get(z) is not None and r["profundidad_mm"][z] is not None:
                e = r["profundidad_mm"][z] - t[z]
                errs.append(e)
                line[f"err_{z}"] = round(e, 2)
        rows.append(line)
        fmt = lambda v: "—" if v is None else f"{v:.1f}"  # noqa: E731
        print(f"{f.name:<28} int {fmt(r['profundidad_mm']['interior']):>5} cen {fmt(r['profundidad_mm']['centro']):>5} "
              f"ext {fmt(r['profundidad_mm']['exterior']):>5}  ({line['captures']} caps)  "
              + " ".join(f"{z[:3]} err {line[f'err_{z}']:+.2f}" for z in ZONES if f"err_{z}" in line))
    if errs:
        e = np.array(errs)
        print()
        print(f"MAE {np.abs(e).mean():.2f} mm · bias {e.mean():+.2f} · n={len(e)}")
    elif not rows:
        print(f"No escaneo JSON files in {folder}")
    return rows


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "--gain":
        truedepth_gain(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == "--scans":
        truedepth_scans(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == "--twi":  # [--twi folder pattern], default pattern *_twi*
        truedepth_twi_folder(sys.argv[2], *sys.argv[3:4])
    elif len(sys.argv) > 1:
        evaluate_folder(sys.argv[1], exterior_right="--exterior-left" not in sys.argv)
    else:
        bench()
