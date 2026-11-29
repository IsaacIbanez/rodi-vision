"""Tests for nivel5/modelo3d (T-154): part → anchor mapping, pins and a valid GLB. No network, no LLM."""
import json
import struct

from nivel5 import modelo3d as m
from nivel5.api import PIEZAS


def test_every_canonical_part_has_a_node_or_wheel():
    nodes = set(m.BOXES) | set(m.WHEELS)
    missing = [p for p in PIEZAS if p != "otro" and p not in nodes]
    assert missing == []


def test_anchor_side_and_face():
    (x, y, z), n = m.anchor("puerta_delantera_izquierda")
    assert y > 0.8 and n == (0, 1, 0) and 0 < x < 1          # car's left = +Y
    (x, y, z), n = m.anchor("puerta_trasera_derecha")
    assert y < -0.8 and n == (0, -1, 0) and -1 < x < 0
    (x, _, _), n = m.anchor("parachoques_delantero")
    assert x > 2 and n == (1, 0, 0)                           # front = +X
    (x, _, _), n = m.anchor("maletero")
    assert x < -1.9 and n == (-1, 0, 0)
    (_, _, z), n = m.anchor("techo")
    assert z > 1.4 and n == (0, 0, 1)                         # up = +Z
    (x, y, z), n = m.anchor("llanta_trasera_izquierda")
    assert x < 0 and y > 0.8 and abs(z - m.WHEEL_R) < 1e-6


def test_synonyms_and_unknown_parts():
    assert m.anchor("paragolpes_trasero") == m.anchor("parachoques_trasero")
    (_, y, _), _ = m.anchor("otro", "derecha")
    assert y < 0


def test_pins_spread_on_the_same_part():
    ps = m.pins([{"pieza": "techo", "tipo": "pintura"}, {"pieza": "techo", "tipo": "abolladura"}])
    assert ps[0]["xyz"] != ps[1]["xyz"] and all(p["pieza"] == "techo" for p in ps)


def test_glb_is_valid(tmp_path):
    f = tmp_path / "m.glb"
    n = m.write_glb(f)
    data = f.read_bytes()
    magic, version, total = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67 and version == 2 and total == n == len(data)
    jlen = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20:20 + jlen])
    names = {nd["name"] for nd in gltf["nodes"]}
    assert "coche" in names and "puerta_delantera_izquierda" in names and n < 20 * 1024 * 1024


def test_build_writes_contract(tmp_path):
    det = tmp_path / "d.json"
    det.write_text(json.dumps({"danos": [{"id": 1, "pieza": "aleta_trasera_derecha", "lado": "derecha",
                                          "tipo": "abolladura", "gravedad": "media", "timestamp_s": 3.0}]}))
    doc = m.build("x", str(det), video_path=str(tmp_path / "none.mp4"), out_dir=tmp_path)
    assert doc["origen"] == "generico" and (tmp_path / "x" / "modelo.glb").exists()
    p = doc["pines"][0]
    assert set(p) >= {"id", "pieza", "lado", "tipo", "gravedad", "xyz", "normal", "frame", "descripcion"}
    assert p["xyz"][1] < 0 and p["frame"] is None


# --- T-169: pins on a real reconstruction follow the part, not the camera ---
def _nube():
    import numpy as np
    rng = np.random.default_rng(0)
    pts = rng.uniform([-2.1, -0.85, 0.2], [2.1, 0.85, 1.2], (40000, 3)).astype("float32")
    pts[:, 1] = np.sign(pts[:, 1]) * np.maximum(np.abs(pts[:, 1]), 0.6)   # hollow-ish sides
    return pts


def test_t169_pins_go_to_their_part_side():
    from nivel5.modelo3d.pines_reales import ajustar, qa
    doc = {"alineacion": {"largo_m": 4.2, "ancho_m": 1.7, "alto_m": 1.2}, "pines": [
        {"id": 1, "pieza": "faro_delantero_izquierdo", "lado": "izquierda", "xyz": [1.8, -0.5, 0.6]},   # camera put it right
        {"id": 2, "pieza": "aleta_trasera_izquierda", "lado": "izquierda", "xyz": [-2.0, -0.46, 0.86]},
        {"id": 3, "pieza": "aleta_delantera_izquierda", "lado": "izquierda", "xyz": [1.4, 0.9, 0.5]},
        {"id": 4, "pieza": "llanta_delantera_izquierda", "lado": "izquierda", "xyz": [1.4, 0.9, 0.5]}]}
    out = ajustar(doc, _nube())
    assert all(r["lado_ok"] and r["sector_ok"] for r in qa(out))
    assert out["pines"][2]["xyz"] != out["pines"][3]["xyz"]                      # wing and wheel no longer share a point
    assert out["pines"][0]["xyz_camara"] == [1.8, -0.5, 0.6]


def test_t169_ply_reader(tmp_path):
    import numpy as np
    from nivel5.modelo3d.pines_reales import leer_ply
    v = np.zeros(3, dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("red", "u1"), ("green", "u1"), ("blue", "u1")])
    v["x"] = [1, 2, 3]
    head = b"ply\nformat binary_little_endian 1.0\nelement vertex 3\nproperty float x\nproperty float y\nproperty float z\n" \
           b"property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n"
    (tmp_path / "a.ply").write_bytes(head + v.tobytes())
    assert leer_ply(tmp_path / "a.ply")[:, 0].tolist() == [1, 2, 3]
