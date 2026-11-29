"""Level 5 · 3D car with the damages pinned on it (T-154, Track B "generico").

    py -3 -m nivel5.modelo3d sergi                 # cached detection of data/rodi/nivel5/auditoria/sergi_deteccion.json
    py -3 -m nivel5.modelo3d mi_coche --deteccion out5.json --video ruta/al/video.mp4

Writes data/rodi/nivel5/modelo3d/<video>/modelo.glb + pines.json + frames/*.jpg (thumbnails). No LLM calls, no
network, numpy + OpenCV only (the GLB writer is ~50 lines below, no extra dependency).

Coordinates (metres) — contract shared with a future Track A reconstruction:
  +X = towards the FRONT of the car (length), +Y = the car's LEFT (driver side in Spain), +Z = UP;
  origin = centre of the wheelbase, on the ground. pines.json uses these axes.
glTF is Y-up, so the GLB has one root node "coche" rotated -90° about X (Z-up → Y-up); the viewer applies the same
rotation to the pins. Every part is its own node named with the canonical vocabulary of nivel5/postproceso.py
(puerta_delantera_izquierda, parachoques_trasero…), so the frontend can highlight the damaged part by name.
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path
from typing import Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data/rodi/nivel5/modelo3d"
AUDIT_DIR = ROOT / "data/rodi/nivel5/auditoria"
FRAMES_DIR = ROOT / "data/cache/nivel5"

# ---------------------------------------------------------------- geometry (generic compact car, ~4.3 × 1.8 × 1.45 m)
BODY, GLASS, DARK, LIGHT_F, LIGHT_R, TYRE = ("carroceria", (0.80, 0.82, 0.85, 1)), ("cristal", (0.35, 0.45, 0.55, 0.85)), \
    ("plastico", (0.18, 0.18, 0.20, 1)), ("faro", (0.95, 0.95, 0.85, 1)), ("piloto", (0.75, 0.10, 0.10, 1)), \
    ("neumatico", (0.08, 0.08, 0.08, 1))

# name: (x0, x1, y0, y1, z0, z1, material, outward normal of the face where a damage pin goes)
_L, _R = (0.80, 0.90), (-0.90, -0.80)
BOXES: dict[str, tuple] = {
    "carroceria": (-1.95, 1.95, -0.80, 0.80, 0.25, 0.80, BODY, None),
    "habitaculo": (-1.40, 0.90, -0.70, 0.70, 0.95, 1.38, DARK, None),
    "parachoques_delantero": (1.95, 2.15, -0.86, 0.86, 0.22, 0.58, BODY, (1, 0, 0)),
    "rejilla": (2.00, 2.12, -0.38, 0.38, 0.58, 0.78, DARK, (1, 0, 0)),
    "faro_delantero_izquierdo": (1.97, 2.11, 0.42, 0.80, 0.66, 0.80, LIGHT_F, (1, 0, 0)),
    "faro_delantero_derecho": (1.97, 2.11, -0.80, -0.42, 0.66, 0.80, LIGHT_F, (1, 0, 0)),
    "capo": (0.95, 1.97, -0.80, 0.80, 0.80, 0.95, BODY, (0, 0, 1)),
    "aleta_delantera_izquierda": (1.00, 1.95, *_L, 0.25, 0.95, BODY, (0, 1, 0)),
    "aleta_delantera_derecha": (1.00, 1.95, *_R, 0.25, 0.95, BODY, (0, -1, 0)),
    "puerta_delantera_izquierda": (0.00, 1.00, *_L, 0.25, 0.95, BODY, (0, 1, 0)),
    "puerta_delantera_derecha": (0.00, 1.00, *_R, 0.25, 0.95, BODY, (0, -1, 0)),
    "puerta_trasera_izquierda": (-1.00, 0.00, *_L, 0.25, 0.95, BODY, (0, 1, 0)),
    "puerta_trasera_derecha": (-1.00, 0.00, *_R, 0.25, 0.95, BODY, (0, -1, 0)),
    "aleta_trasera_izquierda": (-1.95, -1.00, *_L, 0.25, 0.95, BODY, (0, 1, 0)),
    "aleta_trasera_derecha": (-1.95, -1.00, *_R, 0.25, 0.95, BODY, (0, -1, 0)),
    "estribo_izquierdo": (-1.00, 1.00, 0.84, 0.93, 0.16, 0.25, DARK, (0, 1, 0)),
    "estribo_derecho": (-1.00, 1.00, -0.93, -0.84, 0.16, 0.25, DARK, (0, -1, 0)),
    "parachoques_trasero": (-2.15, -1.95, -0.86, 0.86, 0.22, 0.58, BODY, (-1, 0, 0)),
    "maletero": (-2.10, -1.95, -0.80, 0.80, 0.58, 0.95, BODY, (-1, 0, 0)),
    "piloto_trasero_izquierdo": (-2.13, -2.00, 0.42, 0.80, 0.74, 0.88, LIGHT_R, (-1, 0, 0)),
    "piloto_trasero_derecho": (-2.13, -2.00, -0.80, -0.42, 0.74, 0.88, LIGHT_R, (-1, 0, 0)),
    "parabrisas": (0.62, 0.95, -0.68, 0.68, 0.95, 1.36, GLASS, (1, 0, 0)),
    "luna_trasera": (-1.45, -1.15, -0.68, 0.68, 0.95, 1.33, GLASS, (-1, 0, 0)),
    "techo": (-1.20, 0.65, -0.72, 0.72, 1.36, 1.44, BODY, (0, 0, 1)),
    "cristal_delantero_izquierdo": (0.00, 0.62, 0.70, 0.74, 1.00, 1.33, GLASS, (0, 1, 0)),
    "cristal_delantero_derecho": (0.00, 0.62, -0.74, -0.70, 1.00, 1.33, GLASS, (0, -1, 0)),
    "cristal_trasero_izquierdo": (-1.15, 0.00, 0.70, 0.74, 1.00, 1.33, GLASS, (0, 1, 0)),
    "cristal_trasero_derecho": (-1.15, 0.00, -0.74, -0.70, 1.00, 1.33, GLASS, (0, -1, 0)),
    "retrovisor_izquierdo": (0.72, 0.90, 0.90, 1.06, 0.95, 1.06, BODY, (0, 1, 0)),
    "retrovisor_derecho": (0.72, 0.90, -1.06, -0.90, 0.95, 1.06, BODY, (0, -1, 0)),
}
WHEEL_R, WHEEL_W, AXLE_X, TRACK_Y = 0.32, 0.22, 1.30, 0.80
WHEELS = {  # name: (x, y_centre, outward sign of y)
    "llanta_delantera_izquierda": (AXLE_X, TRACK_Y, 1), "llanta_delantera_derecha": (AXLE_X, -TRACK_Y, -1),
    "llanta_trasera_izquierda": (-AXLE_X, TRACK_Y, 1), "llanta_trasera_derecha": (-AXLE_X, -TRACK_Y, -1),
}


def _box(x0, x1, y0, y1, z0, z1):
    """24 vertices (flat normals) + 36 indices."""
    faces = [((1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
             ((-1, 0, 0), [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]),
             ((0, 1, 0), [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)]),
             ((0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
             ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
             ((0, 0, -1), [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)])]
    pos, nor, idx = [], [], []
    for n, quad in faces:
        b = len(pos)
        pos += quad
        nor += [n] * 4
        idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return np.array(pos, np.float32), np.array(nor, np.float32), np.array(idx, np.uint16)


def _cylinder_y(cx, cy, cz, r, w, n=24):
    """Cylinder along Y (a wheel): side + two caps, flat-ish normals."""
    pos, nor, idx = [], [], []
    y0, y1 = cy - w / 2, cy + w / 2
    for i in range(n):  # side
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = [(cx + r * math.cos(a), y, cz + r * math.sin(a)) for a in (a0, a1) for y in (y0, y1)]
        b = len(pos)
        pos += [p[0], p[2], p[3], p[1]]
        nor += [(math.cos(a0), 0, math.sin(a0)), (math.cos(a1), 0, math.sin(a1)),
                (math.cos(a1), 0, math.sin(a1)), (math.cos(a0), 0, math.sin(a0))]
        idx += [b, b + 2, b + 1, b, b + 3, b + 2]
    for y, s in ((y1, 1), (y0, -1)):  # caps
        c = len(pos)
        pos.append((cx, y, cz))
        nor.append((0, s, 0))
        for i in range(n):
            a = 2 * math.pi * i / n
            pos.append((cx + r * math.cos(a), y, cz + r * math.sin(a)))
            nor.append((0, s, 0))
        for i in range(n):
            j, k = c + 1 + i, c + 1 + (i + 1) % n
            idx += [c, k, j] if s > 0 else [c, j, k]
    return np.array(pos, np.float32), np.array(nor, np.float32), np.array(idx, np.uint16)


def meshes() -> list[tuple[str, tuple, tuple]]:
    """[(node name, material, (positions, normals, indices))] in model coordinates (Z up)."""
    out = [(name, b[6], _box(*b[:6])) for name, b in BOXES.items()]
    out += [(name, TYRE, _cylinder_y(x, y, WHEEL_R, WHEEL_R, WHEEL_W)) for name, (x, y, _) in WHEELS.items()]
    return out


# ---------------------------------------------------------------- GLB writer (glTF 2.0, no dependency)
def write_glb(path: Path, parts=None) -> int:
    parts = parts or meshes()
    mats, mat_index = [], {}
    blob, views, accessors, gl_meshes, nodes = bytearray(), [], [], [], []

    def add(arr: np.ndarray, target: int, comp: int, typ: str, minmax: bool = False) -> int:
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": arr.nbytes, "target": target})
        blob.extend(arr.tobytes())
        acc = {"bufferView": len(views) - 1, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if minmax:
            acc["min"], acc["max"] = arr.min(0).tolist(), arr.max(0).tolist()
        accessors.append(acc)
        return len(accessors) - 1

    for name, (mname, rgba), (pos, nor, idx) in parts:
        if mname not in mat_index:
            mat_index[mname] = len(mats)
            m = {"name": mname, "pbrMetallicRoughness": {"baseColorFactor": list(rgba), "metallicFactor": 0.1,
                                                         "roughnessFactor": 0.6}}
            if rgba[3] < 1:
                m["alphaMode"] = "BLEND"
            mats.append(m)
        p = add(pos, 34962, 5126, "VEC3", True)
        n = add(nor, 34962, 5126, "VEC3")
        i = add(idx, 34963, 5123, "SCALAR")
        gl_meshes.append({"name": name, "primitives": [{"attributes": {"POSITION": p, "NORMAL": n}, "indices": i,
                                                        "material": mat_index[mname]}]})
        nodes.append({"name": name, "mesh": len(gl_meshes) - 1})
    s = math.sqrt(0.5)
    nodes.append({"name": "coche", "children": list(range(len(nodes))), "rotation": [-s, 0, 0, s]})
    gltf = {"asset": {"version": "2.0", "generator": "rodi nivel5.modelo3d (T-154)"}, "scene": 0,
            "scenes": [{"nodes": [len(nodes) - 1]}], "nodes": nodes, "meshes": gl_meshes, "materials": mats,
            "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    while len(blob) % 4:
        blob.append(0)
    total = 12 + 8 + len(js) + 8 + len(blob)
    data = struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(js), 0x4E4F534A) + js + \
        struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return len(data)


# ---------------------------------------------------------------- damage → point on the car
def _canonical(pieza: Optional[str]) -> str:
    try:
        from nivel5.postproceso import canonical
        return canonical(pieza)
    except Exception:  # noqa: BLE001
        return (pieza or "otro").strip().lower().replace(" ", "_")


_SIDE_CENTRE = {"izquierda": ((0.0, 0.90, 0.60), (0, 1, 0)), "derecha": ((0.0, -0.90, 0.60), (0, -1, 0)),
                "delante": ((2.15, 0.0, 0.45), (1, 0, 0)), "detras": ((-2.15, 0.0, 0.45), (-1, 0, 0))}


def anchor(pieza: Optional[str], lado: Optional[str] = None) -> tuple[tuple, tuple]:
    """(xyz, normal) where a damage on `pieza` is pinned: centre of the part's outer face. Unknown part → centre of
    the side `lado` (or the roof)."""
    p = _canonical(pieza)
    if p in WHEELS:
        x, y, s = WHEELS[p]
        return (x, y + s * WHEEL_W / 2, WHEEL_R), (0, s, 0)
    if p in BOXES and BOXES[p][7]:
        x0, x1, y0, y1, z0, z1, _, n = BOXES[p]
        c = [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]
        for k, v in enumerate(n):
            if v:
                c[k] = (x1, y1, z1)[k] if v > 0 else (x0, y0, z0)[k]
        return tuple(round(v, 3) for v in c), n
    return _SIDE_CENTRE.get(lado or "", ((-0.25, 0.0, 1.44), (0, 0, 1)))


def _spread(xyz, normal, k: int) -> tuple:
    """k-th damage on the same part: shift 0.12 m along the face so pins do not overlap."""
    if not k:
        return xyz
    t = (0, 0, 1) if abs(normal[2]) < 0.5 else (1, 0, 0)
    t2 = (1, 0, 0) if abs(normal[0]) < 0.5 else (0, 1, 0)
    step = 0.12 * ((k + 1) // 2) * (1 if k % 2 else -1)
    axis = t2 if t == (0, 0, 1) and abs(normal[0]) < 0.5 else t
    return tuple(round(a + step * b, 3) for a, b in zip(xyz, axis))


def pins(danos: list[dict]) -> list[dict]:
    """Damages of a detectar() answer → pin records of the contract."""
    out, seen = [], {}
    for i, d in enumerate(danos or [], 1):
        p = _canonical(d.get("pieza"))
        xyz, normal = anchor(p, d.get("lado"))
        k = seen.get(p, 0)
        seen[p] = k + 1
        out.append({"id": d.get("id", i), "pieza": p, "lado": d.get("lado"), "tipo": d.get("tipo"),
                    "gravedad": d.get("gravedad"), "xyz": list(_spread(xyz, normal, k)), "normal": list(normal),
                    "frame": None, "t": d.get("timestamp_s"), "descripcion": d.get("descripcion") or d.get("zona") or ""})
    return out


# ---------------------------------------------------------------- thumbnails
def _thumb(d: dict, video: Optional[Path], dest: Path) -> Optional[str]:
    """320-px JPEG of the damage frame: the saved evidence frame, else the video at its timestamp. Never raises."""
    try:
        import cv2
        img = None
        fr = d.get("frame") or ""
        if fr:
            src = FRAMES_DIR / fr.split("frames/", 1)[-1]
            if src.is_file():
                img = cv2.imdecode(np.fromfile(str(src), np.uint8), cv2.IMREAD_COLOR)
        if img is None and video and video.is_file() and d.get("timestamp_s") is not None:
            cap = cv2.VideoCapture(str(video))
            cap.set(cv2.CAP_PROP_POS_MSEC, float(d["timestamp_s"]) * 1000)
            ok, img = cap.read()
            cap.release()
            img = img if ok else None
        if img is None:
            return None
        h, w = img.shape[:2]
        img = cv2.resize(img, (320, max(1, int(h * 320 / w))), interpolation=cv2.INTER_AREA)
        dest.parent.mkdir(parents=True, exist_ok=True)
        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ok:
            return None
        dest.write_bytes(buf.tobytes())
        return f"frames/{dest.name}"
    except Exception:  # noqa: BLE001
        return None


def build(video: str, deteccion: Optional[str] = None, video_path: Optional[str] = None,
          out_dir: Path = OUT_DIR) -> dict:
    """Builds <out_dir>/<video>/modelo.glb + pines.json (+ thumbnails). Returns the pines.json document."""
    name = Path(video).stem
    det_path = Path(deteccion) if deteccion else AUDIT_DIR / f"{name}_deteccion.json"
    det = json.loads(det_path.read_text(encoding="utf-8")) if det_path.is_file() else {"danos": []}
    vpath = Path(video_path) if video_path else ROOT / "data/rodi/nivel5" / f"{name}.mp4"
    folder = out_dir / name
    size = write_glb(folder / "modelo.glb")
    rec = pins(det.get("danos", []))
    for p, d in zip(rec, det.get("danos", [])):
        p["frame"] = _thumb(d, vpath, folder / "frames" / f"{p['id']:02d}.jpg")
    doc = {"video": f"{name}.mp4", "origen": "generico", "unidades": "m",
           "ejes": "+X front of the car, +Y car's left, +Z up; origin = centre of the wheelbase on the ground",
           "modelo": "modelo.glb", "modelo_bytes": size, "analisis": det.get("analisis"),
           "matricula": det.get("matricula"), "vehiculo": det.get("vehiculo"), "pines": rec}
    (folder / "pines.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return doc
