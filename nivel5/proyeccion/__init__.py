"""T-186 (D-043) · Project the 2D damage detections of the video onto a clean car mesh using the VGGT camera poses.

Pipeline for one video:
  1. VGGT run (Track A, `nivel5.modelo3d.reconstruccion.vggt_cpu`) left `data/cache/modelo3d/<v>/vggt.npz`: per-frame
     camera-from-world extrinsics, intrinsics (518 px VGGT image) and the frame times.
  2. The same alignment as the point cloud (`a_contrato.alinear`) maps the VGGT world to the contract frame
     (+X front, +Y car's left, +Z up, origin = centre of the footprint on the ground, length 4.2 m), so the mesh,
     the cloud and the cameras share one frame.
  3. The mesh (n3data, T-183; a placeholder two-box car until it arrives) is loaded from a GLB stored like
     `reconstruccion.glb` (glTF Y-up, i.e. contract frame with the −90° about X root) and fitted to the measured
     length / width / height of the car.
  4. For every damage: camera pose at its timestamp (interpolated between VGGT frames), ray through its 2D point
     (`box_2d` / `punto_2d` when the detection has one, otherwise the image centre), first triangle hit.
     A hit on the wrong side / end of the car for the detected part is rejected and the part-snapped pin of
     Track A (`pines_reconstruccion.json`) is dropped onto the mesh instead (`metodo: "pieza"`).
Output: `data/rodi/nivel5/proyeccion/<v>.json` (cameras in the contract frame + damages on the mesh).
No network, no API key, numpy only.
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "cache" / "modelo3d"
AUDIT = ROOT / "data" / "rodi" / "nivel5" / "auditoria"
MOD3D = ROOT / "data" / "rodi" / "nivel5" / "modelo3d"
OUT = ROOT / "data" / "rodi" / "nivel5" / "proyeccion"
FRONT = ("parachoques_delantero", "capo", "faro_delantero", "parabrisas", "rejilla", "matricula_delantera")
REAR = ("parachoques_trasero", "maletero", "piloto_trasero", "luna_trasera")
EJES = "+X front of the car, +Y car's left, +Z up; origin = centre of the car's footprint on the ground"


# ---------------------------------------------------------------- cameras
def transformacion(z, danos: list[dict], largo: float = 4.2) -> tuple[np.ndarray, np.ndarray, dict]:
    """Affine map VGGT world → contract frame used by the point cloud: p_c = A @ p + b (A = scale · rotation)."""
    from nivel5.modelo3d.reconstruccion.a_contrato import _arriba, _centros, alinear
    cams, dirs = _centros(z["extr"])
    probes = np.vstack([np.zeros(3), np.eye(3)]).astype(np.float32)  # 4 probe points, negligible for the crop
    xyz = np.vstack([z["xyz"], probes])
    out, _, _, _, info = alinear(xyz, cams, dirs, z["t"], danos, largo, _arriba(z["extr"]))
    p = out[-4:].astype(np.float64)
    b = p[0]
    A = (p[1:] - b).T  # column i = image of e_i
    return A, b, info


def camaras(z, A: np.ndarray, b: np.ndarray) -> list[dict]:
    """Per VGGT frame: time, centre, camera-from-contract rotation, intrinsics (518 px image), in the contract frame."""
    s = float(np.cbrt(abs(np.linalg.det(A))))
    M = A / s
    out = []
    for k in range(len(z["t"])):
        R, t = z["extr"][k][:, :3].astype(np.float64), z["extr"][k][:, 3].astype(np.float64)
        c = -R.T @ t
        out.append({"t": round(float(z["t"][k]), 3), "centro": (A @ c + b).round(4).tolist(),
                    "R": (R @ M.T).round(6).tolist(),  # x_cam ∝ R (p_c − centro): rows = camera axes in contract
                    "K": np.asarray(z["intr"][k], np.float64).round(3).tolist()})
    return out


def _slerp(R0: np.ndarray, R1: np.ndarray, a: float) -> np.ndarray:
    """Rotation a of the way from R0 to R1 (numpy only, T-207: no scipy on a grader's fresh install)."""
    D = np.asarray(R0).T @ np.asarray(R1)
    ang = np.arccos(np.clip((np.trace(D) - 1) / 2, -1.0, 1.0))
    if ang < 1e-9:
        return np.asarray(R0, float)
    w = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]])
    nw = np.linalg.norm(w)
    if nw < 1e-9:  # ~180°: axis from the symmetric part
        k = np.sqrt(np.maximum((np.diag(D) + 1) / 2, 0))
        k /= np.linalg.norm(k) or 1
    else:
        k = w / nw
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    t = a * ang
    return np.asarray(R0) @ (np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K)


def _rot_quat(q) -> np.ndarray:
    """glTF quaternion [x, y, z, w] → 3x3 matrix."""
    x, y, z, w = np.asarray(q, float) / (np.linalg.norm(q) or 1)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def pose_en(cams: list[dict], t: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Camera (centre, R, K) at time t: linear centre / K and slerp rotation between the two closest frames."""
    ts = np.array([c["t"] for c in cams])
    if t <= ts[0] or t >= ts[-1] or len(ts) == 1:
        c = cams[int(np.argmin(np.abs(ts - t)))]
        return np.array(c["centro"]), np.array(c["R"]), np.array(c["K"])
    i = int(np.searchsorted(ts, t)) - 1
    a = (t - ts[i]) / max(ts[i + 1] - ts[i], 1e-9)
    c0, c1 = cams[i], cams[i + 1]
    rot = _slerp(np.array(c0["R"]), np.array(c1["R"]), a)
    lerp = lambda u, v: (1 - a) * np.array(u) + a * np.array(v)  # noqa: E731
    return lerp(c0["centro"], c1["centro"]), rot, lerp(c0["K"], c1["K"])


def pixel(xn: float, yn: float, w: int, h: int, lado: int = 518) -> tuple[float, float]:
    """Normalised point of the ORIGINAL frame → pixel of the VGGT image ('crop' mode: width → 518, height centre-cropped)."""
    hs = h * lado / w
    off = max(hs - lado, 0) / 2
    return xn * lado, yn * hs - off


def punto_2d(d: dict) -> tuple[float, float, str]:
    """2D point of a detection, normalised 0..1 (x, y). Gemini box_2d = [ymin, xmin, ymax, xmax] on 0..1000."""
    bx = d.get("box_2d")
    if isinstance(bx, (list, tuple)) and len(bx) == 4:
        return (bx[1] + bx[3]) / 2000, (bx[0] + bx[2]) / 2000, "box_2d"
    p = d.get("punto_2d")
    if isinstance(p, (list, tuple)) and len(p) == 2:
        return float(p[0]), float(p[1]), "punto_2d"
    return 0.5, 0.5, "centro_imagen"


def rayo(centro, R, K, u: float, v: float) -> tuple[np.ndarray, np.ndarray]:
    d = R.T @ np.linalg.solve(K, np.array([u, v, 1.0]))
    return np.asarray(centro, float), d / np.linalg.norm(d)


# ---------------------------------------------------------------- mesh
def _trs(n: dict) -> np.ndarray:
    if "matrix" in n:
        return np.array(n["matrix"], float).reshape(4, 4).T
    m = np.eye(4)
    m[:3, :3] = _rot_quat(n.get("rotation", [0, 0, 0, 1])) * np.array(n.get("scale", [1, 1, 1]))
    m[:3, 3] = n.get("translation", [0, 0, 0])
    return m


def cargar_glb(path: Path) -> np.ndarray:
    """Triangles (T, 3, 3) of every mesh of a GLB, node transforms applied, converted from glTF Y-up to Z-up
    (contract) — the inverse of the −90° about X root our GLBs carry."""
    data = Path(path).read_bytes()
    jl = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20:20 + jl])
    binc = data[20 + jl + 8:]
    comp = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def acc(i):
        a = g["accessors"][i]
        bv = g["bufferViews"][a["bufferView"]]
        dt = np.dtype(comp[a["componentType"]])
        k = ncomp[a["type"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride") or dt.itemsize * k
        raw = np.frombuffer(binc, np.uint8, count=stride * (a["count"] - 1) + dt.itemsize * k, offset=off)
        rows = np.lib.stride_tricks.as_strided(raw, (a["count"], dt.itemsize * k), (stride, 1))
        return np.ascontiguousarray(rows).view(dt).reshape(a["count"], k)

    tris = []

    def walk(ni, parent):
        n = g["nodes"][ni]
        m = parent @ _trs(n)
        if "mesh" in n:
            for pr in g["meshes"][n["mesh"]]["primitives"]:
                if pr.get("mode", 4) != 4 or "POSITION" not in pr.get("attributes", {}):
                    continue
                v = acc(pr["attributes"]["POSITION"]).astype(np.float64)
                v = v @ m[:3, :3].T + m[:3, 3]
                idx = acc(pr["indices"]).ravel() if "indices" in pr else np.arange(len(v))
                tris.append(v[idx.reshape(-1, 3)])
        for c in n.get("children", []):
            walk(c, m)

    for root in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(root, np.eye(4))
    t = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
    return t[..., [0, 2, 1]] * np.array([1, -1, 1])  # glTF (x, y_up, z) → contract (x, −z, y)


def ajustar(tris: np.ndarray, largo: float, ancho: float, alto: float) -> np.ndarray:
    """Scale the mesh to the car length measured by VGGT, centred on the footprint, wheels on z = 0."""
    p = tris.reshape(-1, 3)
    lo, hi = p.min(0), p.max(0)
    # uniform scale from the length only: VGGT's width / height are noisy (elisenda measured 2.7 m wide) and a
    # stretched mesh looks wrong; n3data's body-type mesh already has the right proportions
    s = largo / max(hi[0] - lo[0], 1e-9)
    c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    return (tris - c) * s


def malla_provisional(largo: float = 4.2, ancho: float = 1.75, alto: float = 1.45) -> np.ndarray:
    """Placeholder until n3data's mesh (T-183): lower body box + narrower cabin box, contract frame."""
    def caja(x0, x1, y0, y1, z0, z1):
        v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
        f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1),
             (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
        return v[np.array(f)]
    L, W = largo / 2, ancho / 2
    return np.concatenate([caja(-L, L, -W, W, 0.15 * alto, 0.62 * alto),
                           caja(-0.55 * L, 0.35 * L, -0.85 * W, 0.85 * W, 0.62 * alto, alto)])


def intersecar(o: np.ndarray, d: np.ndarray, tris: np.ndarray) -> tuple[float, int]:
    """Möller–Trumbore against all triangles: (distance, triangle index) of the first hit, (inf, -1) if none."""
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    pv = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, pv)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
    tv = o - v0
    u = np.einsum("ij,ij->i", tv, pv) * inv
    qv = np.cross(tv, e1)
    v = (qv @ d) * inv
    t = np.einsum("ij,ij->i", e2, qv) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)
    if not hit.any():
        return float("inf"), -1
    k = int(np.argmin(np.where(hit, t, np.inf)))
    return float(t[k]), k


def _normal(tri: np.ndarray, d: np.ndarray) -> np.ndarray:
    n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
    n /= np.linalg.norm(n) or 1
    return -n if n @ d > 0 else n  # facing the camera


# ---------------------------------------------------------------- damages
def coherente(d: dict, p: np.ndarray, largo: float) -> bool:
    """Is a point on the side / end of the car that the detected part says? (lenient: unknown → True)."""
    pieza, lado = str(d.get("pieza") or ""), str(d.get("lado") or "")
    if lado.startswith("izq") and p[1] < -0.1:
        return False
    if lado.startswith("der") and p[1] > 0.1:
        return False
    # T-191: the part NAME is stricter than `lado` (jordi's headlights landed on the centre of the grille)
    if "izquierd" in pieza and p[1] < 0.15:
        return False
    if "derech" in pieza and p[1] > -0.15:
        return False
    if any(pieza.startswith(f) for f in FRONT) and p[0] < 0.1 * largo:
        return False
    if any(pieza.startswith(r) for r in REAR) and p[0] > -0.1 * largo:
        return False
    return True


def soltar_en_malla(p: np.ndarray, tris: np.ndarray, n_dir: int = 64) -> tuple[np.ndarray, np.ndarray] | None:
    """Drop a point (e.g. a part-snapped pin) onto the closest mesh surface: rays through the point from outside, in
    n_dir directions (Fibonacci sphere), keep the hit nearest to the point."""
    i = np.arange(n_dir) + 0.5
    phi, th = np.arccos(1 - 2 * i / n_dir), np.pi * (1 + 5 ** 0.5) * i
    dirs = np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)]
    best = None
    for d in dirs:
        o = p - 6 * d
        t, k = intersecar(o, d, tris)
        if k < 0:
            continue
        q = o + t * d
        e = float(np.linalg.norm(q - p))
        if best is None or e < best[0]:
            best = (e, q, _normal(tris[k], d))
    return None if best is None else (best[1], best[2])


def encaje(pieza: str, p: np.ndarray, L: float, W: float, H: float) -> float:
    """1 when a point lies where the named part is on a car (coarse regions in the contract frame), else 0."""
    x, y, z = p[0] / L, abs(p[1]) / W, p[2] / H  # x in [-0.5, 0.5], y in [0, 0.5], z in [0, 1]
    pz = str(pieza or "")
    reglas = [
        (("llanta", "rueda", "neumatico", "tapacubos"), z < 0.42 and 0.18 < abs(x) < 0.42 and y > 0.3),
        (("parachoques",), abs(x) > 0.38 and z < 0.55),
        (("techo",), z > 0.8),
        (("capo",), x > 0.18 and z > 0.5 and y < 0.4),
        (("maletero", "porton"), x < -0.25 and z > 0.4),
        (("faro_delantero", "rejilla", "matricula_delantera"), x > 0.4 and 0.25 < z < 0.7),
        (("piloto_trasero", "matricula_trasera"), x < -0.4 and 0.25 < z < 0.75),
        (("puerta", "maneta", "ventanilla"), abs(x) < 0.3 and 0.25 < z < 0.85 and y > 0.35),
        (("aleta",), 0.22 < abs(x) < 0.47 and 0.25 < z < 0.75 and y > 0.3),
        (("retrovisor",), 0.0 < x < 0.25 and 0.5 < z < 0.85 and y > 0.35),
        (("estribo", "talonera", "bajo"), abs(x) < 0.3 and z < 0.35 and y > 0.35),
        (("parabrisas",), 0.05 < x < 0.3 and z > 0.65),
        (("luna_trasera",), -0.4 < x < -0.15 and z > 0.65),
    ]
    for claves, ok in reglas:
        if any(pz.startswith(c) for c in claves):
            return 1.0 if ok else 0.0
    return 0.5  # unknown part: no preference


def buscar_en_cuadro(d: dict, c, R, K, tris, L, W, H, lado_img: int = 518, n: int = 9, frac: float = 0.7):
    """No 2D point in the detection: try a grid of rays over the central part of the frame and keep the hit that
    lies on the detected part (closest to the image centre among those). (hit, normal, coherent) or None."""
    mejor = None
    for gy in np.linspace(-frac / 2, frac / 2, n):
        for gx in np.linspace(-frac / 2, frac / 2, n):
            o, dr = rayo(c, R, K, (0.5 + gx) * lado_img, (0.5 + gy) * lado_img)
            dist, k = intersecar(o, dr, tris)
            if k < 0:
                continue
            p = o + dist * dr
            ok = coherente(d, p, L)
            score = encaje(d.get("pieza"), p, L, W, H) + (1.0 if ok else 0.0) - 0.6 * float(np.hypot(gx, gy))
            if mejor is None or score > mejor[0]:
                mejor = (score, p, _normal(tris[k], dr), ok)
    return None if mejor is None else mejor[1:]


CORNER = ("faro", "piloto", "aleta", "llanta", "rueda", "parachoques", "retrovisor", "neumatico")


def _espejo(nombre: str) -> str:
    return nombre.replace("izquierd", "@@").replace("derech", "izquierd").replace("@@", "derech")


def lado_por_camara(d: dict, cams: list[dict]) -> tuple[dict, str | None]:
    """T-206: a part on a corner of the car (light, wing, wheel, bumper end, mirror) named LEFT while the phone was
    clearly on the car's RIGHT at that moment (or the reverse) is almost always the model naming it from the viewer's
    side (e.g. 'left headlight' = the one on the left of the picture when facing the front). The pin goes on the
    camera's side, where the photo was taken. Returns (damage with the mirrored part/side, original part) or (d, None)."""
    pieza, t = str(d.get("pieza") or ""), d.get("timestamp_s")
    if not cams or t is None or not any(pieza.startswith(c) for c in CORNER):
        return d, None
    if "izquierd" not in pieza and "derech" not in pieza:
        return d, None
    c, _, _ = pose_en(cams, float(t))
    lado_cam = "izquierda" if c[1] > 1.0 else "derecha" if c[1] < -1.0 else None
    if lado_cam is None or lado_cam in pieza.replace("izquierdo", "izquierda").replace("derecho", "derecha"):
        return d, None
    d2 = dict(d, pieza=_espejo(pieza), lado=lado_cam)
    return d2, pieza


def proyectar(danos: list[dict], cams: list[dict], tris: np.ndarray, frame_wh: tuple[int, int], largo: float,
              pines_pieza: dict | None = None, lado_img: int = 518, por_pieza: bool = True) -> list[dict]:
    out = []
    ext = tris.reshape(-1, 3)
    W, H = float(np.ptp(ext[:, 1])), float(ext[:, 2].max())
    pines_pieza = pines_pieza or {}
    for i, d in enumerate(danos, 1):
        did = d.get("id", i)
        d, espejo = lado_por_camara(d, cams)
        xn, yn, origen2d = punto_2d(d)
        u, v = pixel(xn, yn, *frame_wh, lado=lado_img)
        tiempos = [d.get("timestamp_s")] + [d.get(k) for k in ("t_ini", "t_fin")]
        hits = []
        for t in [x for x in tiempos if x is not None]:
            c, R, K = pose_en(cams, float(t))
            if origen2d == "centro_imagen" and por_pieza:
                h = buscar_en_cuadro(d, c, R, K, tris, largo, W, H, lado_img)
                if h is not None:
                    hits.append((h[0], h[1], float(t), h[2]))
                continue
            o, dr = rayo(c, R, K, u, v)
            dist, k = intersecar(o, dr, tris)
            if k >= 0:
                p = o + dist * dr
                hits.append((p, _normal(tris[k], dr), float(t), coherente(d, p, largo)))
        buenos = [h for h in hits if h[3]]
        rec = {"id": did, "pieza": d.get("pieza"), "lado": d.get("lado"), "tipo": d.get("tipo"),
               "gravedad": d.get("gravedad"), "descripcion": d.get("descripcion") or d.get("zona") or "",
               "t": d.get("timestamp_s"), "punto_2d": [round(xn, 3), round(yn, 3)], "punto_2d_origen": origen2d}
        if espejo:  # T-206: pinned on the side the phone was filming (the photo's side); the name was mirrored
            rec.update(pieza_detectada=espejo, lado_corregido_por_camara=True)
        if origen2d == "centro_imagen" and por_pieza:
            rec["punto_2d_origen"] = "busqueda_por_pieza"  # ray picked inside the frame where the part is
        if buenos:
            p = np.median([h[0] for h in buenos], axis=0)
            n = np.mean([h[1] for h in buenos], axis=0)
            rec.update(metodo="rayo_camara", rayos=len(hits), rayos_coherentes=len(buenos))
        else:
            pin = pines_pieza.get(did)
            caida = soltar_en_malla(np.array(pin), tris) if pin is not None else None
            if caida is None:
                rec.update(xyz=None, normal=None, metodo="sin_impacto", rayos=len(hits), rayos_coherentes=0)
                out.append(rec)
                continue
            p, n = caida
            rec.update(metodo="pieza", rayos=len(hits), rayos_coherentes=0)
        n = n / (np.linalg.norm(n) or 1)
        rec.update(xyz=[round(float(x), 3) for x in p], normal=[round(float(x), 3) for x in n])
        out.append(rec)
    return out


def color_real(video: str, mod3d: Path = MOD3D, audit: Path = AUDIT) -> str | None:
    """Body colour of the real car (hex) from Track A's cleaned VGGT cloud: points on the doors (sides, mid height,
    middle of the length), darkest half (tyres, shadows, glass, shade) and brightest 5 % (reflections) dropped, median RGB."""
    ply = mod3d / video / "reconstruccion.ply"
    if not ply.is_file():
        return None
    data = ply.read_bytes()
    end = data.index(b"end_header\n") + len(b"end_header\n")
    n = int(data[:end].split(b"element vertex ")[1].split(b"\n")[0])
    rec = np.frombuffer(data, np.dtype([("p", "<f4", 3), ("c", "u1", 3)]), count=n, offset=end)
    p, c = rec["p"].astype(np.float64), rec["c"].astype(np.float64)
    L, W, H = np.ptp(p[:, 0]), np.ptp(p[:, 1]), np.percentile(p[:, 2], 98)
    m = (np.abs(p[:, 0]) < 0.3 * L) & (np.abs(p[:, 1]) > 0.25 * W) & (p[:, 2] > 0.3 * H) & (p[:, 2] < 0.62 * H)
    if m.sum() < 200:
        m = np.ones(n, bool)
    c = c[m]
    lum = c @ np.array([0.299, 0.587, 0.114])
    lo, hi = np.percentile(lum, [50, 95])
    c = c[(lum >= lo) & (lum <= hi)]
    rgb = np.median(c, axis=0) / 255
    return _hex(_con_nombre(rgb, _nombre_color(video, mod3d, audit)))


NOMBRES = {"blanco": (0.92, 0.92, 0.91), "gris": (0.55, 0.56, 0.58), "plata": (0.75, 0.76, 0.78),
           "negro": (0.12, 0.12, 0.13), "azul": (0.16, 0.27, 0.52), "rojo": (0.62, 0.12, 0.12),
           "verde": (0.18, 0.40, 0.25), "amarillo": (0.90, 0.75, 0.15), "naranja": (0.90, 0.45, 0.12),
           "marron": (0.40, 0.28, 0.18), "beige": (0.80, 0.74, 0.62)}


def _hex(rgb) -> str:
    r, g, b = (int(round(255 * min(max(x, 0), 1))) for x in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def _nombre_color(video: str, mod3d: Path = MOD3D, audit: Path = AUDIT) -> str | None:
    """Colour word of the car from the detection / Rodi's sheet, e.g. 'Renault Megane I (azul)' → 'azul'."""
    for f in (mod3d / video / "pines_reconstruccion.json", audit / f"{video}_deteccion.json"):
        if f.is_file():
            veh = str(json.loads(f.read_text(encoding="utf-8")).get("vehiculo") or "").lower()
            for k in NOMBRES:
                if k in veh.replace("ó", "o").replace("ó", "o"):
                    return k
    return None


def _con_nombre(rgb: np.ndarray, nombre: str | None) -> np.ndarray:
    """The cloud colour is the car's real tint but phone exposure greys whites and VGGT's weak clouds can drift in
    hue; when the colour word disagrees, keep the cloud's brightness and take the hue from the word (whites lifted)."""
    if nombre is None:
        return rgb
    ref = np.array(NOMBRES[nombre])
    lum = float(rgb @ [0.299, 0.587, 0.114])
    if nombre in ("blanco", "plata", "beige"):
        return 0.5 * rgb / max(lum, 1e-6) * max(lum, 0.82) + 0.5 * ref  # lift a greyed white
    if nombre == "gris":  # "gris" in the sheets is usually silver; night / shade made the xsara near black (app)
        lum = max(lum, 0.62)
    if nombre in ("gris", "negro"):
        return 0.7 * np.full(3, lum) + 0.3 * ref * (lum / max(float(ref @ [0.299, 0.587, 0.114]), 1e-6))
    sat = float(rgb.max() - rgb.min())
    ref_sat = float(ref.max() - ref.min())
    mismo_tono = (sat < 0.08 and ref_sat < 0.08) or (sat >= 0.08 and int(np.argmax(rgb)) == int(np.argmax(ref)))
    if mismo_tono:
        return rgb
    return ref * (lum / max(float(ref @ [0.299, 0.587, 0.114]), 1e-6))


def revision(danos: list[dict], tris: np.ndarray, largo: float) -> dict:
    """T-191 sanity check: is every projected damage in the zone its part label says (side from the part name /
    `lado`, end for front/rear parts, coarse part region)? Returns counts + the mismatches."""
    ext = tris.reshape(-1, 3)
    W, H = float(np.ptp(ext[:, 1])), float(ext[:, 2].max())
    malos = []
    for d in danos:
        if d.get("xyz") is None:
            malos.append({"id": d.get("id"), "pieza": d.get("pieza"), "motivo": "sin_impacto"})
            continue
        p = np.array(d["xyz"])
        if not coherente(d, p, largo):
            malos.append({"id": d.get("id"), "pieza": d.get("pieza"), "motivo": "lado_o_extremo", "xyz": d["xyz"]})
        elif encaje(d.get("pieza"), p, largo, W, H) < 0.5:
            malos.append({"id": d.get("id"), "pieza": d.get("pieza"), "motivo": "fuera_de_la_zona_de_la_pieza",
                          "xyz": d["xyz"]})
    return {"danos": len(danos), "en_su_zona": len(danos) - len(malos), "fuera": malos}


def build(video: str, malla: str | None = None, out_dir: Path = OUT, audit: Path = AUDIT, mod3d: Path = MOD3D,
          deteccion: Path | None = None) -> dict:
    """audit = folder of <video>_deteccion.json, mod3d = folder of <video>/pines_reconstruccion.json (Track A);
    defaults = Rodi's videos, other folders for our own videos (e.g. data/propio/nivel5/xsara/)."""
    z = np.load(CACHE / video / "vggt.npz")
    det_path = Path(deteccion) if deteccion else audit / f"{video}_deteccion.json"
    det = json.loads(det_path.read_text(encoding="utf-8")) if det_path.is_file() else {"danos": []}
    danos = det.get("danos", [])
    rec_path = mod3d / video / "pines_reconstruccion.json"
    rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.is_file() else {}
    al = rec.get("alineacion") or {}
    A, b, info = transformacion(z, danos, al.get("largo_m", 4.2))
    largo, ancho, alto = info["largo_m"], info["ancho_m"], info["alto_m"]
    cams = camaras(z, A, b)
    if malla:
        tris, malla_origen = ajustar(cargar_glb(Path(malla)), largo, ancho, alto), str(Path(malla).as_posix())
    else:
        tris, malla_origen = malla_provisional(largo, ancho, alto), "placeholder_two_boxes"
    frames = sorted((CACHE / video / "frames").glob("*.jpg"))
    wh = (720, 1280)
    if frames:
        from PIL import Image
        with Image.open(frames[0]) as im:
            wh = im.size
    pines_pieza = {p["id"]: p["xyz"] for p in rec.get("pines", []) if p.get("xyz")}
    res = proyectar(danos, cams, tris, wh, largo, pines_pieza, int(z["hw"][1]) if "hw" in z.files else 518)
    doc = {"video": f"{video}.mp4", "ejes": EJES, "unidades": "m", "malla": malla_origen, "color_real": color_real(video, mod3d, audit),
           "medidas_m": {"largo": round(largo, 3), "ancho": round(ancho, 3), "alto": round(alto, 3)},
           "imagen_vggt_px": [int(x) for x in z["hw"]] if "hw" in z.files else [518, 518],
           "frame_original_px": list(wh),
           "nota": "Cameras: x_cam ∝ R·(p − centro), pixel = K·x_cam on the VGGT image (frame width → 518 px, height "
                   "centre-cropped). Damages: ray from the camera at the damage time through its 2D point, first mesh "
                   "hit; metodo 'pieza' = hit was on the wrong side/end for the part, so the part-snapped pin of "
                   "Track A was dropped onto the mesh instead.",
           "camaras": cams, "danos": res, "revision": revision(res, tris, largo)}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{video}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return doc
