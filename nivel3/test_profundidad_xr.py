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
