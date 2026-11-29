"""T-186 tests: synthetic cameras + placeholder mesh, no VGGT, no network."""
import json
import struct

import numpy as np

from nivel5.proyeccion import (cargar_glb, intersecar, malla_provisional, pixel, pose_en, proyectar, punto_2d,
                               soltar_en_malla)

K = [[400.0, 0, 259], [0, 400.0, 259], [0, 0, 1]]


def _cam_front(t=0.0, x=6.0):
    # camera on +X looking back at the car (−X), image-down = −Z
    return {"t": t, "centro": [x, 0.0, 0.6], "R": [[0, 1, 0], [0, 0, -1], [-1, 0, 0]], "K": K}


def test_ray_hits_the_front_face():
    tris = malla_provisional(4.2, 1.75, 1.45)
    d = {"id": 1, "pieza": "parachoques_delantero", "lado": "centro", "timestamp_s": 0.0}
    r = proyectar([d], [_cam_front()], tris, (518, 518), 4.2, por_pieza=False)[0]
    assert r["metodo"] == "rayo_camara" and r["punto_2d_origen"] == "centro_imagen"
    assert abs(r["xyz"][0] - 2.1) < 1e-6 and abs(r["xyz"][1]) < 1e-6
    assert r["normal"][0] > 0.99  # facing the camera


def test_box_2d_moves_the_hit_sideways():
    tris = malla_provisional()
    d = {"id": 1, "pieza": "parachoques_delantero", "timestamp_s": 0.0, "box_2d": [450, 600, 550, 660]}  # right of image
    r = proyectar([d], [_cam_front()], tris, (518, 518), 4.2)[0]
    assert r["punto_2d_origen"] == "box_2d" and r["xyz"][1] > 0.2  # image right = car's left when facing the front


def test_wrong_end_falls_back_to_the_part_pin():
    tris = malla_provisional()
    d = {"id": 7, "pieza": "parachoques_trasero", "timestamp_s": 0.0}  # camera sees the FRONT
    r = proyectar([d], [_cam_front()], tris, (518, 518), 4.2, pines_pieza={7: [-2.3, 0.0, 0.5]})[0]
    assert r["metodo"] == "pieza" and abs(r["xyz"][0] + 2.1) < 0.05


def test_pose_interpolation_and_pixel_mapping():
    a, b = _cam_front(0.0, 6.0), _cam_front(2.0, 8.0)
    c, R, _ = pose_en([a, b], 1.0)
    assert np.allclose(c, [7.0, 0, 0.6]) and np.allclose(R, a["R"])
    assert pixel(0.5, 0.5, 720, 1280) == (259.0, 259.0)  # portrait frame, centre-cropped
    assert punto_2d({}) == (0.5, 0.5, "centro_imagen")


def test_intersect_miss_and_drop():
    tris = malla_provisional()
    assert intersecar(np.array([0, 0, 5.0]), np.array([0, 0, 1.0]), tris)[1] == -1
    q, n = soltar_en_malla(np.array([0.0, 0.0, 3.0]), tris)
    assert abs(q[2] - 1.45) < 0.05 and n[2] > 0.9  # roof


def test_glb_loader_converts_y_up(tmp_path):
    v = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], np.float32)  # glTF: y = up
    binc = v.tobytes()
    g = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"}],
         "bufferViews": [{"buffer": 0, "byteLength": len(binc)}], "buffers": [{"byteLength": len(binc)}]}
    js = json.dumps(g).encode()
    js += b" " * (-len(js) % 4)
    data = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binc)) + struct.pack("<II", len(js), 0x4E4F534A) \
        + js + struct.pack("<II", len(binc), 0x004E4942) + binc
    p = tmp_path / "m.glb"
    p.write_bytes(data)
    t = cargar_glb(p)
    assert t.shape == (1, 3, 3) and np.allclose(t[0, 2], [0, 0, 1])  # glTF +Y → contract +Z


def test_part_search_puts_a_wheel_damage_low():
    tris = malla_provisional(4.2, 1.75, 1.45)
    # camera on the car's left side (+Y) looking at the car (−Y), image-down = −Z, aimed at the front door
    cam = {"t": 0.0, "centro": [0.6, 4.0, 0.8], "R": [[-1, 0, 0], [0, 0, -1], [0, -1, 0]], "K": [[300.0, 0, 259], [0, 300.0, 259], [0, 0, 1]]}
    d = {"id": 1, "pieza": "llanta_delantera_izquierda", "lado": "izquierda", "timestamp_s": 0.0}
    centro = proyectar([d], [cam], tris, (518, 518), 4.2, por_pieza=False)[0]
    r = proyectar([d], [cam], tris, (518, 518), 4.2)[0]
    assert r["punto_2d_origen"] == "busqueda_por_pieza"
    assert r["xyz"][2] < 0.42 * 1.45 < centro["xyz"][2] and r["xyz"][0] > 0.18 * 4.2 and r["xyz"][1] > 0.8


def test_revision_flags_a_left_part_on_the_right():
    from nivel5.proyeccion import revision
    tris = malla_provisional()
    bien = {"id": 1, "pieza": "faro_delantero_izquierdo", "lado": "izquierda", "xyz": [2.1, 0.5, 0.6]}
    mal = {"id": 2, "pieza": "faro_delantero_izquierdo", "lado": "izquierda", "xyz": [2.1, -0.05, 0.6]}
    r = revision([bien, mal], tris, 4.2)
    assert r["en_su_zona"] == 1 and r["fuera"][0]["id"] == 2 and r["fuera"][0]["motivo"] == "lado_o_extremo"


def test_light_named_from_the_viewer_goes_to_the_camera_side():
    # phone on the car's RIGHT (y < 0), front corner, damage called "left headlight": pinned on the right one
    cam = {"t": 0.0, "centro": [4.0, -2.5, 0.8], "R": [[0.53, 0.85, 0], [0, 0, -1], [-0.85, 0.53, 0]],
           "K": [[300.0, 0, 259], [0, 300.0, 259], [0, 0, 1]]}
    tris = malla_provisional()
    d = {"id": 3, "pieza": "faro_delantero_izquierdo", "lado": "izquierda", "timestamp_s": 0.0}
    r = proyectar([d], [cam], tris, (518, 518), 4.2)[0]
    assert r["pieza"] == "faro_delantero_derecho" and r["pieza_detectada"] == "faro_delantero_izquierdo"
    assert r["xyz"][1] < 0


def test_audit_agrees_on_every_published_pin():
    # T-206: no pin may sit on the side opposite to its part, nor opposite to the camera that took its photo
    from nivel5.proyeccion import OUT
    from nivel5.proyeccion.auditar import auditar
    for p in OUT.glob("*.json"):
        if p.stem.endswith("_deteccion"):
            continue
        malos = [f for f in auditar(json.loads(p.read_text(encoding="utf-8"))) if f["problemas"]]
        assert not malos, (p.stem, malos)
