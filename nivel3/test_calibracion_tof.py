"""Tests for the ToF calibration script (synthetic targets of known size)."""
import base64
import json

import numpy as np

from nivel3 import calibracion_tof as cal
from nivel3 import profundidad_xr as x


def _flat(seed=0, **kw):
    return x.synthetic_capture((0.0, 0.0, 0.0), seed=seed, tilt_deg=0.0, **kw)


def _step(h_mm, seed=0, **kw):
    """A table with the right half `h_mm` further away (camera looking straight down: depth = distance)."""
    c = _flat(seed, **kw)
    w, h = c["ancho"], c["alto"]
    raw = np.frombuffer(base64.b64decode(c["datos_b64"]), "<u2").reshape(h, w).copy()
    right = raw[:, w // 2:]
    right[right > 0] += int(h_mm)
    c["datos_b64"] = base64.b64encode(raw.tobytes()).decode()
    return c


def _save(tmp_path, name, caps, note):
    f = tmp_path / name
    f.write_text(json.dumps({"dispositivo": "test", "etiqueta": {"nota": note},
                             "capturas": [{"resumen": {}, "mapa": c} for c in caps]}))
    return f


def test_parse_target():
    assert cal.parse_target("flat table") == {"kind": "flat"}
    assert cal.parse_target("step 12,5 book") == {"kind": "step", "mm": 12.5}
    assert cal.parse_target("slot 8x5") == {"kind": "slot", "width_mm": 8.0, "mm": 5.0}
    assert cal.parse_target("ranura 6") == {"kind": "slot", "width_mm": None, "mm": 6.0}
    assert cal.parse_target("R03 outer side") is None


def test_step_height(tmp_path):
    f = _save(tmp_path, "CAL01.json", [_step(12, seed=i) for i in range(5)], "step 12")
    r = cal.measure_file(f)
    assert abs(r["err_mm"]) < 0.4 and r["valid"] == 5 and r["tilt_deg"] < 3, r


def test_slot_depth(tmp_path):
    caps = [x.synthetic_capture((0.0, 5.0, 0.0), seed=i, tilt_deg=0.0) for i in range(5)]
    r = cal.measure_file(_save(tmp_path, "CAL02.json", caps, "slot 9x5"))
    assert abs(r["err_mm"]) < 0.4 and abs(r["err_width_mm"]) <= 2.0, r


def test_flat_noise_floor(tmp_path):
    r = cal.measure_file(_save(tmp_path, "CAL03.json", [_flat(i) for i in range(5)], "flat"))
    assert 0.5 < r["rms_mm"] < 2.0 and r["temporal_mm"] is not None, r  # synthetic noise: 0.5 % of 200 mm = 1 mm


def test_evaluate_folder_table_and_csv_truth(tmp_path, capsys):
    _save(tmp_path, "CAL01.json", [_step(12, seed=i) for i in range(3)], "")
    _save(tmp_path, "R09_DI.json", [_flat(i) for i in range(2)], "a tyre, not a target")
    (tmp_path / "medidas.csv").write_text("archivo,zona,mm_real,metodo,notas\nCAL01.json,step,12,caliper,book\n")
    rows = cal.evaluate(tmp_path)
    assert [r["file"] for r in rows] == ["CAL01.json"] and abs(rows[0]["err_mm"]) < 0.4
    assert "MAE" in capsys.readouterr().out


def test_ios_burst_file_zz(tmp_path):
    """tof-ios: raw-DEFLATE JSON, uint16 in 0.1 mm units, `rafaga` flag, pinhole intrinsics → fused chunks."""
    import zlib
    caps = []
    for i in range(30):
        c = x.synthetic_capture((0.0, 5.0, 0.0), seed=4, tilt_deg=0.0, w=320, h=240, noise_rel=0.01, noise_seed=i)
        raw = np.frombuffer(base64.b64decode(c["datos_b64"]), "<u2").astype(np.uint32) * 10  # mm → 0.1 mm
        f = 1 / np.tan(np.radians(30.0))  # the synthetic camera: 60° field of view
        caps.append({"mapa": {"ancho": 320, "alto": 240, "raw_to_m": 0.0001, "formato": "luminance-alpha",
                              "rafaga": True, "datos_b64": base64.b64encode(raw.astype("<u2").tobytes()).decode()}})
    cam = {"intrinsics": [f * 160, f * 160, 160.0, 120.0, 0.0], "pre_correction_array": [0, 0, 320, 240]}
    doc = json.dumps({"dispositivo": "iPhone", "etiqueta": {"nota": "slot 9x5"}, "camara": cam, "capturas": caps})
    comp = zlib.compressobj(6, zlib.DEFLATED, -15)
    path = tmp_path / "CAL_slot_td_1.json.zz"
    path.write_bytes(comp.compress(doc.encode()) + comp.flush())
    r = cal.measure_file(path)
    assert r["captures"] == 30 and r["valid"] == 3 and abs(r["err_mm"]) < 0.4, r
    assert 1.0 < r["frame_noise_mm"] < 3.5
    assert [q["file"] for q in cal.evaluate(tmp_path)] == [path.name]
