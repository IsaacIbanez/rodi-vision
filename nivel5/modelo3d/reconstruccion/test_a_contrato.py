"""Track A converter (T-154): alignment, front sign and pins on a synthetic car seen by a ring of cameras."""
import numpy as np

from nivel5.modelo3d.reconstruccion import a_contrato as ac


def _escena(giro=0.7, n_cam=20):
    rng = np.random.default_rng(0)
    # car box 4 x 1.8 x 1.4 (front = +x), ground plane around it
    car = rng.uniform([-2, -0.9, 0], [2, 0.9, 1.4], (6000, 3))
    cara = rng.integers(0, 3, 6000)  # project every point onto a face of the box (a cloud is a surface)
    lim = np.array([2, 0.9, 1.4])
    signo = np.where(cara == 2, 1.0, rng.choice([-1.0, 1.0], 6000))  # sides ±x, ±y; only the roof for z
    car[np.arange(6000), cara] = np.where(cara == 2, 1.4, signo * lim[cara])
    suelo = np.c_[rng.uniform(-3.5, 3.5, (3000, 2)), np.zeros(3000)]
    xyz = np.vstack([car, suelo])
    ang = np.linspace(0, 2 * np.pi, n_cam, endpoint=False)
    cams = np.c_[3.2 * np.cos(ang), 2.6 * np.sin(ang), np.full(n_cam, 1.3)]
    # arbitrary similarity transform of the whole scene (what an SfM/VGGT frame looks like)
    c, s = np.cos(giro), np.sin(giro)
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    T = np.array([5.0, -2.0, 1.0])
    w = lambda p: (p @ R.T) * 0.37 + T
    dirs = (np.c_[0 * ang, 0 * ang, np.full(n_cam, 0.5)] - cams)
    dirs[:, 2] = 0.3 - cams[:, 2]
    dirs = dirs @ R.T
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    return w(xyz), w(cams), dirs, ang


def test_alignment_front_and_pins():
    xyz, cams, dirs, ang = _escena()
    t = np.arange(len(cams), dtype=float)  # camera k at t = k s; camera 0 is in front of the car (+x)
    danos = [{"id": 1, "pieza": "parachoques_delantero", "timestamp_s": 0.0},
             {"id": 2, "pieza": "puerta_delantera_izquierda", "lado": "izquierda", "timestamp_s": 5.0}]
    car, cams_c, dirs_c, mask, info = ac.alinear(xyz, cams, dirs, t, danos, largo=4.0)
    assert info["frente_por"] == "frontal"
    pts = car[mask]
    assert abs((np.percentile(pts[:, 0], 98) - np.percentile(pts[:, 0], 2)) - 4.0) < 0.05
    assert np.percentile(pts[:, 2], 50) > 0  # car above the ground, up = +Z
    p = ac.pines(car, cams_c, dirs_c, t, danos, mask)
    assert p[0]["xyz"][0] > 1.5  # front bumper pin on the front end (+X)
    assert p[1]["xyz"][1] > 0.6  # camera 5 (quarter turn) looks at the car's left side (+Y)


def test_points_glb_is_valid(tmp_path):
    import json
    import struct
    xyz = np.random.default_rng(1).random((500, 3))
    rgb = np.full((500, 3), 200)
    n = ac.write_points_glb(tmp_path / "r.glb", xyz, rgb)
    b = (tmp_path / "r.glb").read_bytes()
    magic, ver, total = struct.unpack("<III", b[:12])
    assert magic == 0x46546C67 and ver == 2 and total == n == len(b)
    ln, _ = struct.unpack("<II", b[12:20])
    g = json.loads(b[20:20 + ln])
    assert g["meshes"][0]["primitives"][0]["mode"] == 0 and g["accessors"][0]["count"] == 500
