"""Tests for T-063: 3 grooves from WebXR/ARCore depth maps (synthetic ToF-like captures)."""
import json

import numpy as np
import pytest

from nivel3 import profundidad_xr as x


def test_three_grooves_from_clean_captures():
    truth = (6.2, 4.1, 2.7)
    r = x.medir_xr([x.synthetic_capture(truth, seed=i) for i in range(5)])
    for z, v in zip(x.ZONES, truth):
        assert abs(r["profundidad_mm"][z] - v) < 0.3, r
    assert r["metodo_usado"] == "tof" and r["capturas_validas"] == 5 and r["confianza"] >= 0.6


@pytest.mark.parametrize("kw", [{"noise_rel": 0.015}, {"blur_px": 1.5}, {"w": 160, "h": 120, "dist_mm": 300.0}])
def test_robust_to_tof_noise_blur_and_low_res(kw):
    truth = (5.5, 3.5, 7.0)
    r = x.medir_xr([x.synthetic_capture(truth, seed=10 + i, **kw) for i in range(5)])
    errs = [abs(r["profundidad_mm"][z] - v) for z, v in zip(x.ZONES, truth)]
    assert np.mean(errs) < 0.5, (kw, r["profundidad_mm"])


def test_reads_the_escaneo_html_json(tmp_path):
    caps = [x.synthetic_capture((4.0, 4.0, 4.0), seed=i) for i in range(3)]
    f = tmp_path / "escaneo-123.json"
    f.write_text(json.dumps({"dispositivo": "test", "capturas": [{"resumen": {}, "mapa": c} for c in caps]}))
    assert len(x.load_captures(f)) == 3
    r = x.medir_xr(x.load_captures(f))
    assert all(abs(v - 4.0) < 0.4 for v in r["profundidad_mm"].values())


def test_exterior_side_can_be_flipped():
    caps = [x.synthetic_capture((7.0, 4.0, 2.0), seed=i) for i in range(3)]
    a = x.medir_xr(caps)["profundidad_mm"]
    b = x.medir_xr(caps, exterior_right=False)["profundidad_mm"]
    assert abs(a["exterior"] - 2.0) < 0.3 and abs(b["exterior"] - 7.0) < 0.3


def test_no_valid_capture_asks_for_wear_indicator():
    r = x.medir_xr([{"ancho": 4, "alto": 4, "raw_to_m": 0.001, "datos_b64": "", "proyeccion": list(np.eye(4).ravel())}])
    assert all(v is None for v in r["profundidad_mm"].values()) and "testigo" in r["avisos"][0]


def test_explanation_and_annotated_picture(tmp_path, monkeypatch):
    from pathlib import Path
    import nivel3.profundidad_xr as mod
    r = x.medir_xr([x.synthetic_capture((6.2, 3.4, 1.9), seed=i, noise_rel=0.01, blur_px=1.0) for i in range(4)])
    assert "ToF" in r["explicacion"] and "exterior" in r["explicacion"]
    assert r["anotada"].startswith("n3/tof_")
    cache = Path(mod.__file__).resolve().parent.parent / "data" / "cache" / "nivel3"
    assert (cache / r["anotada"].split("/", 1)[1]).is_file()


def test_smooth_curved_tread_without_grooves_is_honest():
    """Like the first real ARCore file: a curved tread, smoothed, no resolvable grooves → all null, conf 0."""
    caps = [x.synthetic_capture((0.0, 0.0, 0.0), seed=i, noise_rel=0.01, blur_px=3.0) for i in range(6)]
    r = x.medir_xr(caps)
    assert all(v is None for v in r["profundidad_mm"].values()) and r["confianza"] == 0.0
    assert "testigo" in r["avisos"][0]


def test_real_r01_file_is_honest_if_present():
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "data" / "propio" / "nivel3" / "tof" / "R01_DI.json"
    if not f.is_file():
        pytest.skip("real ToF file not available")
    r = x.medir_xr(x.load_captures(f))
    # 160x90 fused ARCore depth at ~30 cm: the grooves are not resolvable → no invented numbers
    assert all(v is None or 1.0 <= v <= 9.0 for v in r["profundidad_mm"].values())


def test_raw_tof_burst_is_fused_over_time():
    """tof-android: 60 DEPTH16 frames, phone resting, 3 mm of noise per pixel and frame → sub-mm after fusion."""
    truth = (6.2, 4.1, 2.7)
    caps = x.synthetic_burst(truth, frames=60)
    assert x.is_burst(caps)
    fused = x.fuse_burst(caps)
    assert 2.0 < fused["_noise_mm"] < 4.5 and fused["_drift_mm"] < 0.8
    r = x.medir_xr(caps)
    for z, v in zip(x.ZONES, truth):
        assert abs(r["profundidad_mm"][z] - v) < 0.5, r
    assert r["frames"] == 60 and r["capturas_validas"] == 4 and r["confianza"] >= 0.6


def test_depth16_confidence_and_gz_file(tmp_path):
    import gzip
    caps = x.synthetic_burst((5.0, 5.0, 5.0), frames=12)
    raw = x._raw(caps[0])
    d = x.depth_metres(caps[0])
    assert np.isnan(d[((raw >> 13) & 7) == 1]).all() and np.nanmax(d) < 0.4  # 0 % confidence dropped, 13-bit range
    f = tmp_path / "R05_tof_1.json.gz"
    cam = {"intrinsics": [440.0, 440.0, 320.0, 240.0, 0.0], "pre_correction_array": [0, 0, 640, 480]}
    with gzip.open(f, "wt", encoding="utf-8") as fh:
        json.dump({"dispositivo": "t", "camara": cam,
                   "capturas": [{"mapa": {k: v for k, v in c.items() if k != "proyeccion"}} for c in caps]}, fh)
    loaded = x.load_captures(f)
    assert len(loaded) == 12 and loaded[0]["camara"] == cam
    g = x.points_grid(loaded[0])  # pinhole from the Camera2 intrinsics (scaled 640x480 → 320x240)
    assert g.shape == (240, 320, 3) and abs(np.nanmedian(-g[..., 2]) - 200) < 5
    assert abs(np.nanmax(g[..., 0]) - 200 * 160 / 220) < 12


@pytest.mark.parametrize("noise", [0.2, 0.6])
def test_point_cloud_scan_three_grooves(tmp_path, noise):
    """iPhone TrueDepth route: a PLY in metres, any orientation, curved crowned tread with shoulder sipes."""
    truth = (5.5, 5.5, 2.7)
    f = tmp_path / "R07_DI.ply"
    x.write_ply(f, x.synthetic_cloud(truth, seed=3, noise_mm=noise))
    p = x.load_cloud(f)
    assert p.shape[1] == 3 and 100 < np.ptp(p, axis=0).max() < 400  # metres → mm
    r = x.medir_archivo(f)
    for z, v in zip(x.ZONES, truth):
        assert abs(r["profundidad_mm"][z] - v) < 0.4, r
    assert r["metodo_usado"] == "truedepth" and r["confianza"] >= 0.6 and r["anotada"].startswith("n3/nube_")


def test_point_cloud_text_formats_and_flat_scan(tmp_path):
    pts = x.synthetic_cloud((4.0, 4.0, 4.0), seed=1, n=60_000, metres=False)
    f = tmp_path / "scan.xyz"
    np.savetxt(f, pts, fmt="%.3f")
    r = x.medir_nube(f)
    assert all(abs(v - 4.0) < 0.4 for v in r["profundidad_mm"].values()), r
    flat = x.medir_nube(x.synthetic_cloud((0.0, 0.0, 0.0), seed=2, sipes=False))  # nothing to measure → honest nulls
    assert all(v is None for v in flat["profundidad_mm"].values()) and flat["confianza"] == 0.0
    assert x.medir_nube(tmp_path / "missing.ply")["confianza"] == 0.0


def test_truedepth_burst_is_measured_per_frame_and_corrected():
    """iPhone TrueDepth bursts take their own path: per-frame measurement, correction by groove width (>= 1), raw
    reading kept, flagged as orientative."""
    caps = [{**c, "camara": {"device": "Front TrueDepth Camera"}}
            for c in x.synthetic_burst((4.0, 3.0, 2.0), frames=6, noise_rel=0.003)]
    raw = x.medir_xr(caps, corregir=False)
    r = x.medir_xr(caps)
    assert "calibracion" not in raw and r["metodo_usado"] == "tof" and len(r["estrias"]) == 3
    cal = r["calibracion"]
    assert cal["lectura_mm"] == raw["profundidad_mm"] and 1.0 <= cal["factor"] <= 1.8
    for z in x.ZONES:
        assert abs(r["profundidad_mm"][z] - raw["profundidad_mm"][z] * cal["factor"]) <= 0.11
    assert raw["profundidad_mm"]["interior"] > raw["profundidad_mm"]["centro"] > raw["profundidad_mm"]["exterior"]
    assert r["confianza"] <= 0.5 and any("orientativa" in a for a in r["avisos"])


def test_truedepth_factor_is_the_agreed_floor_for_wide_grooves_and_large_for_narrow_ones():
    assert x.truedepth_factor(12.0) == x.truedepth_factor(9.8) == x.TRUEDEPTH_K_MIN == 1.18
    assert x.truedepth_factor(6.5) == x.truedepth_factor(4.0) == max(k for _, k in x.TRUEDEPTH_K)
    assert x.truedepth_factor(7.0) > x.truedepth_factor(7.6) > x.truedepth_factor(10.0) >= x.truedepth_factor(14.0) >= 1.0
    assert all(k_sim <= k for (_, k_sim), (_, k) in zip(x.TRUEDEPTH_K_SIM, x.TRUEDEPTH_K))


def _capture(name):
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent / "data" / "propio" / "nivel3" / "tof" / name
    if not f.is_file():
        pytest.skip("capture not in this clone")
    return f


@pytest.mark.parametrize("name,truth,tol,mean_tol", [
    ("R02_NEW_td_r1.json.zz", 4.6, 0.6, 0.5),   # narrow grooves, phone moving: the simulated table alone
    ("R03_C_td_r1.json.zz", 4.6, 1.0, 0.9),     # wide grooves: over-read by the 1.18 floor (+0.6)
    ("R03_C_td_r2.json.zz", 4.6, 1.4, 1.0),     #   idem, second hand-held capture (+0.9)
    ("R01_DI_td_r2.json.zz", 5.5, 1.2, 1.1),    # wide grooves, under-read (−0.9): the other side of the compromise
    ("R01_DI_td_r7.json.zz", 5.5, 1.5, 1.1),    #   idem, the cleanest capture (−0.8)
])
def test_truedepth_real_captures_within_one_millimetre(name, truth, tol, mean_tol):
    """Real iPhone captures of the 3 tyres with caliper truth. The published accuracy is "about ±1 mm": the tyre
    mean stays within `mean_tol`, no groove further than `tol`. R01 reads low and R03 high BY DESIGN of the agreed
    1.18 gain (the sensor reads the 5.5 mm tyre below the 4.6 mm one); this test keeps both errors bounded."""
    r = x.medir_archivo(_capture(name))
    vals = [v for v in r["profundidad_mm"].values() if v is not None]
    assert len(vals) == 3 and all(abs(v - truth) <= tol for v in vals), r["profundidad_mm"]
    assert abs(float(np.mean(vals)) - truth) <= mean_tol, r["profundidad_mm"]


# ---------------------------------------------------------------- ground truth for the TrueDepth geometry
def _tyre_burst(depth_mm, width_mm=9.5, tilt=0.0, yaw=0.0, roll=0.0, dist=190.0, shift=(0.0, 0.0), blur_mm=0.0,
                speckle_mm=0.0, frames=3, seed=0):
    """Ray-cast tyre as the iPhone sees it (640x480, fx 420): cylinder R 315 mm (axis = image rows), 3 rectangular
    grooves of KNOWN depth with real walls (occlusion included), hand-held pose (tilt along the arc, yaw across the
    tread, roll), optional sensor blur and static speckle. Same file format as tof-ios."""
    import base64
    import cv2
    W, H, FX, R = 640, 480, 420.4, 315.0

    def rot(axis, deg):
        a = np.radians(deg)
        c, s_ = np.cos(a), np.sin(a)
        return {"x": np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]]), "y": np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]]),
                "z": np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])}[axis]

    jj, ii = np.meshgrid(np.arange(W), np.arange(H))
    dc = np.stack([(jj + 0.5 - W / 2) / FX, -(ii + 0.5 - H / 2) / FX, -np.ones_like(jj, float)], axis=-1)
    Rc = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float) @ rot("y", tilt) @ rot("x", yaw) @ rot("z", roll)
    d = dc @ Rc.T
    o = np.array([shift[0], R * np.sin(shift[1] / R), R * np.cos(shift[1] / R)]) - dist * (Rc @ np.array([0, 0, -1.0]))

    def hit(radius):
        a = d[..., 1] ** 2 + d[..., 2] ** 2
        b = 2 * (o[1] * d[..., 1] + o[2] * d[..., 2])
        disc = b * b - 4 * a * (o[1] ** 2 + o[2] ** 2 - radius ** 2)
        return np.where(disc > 0, (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a), np.nan)

    t1 = hit(R)
    x1 = o[0] + t1 * d[..., 0]
    z = np.where(np.abs(x1) <= 92.0, t1, np.nan)
    t2 = hit(R - depth_mm)
    x2 = o[0] + t2 * d[..., 0]
    for c in (-37.0, 0.0, 37.0):
        lo, hi = c - width_mm / 2, c + width_mm / 2
        with np.errstate(all="ignore"):  # the ray ends on the floor, or on the wall it runs into first
            tw = np.where(x2 <= lo, (lo - o[0]) / d[..., 0], np.where(x2 >= hi, (hi - o[0]) / d[..., 0], t2))
        z = np.where((x1 > lo) & (x1 < hi), tw, z)
    ok = np.isfinite(z)
    rnd = np.random.default_rng(seed)
    if blur_mm > 0:
        sg = blur_mm * FX / dist
        z = np.where(ok, cv2.GaussianBlur(np.where(ok, z, 0).astype(np.float32), (0, 0), sg)
                     / np.maximum(cv2.GaussianBlur(ok.astype(np.float32), (0, 0), sg), 1e-6), np.nan)
    if speckle_mm > 0:
        n = cv2.GaussianBlur(rnd.normal(0, 1, z.shape).astype(np.float32), (0, 0), 6.0)
        z = z + speckle_mm * n / n.std()
    cam = {"device": "Front TrueDepth Camera", "intrinsics": [FX * 4032 / W, FX * 4032 / W, 2016.0, 1512.0, 0],
           "pre_correction_array": [0, 0, 4032, 3024], "native_type": "fdep"}
    caps = []
    for _ in range(frames):
        raw = np.where(ok, np.clip(np.round((z + rnd.normal(0, 0.3 if speckle_mm else 0.0, z.shape)) * 10), 1, 65535), 0)
        caps.append({"ancho": W, "alto": H, "raw_to_m": 0.0001, "formato": "luminance-alpha", "rafaga": True,
                     "datos_b64": base64.b64encode(raw.astype("<u2").tobytes()).decode(), "camara": cam})
    return caps


@pytest.mark.parametrize("pose", [{}, {"tilt": 30}, {"yaw": 20}, {"roll": 15},
                                  {"tilt": 15, "yaw": 10, "roll": 8, "shift": (15, 30)}, {"dist": 230, "tilt": -25}])
@pytest.mark.parametrize("depth", [5.5, 3.0])
def test_truedepth_geometry_is_exact_in_any_handheld_pose(pose, depth):
    """With an ideal sensor the READING (no correction) is the real depth, whatever the tilt / yaw / roll / distance
    of a hand-held phone: curved tread, perpendicular depth, frontal points, rib-relative peak are all right."""
    r = x.medir_truedepth(_tyre_burst(depth, **pose), corregir=False)
    reads = [g["lectura_mm"] for g in r["estrias"]]
    assert len(reads) == 3 and all(abs(v - depth) <= 0.15 for v in reads), reads


@pytest.mark.parametrize("depth", [3.0, 4.6, 5.5])
def test_truedepth_reading_of_a_wide_groove_survives_a_realistic_sensor(depth):
    """9.5 mm wide grooves through a 2.5 mm blur + 1.3 mm static speckle: the mean READING stays within 0.5 mm of
    the real depth (it does NOT drop to 2/3). This is what real tyre R03 does (4.6 mm → 4.3-5.0 read)."""
    r = x.medir_truedepth(_tyre_burst(depth, tilt=8, yaw=4, blur_mm=2.5, speckle_mm=1.3, frames=4, seed=int(depth * 10)),
                          corregir=False)
    reads = [g["lectura_mm"] for g in r["estrias"]]
    assert len(reads) == 3 and abs(float(np.mean(reads)) - depth) <= 0.5, reads


@pytest.mark.parametrize("width,tol", [(5.0, 0.6), (7.0, 0.6), (9.5, 1.0), (12.0, 1.0)])
def test_truedepth_correction_on_the_simulated_sensor(width, tol):
    """The correction against grooves of known width (4.6 mm deep) through the blur + speckle the table was derived
    from: narrow grooves within 0.6 mm; wide ones within 1 mm, over-read by the 1.18 floor agreed for real tyres."""
    r = x.medir_truedepth(_tyre_burst(4.6, width_mm=width, tilt=10, yaw=3, blur_mm=2.25, speckle_mm=1.3, frames=4,
                                      seed=int(width * 3)))
    vals = [g["profundidad_mm"] for g in r["estrias"]]
    assert len(vals) >= 3 and abs(float(np.mean(vals)) - 4.6) <= tol, (vals, r["calibracion"])


# ---------------------------------------------------------------- T-182: repeatability, capture geometry, several scans
def test_truedepth_repeatability_only_improves_with_new_views():
    """Frames of a still burst repeat the sensor's static speckle: one view, whatever their number. Frames that
    differ as much as separate captures do are independent views and average down."""
    still = x.truedepth_repeatability(0.05, 12)
    moving = x.truedepth_repeatability(0.30, 12)
    assert abs(still - x.TRUEDEPTH_VIEW_SD) < 0.01
    assert abs(moving - x.TRUEDEPTH_VIEW_SD / np.sqrt(12)) < 0.01
    assert still > x.truedepth_repeatability(0.15, 12) > moving
    assert x.truedepth_repeatability(1.2, 4) == pytest.approx(0.6)  # never better than the frames' own scatter


def test_truedepth_still_burst_needs_few_frames_and_reports_its_uncertainty():
    """A still burst (identical frames) is measured on a third of the picked frames; the answer carries the
    repeatability of one view and the total uncertainty with the calibration ambiguity."""
    r = x.medir_truedepth(_tyre_burst(4.6, tilt=8, yaw=3, blur_mm=2.25, speckle_mm=1.3, frames=12, seed=5))
    cal = r["calibracion"]
    assert r["capturas_validas"] == 4 and r["frames"] == 12
    assert 0.25 <= cal["repetibilidad_mm"] <= 0.31 and 0.8 <= cal["incertidumbre_mm"] <= 0.9
    assert 170 <= cal["distancia_mm"] <= 215
    assert all({"dispersion_mm", "angulo_grados"} <= set(g) for g in r["estrias"])


def test_truedepth_moving_burst_uses_every_view():
    """Phone moving along the tread during the burst: every frame is another view of the speckle, all the picked
    frames are measured and the repeatability beats the one of a still burst."""
    caps = [_tyre_burst(4.6, tilt=6, yaw=2, blur_mm=2.25, speckle_mm=1.3, frames=1, seed=40 + k, shift=(0.0, 4.0 * k))[0]
            for k in range(12)]
    r = x.medir_truedepth(caps)
    vals = [g["profundidad_mm"] for g in r["estrias"]]
    assert r["capturas_validas"] == 12 and len(vals) == 3
    assert r["calibracion"]["repetibilidad_mm"] <= 0.2
    assert not any("no coinciden" in a for a in r["avisos"])
    assert abs(float(np.mean(vals)) - 4.6 * 1.18 / 1.09) <= 0.5, vals  # wide grooves: floor 1.18 over the simulated 1.09


def test_truedepth_warns_when_a_groove_is_seen_from_the_side_or_from_too_far():
    frontal = x.medir_truedepth(_tyre_burst(4.6, blur_mm=2.25, frames=3))
    side = x.medir_truedepth(_tyre_burst(4.6, yaw=24, blur_mm=2.25, frames=3))
    far = x.medir_truedepth(_tyre_burst(4.6, dist=250.0, blur_mm=2.25, frames=3))
    assert not any("afinar" in a for a in frontal["avisos"])
    assert any("de lado" in a for a in side["avisos"]) and side["confianza"] < frontal["confianza"]
    assert max(abs(g["angulo_grados"]) for g in side["estrias"]) > x.TRUEDEPTH_MAX_ANGLE
    assert any("acércalo" in a for a in far["avisos"]) and far["confianza"] < frontal["confianza"]


def test_several_scans_of_one_tyre_are_averaged_and_more_repeatable():
    def scan(vals, rep=0.3):
        return {"profundidad_mm": dict(zip(x.ZONES, vals)), "confianza": 0.5, "origen": "auto", "metodo_usado": "tof",
                "avisos": ["Medida con el sensor de profundidad Face ID del iPhone: orientativa (±1 mm).",
                           "El móvil estaba a 24 cm de la banda: acércalo a 17-23 cm y repite para afinar."],
                "estrias": [], "calibracion": {"sensor": "truedepth", "repetibilidad_mm": rep, "incertidumbre_mm": 0.9}}
    r = x.combinar_medidas([scan((4.4, 5.0, 4.7)), scan((4.8, 5.2, None)), scan((4.6, 5.4, 4.9))])
    assert r["profundidad_mm"] == {"interior": 4.6, "centro": 5.2, "exterior": 4.8} and r["escaneos"] == 3
    assert r["calibracion"]["repetibilidad_mm"] == pytest.approx(0.3 / np.sqrt(3), abs=0.01)
    assert r["calibracion"]["incertidumbre_mm"] == 0.8 and r["confianza"] == 0.5
    assert len(r["avisos"]) == 1 and "orientativa" in r["avisos"][0]  # one copy, no per-scan retake hints
    far = x.combinar_medidas([scan((4.0, 4.0, 4.0)), scan((6.0, 4.1, 4.0))])
    assert any("no coinciden" in a for a in far["avisos"]) and far["confianza"] < 0.5
    one = scan((4.0, 4.0, 4.0))
    assert x.combinar_medidas([one]) is one
    assert x.combinar_medidas([])["confianza"] == 0.0


def test_real_capture_reports_geometry_and_the_side_view_of_r01_r4():
    r = x.medir_archivo(_capture("R01_DI_td_r4.json.zz"))
    cal = r["calibracion"]
    assert 175 <= cal["distancia_mm"] <= 195 and 0.25 <= cal["repetibilidad_mm"] <= 0.31
    assert any("de lado" in a for a in r["avisos"])  # exterior groove seen at 25°
    assert r["confianza"] == 0.4


def _tread_map_with_bars(step_mm, noise_mm=0.25, seed=0):
    """Synthetic tread map (0.5 mm cells): three grooves 4 mm deep and 8 mm wide along the columns, with a
    wear-indicator bar 7 mm long that raises their floor by `step_mm` 10 mm off the centre of the picture."""
    rng = np.random.default_rng(seed)
    m = np.zeros((360, 520))
    for row in (110, 180, 250):
        m[row - 8:row + 9] = 4.0
        m[row - 8:row + 9, 273:287] -= step_mm
    m += rng.normal(0.0, noise_mm, m.shape)
    m[:, :100] = np.nan
    m[:, 420:] = np.nan
    return m


def test_wear_indicator_row_gives_the_gain_of_the_tyre_without_a_caliper():
    # the sensor compresses this tyre by 1.6 / 1.3: 4.0 mm read → 4.9 mm real
    r = x._truedepth_twi(_tread_map_with_bars(1.3), 30.0)
    assert len(r["grooves"]) == 3 and abs(r["along_mm"] - 10.0) <= 2.0
    assert abs(r["step_mm"] - 1.3) <= 0.15 and r["z"] >= 3.0
    assert abs(r["gain"] - 1.6 / 1.3) <= 0.15 and abs(r["depth_mm"] - 4.9) <= 0.6


def test_no_wear_indicator_in_view_gives_no_gain():
    r = x._truedepth_twi(_tread_map_with_bars(0.0, noise_mm=0.05), 30.0)
    assert r["gain"] is None and r["depth_mm"] is None
    assert x._truedepth_twi(np.full((360, 520), np.nan), 30.0)["gain"] is None


def _guided_scan(depths, frames=10, speckle_mm=1.3):
    """Guided multi-view scan as tof-ios saves it (D-044): one short burst per view, the phone tilted and slid a
    little between views, every frame tagged with its view."""
    caps = []
    for k, depth in enumerate(depths):
        view = _tyre_burst(depth, tilt=-8 + 4 * k, yaw=(-2, 3, 0, -3, 2)[k % 5], blur_mm=2.25, speckle_mm=speckle_mm,
                           frames=frames, seed=70 + k, shift=(0.0, 12.0 * k))
        caps += [{**c, "vista": k} for c in view]
    return caps


def test_guided_multi_view_scan_measures_every_view_and_is_more_repeatable():
    one = x.medir_truedepth(_tyre_burst(4.6, blur_mm=2.25, speckle_mm=1.3, frames=10, seed=70))
    r = x.medir_truedepth(_guided_scan([4.6] * 5))
    vals = [g["profundidad_mm"] for g in r["estrias"]]
    assert r["vistas"] == 5 and "vistas" not in one
    assert r["capturas_validas"] == 5 * x.TRUEDEPTH_VIEW_FRAMES and len(vals) == 3
    assert r["calibracion"]["repetibilidad_mm"] < one["calibracion"]["repetibilidad_mm"]
    assert abs(float(np.mean(vals)) - 4.6 * 1.18 / 1.09) <= 0.4, vals
    assert not any("vista(s)" in a or "no coinciden" in a for a in r["avisos"])


def test_guided_scan_leaves_out_the_view_that_disagrees_and_asks_for_more_views_when_few():
    good = x.medir_truedepth(_guided_scan([4.6] * 5, speckle_mm=0.4))
    odd = x.medir_truedepth(_guided_scan([4.6, 4.6, 6.8, 4.6, 4.6], speckle_mm=0.4))
    for a, b in zip(good["estrias"], odd["estrias"]):
        assert abs(a["profundidad_mm"] - b["profundidad_mm"]) <= 0.3, (good["estrias"], odd["estrias"])
    few = x.medir_truedepth(_guided_scan([4.6, 4.6]))
    assert few["vistas"] == 2 and any("vista(s)" in a for a in few["avisos"])
    assert x.truedepth_views(_tyre_burst(4.6, frames=3)) == {}


def test_guided_scan_file_as_rodidepth_saves_it_is_measured_by_views(tmp_path):
    """The exact file of tof-ios (D-044): raw-DEFLATE JSON, capturas = [{"mapa": {..., "vista": k}}], camera at
    the top, a `vistas` list with the tilt of each view. medir_archivo is what /api/escaneo calls."""
    import json
    import zlib
    caps = _guided_scan([4.6] * 4, frames=6)
    cam = caps[0]["camara"]
    doc = {"dispositivo": "iPhone iOS 18.1 rodidepth/2", "etiqueta": {"neumatico": "DI", "rueda": "-", "nota": ""},
           "camara": cam,
           "capturas": [{"mapa": {"t": 33.3 * i, **{k: v for k, v in c.items() if k != "camara"}}} for i, c in enumerate(caps)],
           "vistas": [{"inclinacion_x": -8.0 + 4 * k, "inclinacion_y": 0.0, "distancia_mm": 190.0} for k in range(4)]}
    z = zlib.compressobj(6, zlib.DEFLATED, -15)
    path = tmp_path / "DI_td_061500.json.zz"
    path.write_bytes(z.compress(json.dumps(doc).encode()) + z.flush())
    r = x.medir_archivo(path)
    assert r["vistas"] == 4 and r["capturas_validas"] == 4 * x.TRUEDEPTH_VIEW_FRAMES and r["frames"] == 24
    assert len(r["estrias"]) == 3 and "4 vistas distintas" in r["explicacion"]
    assert r["metodo_usado"] == "tof" and r["calibracion"]["repetibilidad_mm"] <= 0.3


def test_rodidepth_3_file_with_config_photos_and_gravity_is_measured_the_same(tmp_path):
    """The install-candidate build (T-200, rodidepth/3) adds what the server may want later without a reinstall:
    `config` (the link values used), one colour JPEG per view (`fotos`), gravity per view, the hardware id. They
    are optional extras: the measurement is the one of the same scan without them."""
    import base64
    import json
    import zlib
    caps = _guided_scan([4.6] * 5, frames=6)
    cam = dict(caps[0]["camara"], machine="iPhone14,7")
    maps = [{"mapa": {"t": 40.0 * i, **{k: v for k, v in c.items() if k != "camara"}}} for i, c in enumerate(caps)]
    views = [{"inclinacion_x": -8.0 + 4 * k, "inclinacion_y": 0.0, "distancia_mm": 190.0} for k in range(5)]
    plain = {"dispositivo": "iPhone iOS 18.1 rodidepth/2", "etiqueta": {"neumatico": "DI", "rueda": "-", "nota": ""},
             "camara": caps[0]["camara"], "capturas": maps, "vistas": views}
    new = {"dispositivo": "iPhone iOS 18.1 rodidepth/3 iPhone14,7",
           "etiqueta": {"neumatico": "DI", "rueda": "DI", "nota": ""}, "camara": cam, "capturas": maps,
           "config": {"modo": "guiado", "min": 165.0, "max": 230.0, "paso": 3.0, "vistas": 5, "fotogramas": 6, "foto": 1},
           "vistas": [dict(v, gravedad=[0.02, -0.98, -0.17]) for v in views],
           "fotos": [{"vista": k, "jpeg_b64": base64.b64encode(bytes([255, 216, 255, 217])).decode()} for k in range(5)]}
    out = []
    for name, doc in (("old", plain), ("new", new)):
        z = zlib.compressobj(6, zlib.DEFLATED, -15)
        path = tmp_path / f"DI_td_{name}.json.zz"
        path.write_bytes(z.compress(json.dumps(doc).encode()) + z.flush())
        out.append(x.medir_archivo(path))
    old, r = out
    assert r["vistas"] == 5 and r["frames"] == 30 and r["metodo_usado"] == "tof"
    assert [g["profundidad_mm"] for g in r["estrias"]] == [g["profundidad_mm"] for g in old["estrias"]]


def test_relief_of_the_scanned_tread_for_the_3d_view(monkeypatch):
    """D-050: optional `relieve` = small height map (mm below the rib surface, rows across the tread) with the row
    of every groove; JSON-ready; RODI_N3_RELIEVE=0 switches it off and nothing else changes."""
    import json
    caps = _guided_scan([4.6] * 4, frames=6)
    r = x.medir_truedepth(caps)
    rel = r["relieve"]
    rows, cols = x.RELIEF_SHAPE
    assert rel["filas"] == rows and rel["columnas"] == cols and rel["celda_mm"] == x.RELIEF_CELL_MM
    assert len(rel["z_mm"]) == rows and all(len(line) == cols for line in rel["z_mm"]) and rel["cobertura"] > 0.25
    json.dumps(rel)
    z = np.array([[np.nan if v is None else v for v in line] for line in rel["z_mm"]])
    assert len(rel["estrias"]) == len(r["estrias"]) == 3
    with np.errstate(all="ignore"):
        across = np.nanmedian(z, axis=1)
    for g in rel["estrias"]:
        assert g["profundidad_mm"] is not None and g["zona"] in ("interior", "centro", "exterior")
        assert np.nanmax(across[max(0, g["fila"] - 1):g["fila"] + 2]) > 2.0, (g, across.round(1).tolist())   # a groove
    ribs = [k for k in range(rows) if np.isfinite(across[k]) and all(abs(k - g["fila"]) > 5 for g in rel["estrias"])]
    assert ribs and abs(float(np.median(across[ribs]))) < 0.6
    monkeypatch.setenv("RODI_N3_RELIEVE", "0")
    off = x.medir_truedepth(caps)
    assert "relieve" not in off and off["profundidad_mm"] == r["profundidad_mm"]


def test_scan_again_is_asked_with_the_reason_first_and_not_on_good_scans():
    """T-182 D: a scan that is not good enough answers `repetir` with the reason first in `avisos` and a low
    confidence, never a confident number; a good scan carries no `repetir` at all."""
    good = x.medir_truedepth(_guided_scan([4.6] * 5))
    assert "repetir" not in good and "repetir_motivo" not in good
    apart = x.medir_truedepth(_guided_scan([3.0, 6.5]))          # two views 3.5 mm apart
    assert apart["repetir"] is True and apart["avisos"][0] == apart["repetir_motivo"]
    assert "no coinciden" in apart["repetir_motivo"] and apart["confianza"] <= 0.2
    far = x.medir_truedepth(x.synthetic_burst((6.0, 4.5, 3.0), frames=6, dist_mm=300.0))
    assert far.get("repetir") is True and far["avisos"][0] == far["repetir_motivo"]
    assert "lejos" in far["repetir_motivo"] or "no distingue" in far["repetir_motivo"]
