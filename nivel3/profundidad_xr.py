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
from pathlib import Path

import numpy as np

ZONES = ("interior", "centro", "exterior")
MAX_PLAUSIBLE_MM = 9.0


# ---------------------------------------------------------------- input
def read_doc(path):
    """JSON document of a capture file: escaneo.html `.json` or the native app's `.json.gz` (tof-android)."""
    path = Path(path)
    if path.suffix == ".gz":
        import gzip
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f)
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
    """Raw ToF burst from tof-android: many frames of the SAME view, phone resting (not hand-held WebXR captures)."""
    return len(caps) >= 3 and all(c.get("formato") == "depth16" for c in caps) and         len({(c.get("ancho"), c.get("alto")) for c in caps}) == 1


def fuse_burst(caps: list[dict], min_share: float = 0.6) -> dict:
    """One low-noise capture from a still burst: per-pixel TRIMMED MEAN over time (mean of the frames within
    3 robust sigmas of the temporal median). The mean, not the median: the sensor quantises to 1 mm and its own
    noise dithers, so the mean recovers fractions of a mm. Pixels valid in < `min_share` of the frames → NaN.
    Extra keys: `_noise_mm` (median per-pixel temporal sigma), `_drift_mm` (first half vs second half), `_n`."""
    D = np.array([depth_metres(c) for c in caps]) * 1000.0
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
    out.update({"_d": mean / 1000.0, "_noise_mm": noise, "_drift_mm": drift, "_n": len(caps)})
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


def grooves(p_mm: np.ndarray, exterior_right: bool = True, bin_mm: float = 1.0, min_depth: float = 1.0):
    """Depth (mm) of up to 3 grooves in one capture + the profile (for plots/debug)."""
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
    a, b = rel @ e1, rel @ e2
    A = np.c_[np.ones_like(a), a, b, a * a, a * b, b * b]
    sel = np.abs(depth) < 3 * (1.4826 * np.median(np.abs(depth - np.median(depth))) + 1e-6)
    for _ in range(4):
        if sel.sum() < 30:
            break
        coef, *_ = np.linalg.lstsq(A[sel], depth[sel], rcond=None)
        res = depth - A @ coef
        sig = 1.4826 * float(np.median(np.abs(res[sel]))) + 1e-6
        sel = np.abs(res) < 2.0 * sig
    else:
        res = depth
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
    if np.dot(across, [1.0, 0, 0]) < 0:
        across = -across  # +u = right of the depth image
    u = rel @ across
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
def medir_xr(capturas, exterior_right: bool = True) -> dict:
    caps = load_captures(capturas) if not isinstance(capturas, list) else [c.get("mapa", c) for c in capturas]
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


def explain(prof: dict, n_caps: int) -> str:
    """Short user-facing text (Spanish, like the rest of the N3 answers)."""
    vals = {z: v for z, v in prof.items() if v is not None}
    if not vals:
        return "No se han podido medir las estrías con el sensor de profundidad ToF."
    txt = (f"Medido con el sensor de profundidad ToF del móvil ({n_caps} captura(s), mediana): la superficie de la "
           "banda es un plano y cada estría es lo que se hunde por debajo.")
    if len(set(vals.values())) > 1:
        z, v = min(vals.items(), key=lambda kv: kv[1])
        txt += f" Estría más gastada: {z} ({v:.1f} mm).".replace(".", ",", 1)
    return txt + " Diagnóstico rápido en recepción: orientativo, lo confirma el mecánico."


def annotate(cap: dict, prof_info: dict, final: dict) -> str | None:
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
    cv2.putText(plot, "Perfil a lo ancho de la banda (ToF)", (20, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (255, 255, 255), 2, cv2.LINE_AA)
    img = np.hstack([heat, np.full((H, 8, 3), 20, np.uint8), plot])
    cache.mkdir(parents=True, exist_ok=True)
    name = "tof_" + hashlib.sha1(cap["datos_b64"][:4000].encode()).hexdigest()[:12] + ".jpg"
    cv2.imwrite(str(cache / name), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return f"n3/{name}"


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


def _stem(name: str) -> str:
    """File name without .json / .json.gz."""
    name = Path(name).name
    for ext in (".json.gz", ".json"):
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
    for f in sorted([*folder.glob("*.json"), *folder.glob("*.json.gz")]):
        r = medir_xr(load_captures(f), exterior_right=exterior_right)
        t = truth.get(f.name) or truth.get(_stem(f.name)) or {}
        line = {"file": f.name, **r["profundidad_mm"], "captures": r.get("capturas_validas", 0),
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
    if len(sys.argv) > 1:
        evaluate_folder(sys.argv[1], exterior_right="--exterior-left" not in sys.argv)
    else:
        bench()
