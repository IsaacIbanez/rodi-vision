"""Tests for nivel3/experimento_td.py: the report of a folder of RodiDepth 3 scans (T-182, HUMANOS T35)."""
import json
import zlib

from nivel3 import experimento_td as e
from nivel3.test_profundidad_xr import _guided_scan


def _file(path, caps, config, wheel="DI"):
    views = sorted({c["vista"] for c in caps})
    doc = {"dispositivo": "iPhone iOS 18.1 rodidepth/3 iPhone14,7", "etiqueta": {"neumatico": wheel, "rueda": wheel},
           "camara": caps[0]["camara"], "config": config,
           "capturas": [{"mapa": {"t": 40.0 * i, **{k: v for k, v in c.items() if k != "camara"}}} for i, c in enumerate(caps)],
           "vistas": [{"inclinacion_x": -8.0 + 4 * k, "inclinacion_y": 0.0, "distancia_mm": 170.0} for k in views]}
    z = zlib.compressobj(6, zlib.DEFLATED, -15)
    path.write_bytes(z.compress(json.dumps(doc).encode()) + z.flush())


def test_window_names():
    assert e.window({"min": 140.0, "max": 185.0}).startswith("near")
    assert e.window({"min": 195.0, "max": 240.0}).startswith("far")
    assert e.window({"min": 165.0, "max": 230.0}).startswith("default") and e.window({}) == "old app"


def test_report_groups_scans_by_wheel_and_window_and_recomputes_with_fewer_views(tmp_path):
    near = {"modo": "guiado", "min": 140.0, "max": 185.0, "vistas": 6, "fotogramas": 4}
    far = {"modo": "guiado", "min": 195.0, "max": 240.0, "vistas": 6, "fotogramas": 4}
    _file(tmp_path / "demo_0901.json.zz", _guided_scan([4.6] * 6, frames=4), near)
    _file(tmp_path / "demo_0902.json.zz", _guided_scan([4.6] * 6, frames=4, speckle_mm=1.0), near)
    _file(tmp_path / "demo_0903.json.zz", _guided_scan([4.6] * 3, frames=4), far, wheel="DD")
    one = e.read_scan(tmp_path / "demo_0901.json.zz")
    assert one["wheel"] == "DI" and one["window"].startswith("near") and one["taken"] == 6 and one["frames"] == 24
    assert one["full"]["views"] == 6 and not one["full"]["redo"] and len(one["full"]["grooves"]) == 3
    assert one["first5"]["views"] == 5 and one["first3"]["views"] == 3
    assert one["frontal10"]["views"] == 5            # the view tilted 12 degrees is left out
    assert abs(one["first5"]["mean"] - one["full"]["mean"]) < 0.5
    text = e.report(tmp_path, truth=5.0)
    assert "3 scans" in text and "| DI | near 140-185 | 2 |" in text and "| DD | far 195-240 | 1 |" in text
    assert "error vs caliper" in text
