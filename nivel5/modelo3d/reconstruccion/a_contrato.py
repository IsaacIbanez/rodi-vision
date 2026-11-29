"""Track A (T-154): VGGT point cloud → the modelo3d contract (`modelo.glb` + `pines.json`, origen "reconstruccion").

    py -m nivel5.modelo3d.reconstruccion.a_contrato jordi [--deteccion out5.json] [--largo 4.2]

Input: data/cache/modelo3d/<video>/vggt.npz (written by vggt_cpu.py) and the cached detection
(data/rodi/nivel5/auditoria/<video>_deteccion.json, no LLM). Steps:
1. Up axis = normal of the plane through the camera centres (the phone goes round the car at ~constant height).
2. Car points = points inside the camera loop (horizontal radius < 0.8 × median camera radius), ground removed.
3. Long axis = PCA of the car points on the ground plane; FRONT = the end the camera was closest to while the
   detection reports front parts (bumper/bonnet/headlights), else the opposite of rear parts.
4. Scale: the reconstruction has no metric scale → car length normalised to `--largo` (default 4.2 m, written in
   pines.json as `escala: "normalizada"`). Origin = centre of the car's footprint on the ground; axes as in the
   contract (+X front, +Y car's left, +Z up).
5. Pin of each damage = the car point closest to the camera's viewing ray at the damage timestamp (nearest VGGT
   frame); its normal points back to the camera.
6. GLB = coloured points (glTF POINTS + COLOR_0), voxel-downsampled to ≤ `--max-puntos`.
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "data" / "cache" / "modelo3d"
OUT = ROOT / "data" / "rodi" / "nivel5" / "modelo3d"
AUDIT = ROOT / "data" / "rodi" / "nivel5" / "auditoria"
FRONT = ("parachoques_delantero", "capo", "faro_delantero", "parabrisas", "rejilla", "matricula_delantera")
REAR = ("parachoques_trasero", "maletero", "piloto_trasero", "luna_trasera")


def _centros(extr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Camera centres and viewing directions (world) from camera-from-world 3x4 matrices (OpenCV)."""
    R, t = extr[:, :, :3], extr[:, :, 3]
    c = -np.einsum("nji,nj->ni", R, t)
    d = R[:, 2, :]  # camera +Z (optical axis) in world coordinates
    return c, d / np.linalg.norm(d, axis=1, keepdims=True)


def _arriba(extr: np.ndarray) -> np.ndarray:
    """Image-up direction of every camera in world coordinates (OpenCV: image y points down → −row 1 of R)."""
    return -extr[:, 1, :3]


def alinear(xyz, cams, dirs, t_frames, danos, largo=4.2, arriba_img=None):
    """Returns (xyz_car, cams_car, dirs_car, mask_car, info) in the contract frame."""
    cc = cams.mean(0)
    _, _, vt = np.linalg.svd(cams - cc)
    up = vt[2]
    # sign of "up": the phone is held upright, so every camera's image-up (−Y of OpenCV) points to the sky. Much more
    # robust than "the car is below the phone" (sergi came out upside down with that rule).
    if arriba_img is not None and len(arriba_img):
        if float(np.mean(arriba_img, axis=0) @ up) < 0:
            up = -up
    elif np.median((xyz - cc) @ up) > 0:
        up = -up
    # horizontal basis
    a = vt[0] - (vt[0] @ up) * up
    a /= np.linalg.norm(a)
    b = np.cross(up, a)
    def h(p):
        return np.c_[(p - cc) @ a, (p - cc) @ b]
    r_cam = np.median(np.linalg.norm(h(cams), axis=1))
    centro_h = np.median(h(cams), axis=0)
    dentro = np.linalg.norm(h(xyz) - centro_h, axis=1) < 0.8 * r_cam
    alt = (xyz - cc) @ up
    suelo = np.percentile(alt[dentro], 3)
    techo = suelo + 0.65 * r_cam  # a car is ~1.5 m tall, the phone circles at ~3 m: cuts pillars and ceilings
    coche = dentro & (alt > suelo + 0.02 * r_cam) & (alt < techo)
    hc = h(xyz[coche]) - centro_h
    _, _, w = np.linalg.svd(hc - hc.mean(0), full_matrices=False)
    eje = w[0]  # long axis on the ground (2D)
    # front sign from the detection: camera position along the axis when front / rear parts were reported
    def lado_camara(partes):
        ts = [d.get("timestamp_s") for d in danos if any(str(d.get("pieza", "")).startswith(p) for p in partes)
              and d.get("timestamp_s") is not None]
        if not ts:
            return None
        idx = [int(np.argmin(np.abs(t_frames - t))) for t in ts]
        return float(np.median((h(cams[idx]) - centro_h) @ eje))
    f, r = lado_camara(FRONT), lado_camara(REAR)
    signo = 1.0
    if f is not None:
        signo = 1.0 if f > 0 else -1.0
    elif r is not None:
        signo = -1.0 if r > 0 else 1.0
    eje = eje * signo
    X = eje[0] * a + eje[1] * b
    Z = up
    Y = np.cross(Z, X)  # car's left
    M = np.stack([X, Y, Z])
    x_c = (xyz - cc) @ M.T
    lo, hi = np.percentile(x_c[coche], 2, axis=0), np.percentile(x_c[coche], 98, axis=0)
    escala = largo / max(hi[0] - lo[0], 1e-9)
    origen = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, suelo])
    def tr(p):
        return ((p - cc) @ M.T - origen) * escala
    info = {"frente_por": "frontal" if f is not None else ("trasera" if r is not None else "sin_datos"),
            "escala_m_por_unidad": float(escala), "largo_m": largo,
            "ancho_m": float((hi[1] - lo[1]) * escala), "alto_m": float((np.percentile(x_c[coche][:, 2], 98) - suelo) * escala)}
    return tr(xyz), tr(cams), dirs @ M.T, coche, info


def pines(xyz_car, cams, dirs, t_frames, danos, mask_car) -> list[dict]:
    out = []
    pts = xyz_car[mask_car]
    for i, d in enumerate(danos or [], 1):
        t = d.get("timestamp_s")
        if t is None or len(pts) == 0:
            continue
        k = int(np.argmin(np.abs(t_frames - float(t))))
        c, v = cams[k], dirs[k]
        rel = pts - c
        along = rel @ v
        perp = np.linalg.norm(rel - np.outer(along, v), axis=1)
        ok = along > 0
        if not ok.any():
            continue
        cand = np.where(ok)[0]
        cand = cand[np.argsort(perp[cand])[:50]]  # the 50 points closest to the viewing ray…
        j = int(cand[np.argmin(along[cand])])      # …and of those the first surface the camera sees
        p = pts[j]
        n = c - p
        n = n / (np.linalg.norm(n) or 1)
        out.append({"id": d.get("id", i), "pieza": d.get("pieza"), "lado": d.get("lado"), "tipo": d.get("tipo"),
                    "gravedad": d.get("gravedad"), "xyz": [round(float(x), 3) for x in p],
                    "normal": [round(float(x), 3) for x in n], "frame": None, "t": t,
                    "descripcion": d.get("descripcion") or d.get("zona") or ""})
    return out


def limpiar(xyz, conf, mask, conf_pct=40.0, vox_frac=1 / 120, min_vecinos=4):
    """Drops low-confidence points and isolated ones (voxels with < `min_vecinos` points) inside `mask`."""
    m = mask.copy()
    if conf is not None and m.any():
        m &= conf >= np.percentile(conf[m], conf_pct)
    if m.sum() < 10:
        return m
    p = xyz[m]
    vox = (np.percentile(p[:, 0], 98) - np.percentile(p[:, 0], 2)) * vox_frac
    key = np.floor(p / max(vox, 1e-9)).astype(np.int64)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    keep = cnt[inv.ravel()] >= min_vecinos
    idx = np.where(m)[0]
    m[idx[~keep]] = False
    return m


def _voxel(xyz, rgb, n_max):
    lo, hi = xyz.min(0), xyz.max(0)
    vox = max(float(np.max(hi - lo)) / 400, 1e-6)
    while True:
        key = np.floor((xyz - lo) / vox).astype(np.int64)
        _, idx = np.unique(key, axis=0, return_index=True)
        if len(idx) <= n_max:
            return xyz[idx], rgb[idx]
        vox *= 1.25


def simetria(xyz: np.ndarray, rgb: np.ndarray, vox: float) -> tuple[np.ndarray, np.ndarray]:
    """Option 1 (Nil, 02:30): a car is left-right symmetric about its mid-plane (Y ≈ 0 of the contract frame).
    Mirror every real point (x, y, z) → (x, 2·y0 − y, z) and keep only the mirrored points that land where the video
    saw NOTHING (no real point in their voxel or its neighbours). Colours are paled towards grey so the completion
    never looks like data."""
    if len(xyz) == 0:
        return xyz, rgb
    y0 = 0.0  # refine the mid-plane: median of the lateral extremes per slice of X (robust to a lopsided cloud)
    try:
        bins = np.digitize(xyz[:, 0], np.linspace(xyz[:, 0].min(), xyz[:, 0].max(), 12))
        mids = [(np.percentile(xyz[bins == b, 1], 95) + np.percentile(xyz[bins == b, 1], 5)) / 2
                for b in np.unique(bins) if (bins == b).sum() > 200]
        y0 = float(np.median(mids)) if mids else 0.0
    except Exception:  # noqa: BLE001
        pass
    real = set(map(tuple, np.floor(xyz / vox).astype(np.int64)))
    m = xyz.copy()
    m[:, 1] = 2 * y0 - m[:, 1]
    k = np.floor(m / vox).astype(np.int64)
    vecinos = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]
    libre = np.array([all((x + a, y + b, z + c) not in real for a, b, c in vecinos) for x, y, z in k])
    pale = (0.45 * rgb[libre] + 0.55 * 170).astype(np.uint8)
    return m[libre], pale


def carcasa(largo: float, ancho: float, alto: float):
    """Option 2 (Nil, 02:30): Track B's generic body (same contract frame, our own geometry) scaled to the measured
    car and made translucent, to sit under the real points so the silhouette is always complete."""
    from nivel5 import modelo3d as gen
    partes = gen.meshes()
    todo = np.vstack([q[2][0] for q in partes])
    lo, hi = todo.min(0), todo.max(0)
    sx = largo / (hi[0] - lo[0])
    sy = ancho / (2 * 0.9) if ancho > 0.5 else sx  # generic body width without the mirrors ≈ 1.8 m
    sz = sx  # a phone at ~1.5 m barely sees the roof: keep the generic proportions in height
    esc = np.array([sx, sy, sz], np.float32)
    out = []
    for nombre, (_mname, _rgba), (pos, nor, idx) in partes:
        p2 = (pos - np.array([(lo[0] + hi[0]) / 2, 0, 0], np.float32)) * esc
        n2 = nor / esc
        n2 = n2 / (np.linalg.norm(n2, axis=1, keepdims=True) + 1e-9)
        out.append((nombre, p2.astype(np.float32), n2.astype(np.float32), idx))
    return out


def write_glb_completo(path: Path, real, sim, shell) -> int:
    """One GLB: node `nube_real` (POINTS, colour), `nube_simetria` (POINTS, paled completion), `carcasa_*`
    (translucent reference body). Same root rotation as Track B (Z-up contract → glTF Y-up)."""
    blob, views, accessors, meshes, nodes = bytearray(), [], [], [], []

    def add(arr, target, comp, typ, normalized=False, minmax=False):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": arr.nbytes, "target": target})
        blob.extend(arr.tobytes())
        acc = {"bufferView": len(views) - 1, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if normalized:
            acc["normalized"] = True
        if minmax:
            acc["min"], acc["max"] = arr.min(0).tolist(), arr.max(0).tolist()
        accessors.append(acc)
        return len(accessors) - 1

    mats = [{"name": "puntos", "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1]},
             "extras": {"point_size_m": 0.02}},
            {"name": "puntos_simetria", "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1]},
             "extras": {"point_size_m": 0.02, "completado": "simetria"}},
            {"name": "carcasa_referencia", "alphaMode": "BLEND", "doubleSided": True,
             "pbrMetallicRoughness": {"baseColorFactor": [0.62, 0.66, 0.72, 0.22], "metallicFactor": 0.0,
                                      "roughnessFactor": 0.8}, "extras": {"completado": "carcasa_generica"}}]
    for nombre, (xyz, rgb), mat in (("nube_real", real, 0), ("nube_simetria", sim, 1)):
        if len(xyz) == 0:
            continue
        pa = add(np.ascontiguousarray(xyz, dtype="<f4"), 34962, 5126, "VEC3", minmax=True)
        ca = add(np.ascontiguousarray(np.c_[rgb.astype(np.uint8), np.full(len(rgb), 255, np.uint8)]), 34962, 5121,
                 "VEC4", normalized=True)
        meshes.append({"name": nombre, "primitives": [{"attributes": {"POSITION": pa, "COLOR_0": ca}, "mode": 0,
                                                      "material": mat}]})
        nodes.append({"name": nombre, "mesh": len(meshes) - 1})
    for nombre, pos, nor, idx in shell or []:
        pa = add(np.ascontiguousarray(pos, dtype="<f4"), 34962, 5126, "VEC3", minmax=True)
        na = add(np.ascontiguousarray(nor, dtype="<f4"), 34962, 5126, "VEC3")
        ia = add(np.ascontiguousarray(idx, dtype="<u2"), 34963, 5123, "SCALAR")
        meshes.append({"name": f"carcasa_{nombre}", "primitives": [{"attributes": {"POSITION": pa, "NORMAL": na},
                                                                    "indices": ia, "material": 2}]})
        nodes.append({"name": f"carcasa_{nombre}", "mesh": len(meshes) - 1})
    nodes.append({"name": "coche", "children": list(range(len(nodes))),
                  "rotation": [-math.sqrt(0.5), 0, 0, math.sqrt(0.5)]})
    gltf = {"asset": {"version": "2.0", "generator": "rodi nivel5.modelo3d.reconstruccion (T-154, VGGT)"},
            "scene": 0, "scenes": [{"nodes": [len(nodes) - 1]}], "nodes": nodes, "meshes": meshes,
            "materials": mats, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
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


def write_points_glb(path: Path, xyz: np.ndarray, rgb: np.ndarray) -> int:
    """glTF 2.0 binary with one POINTS primitive (POSITION + COLOR_0). Same root rotation as the generic model
    (Z-up contract → glTF Y-up)."""
    pos = xyz.astype("<f4")
    col = np.c_[rgb.astype(np.uint8), np.full(len(rgb), 255, np.uint8)]
    blob = bytearray(pos.tobytes())
    off_col = len(blob)
    blob.extend(col.tobytes())
    gltf = {"asset": {"version": "2.0", "generator": "rodi nivel5.modelo3d.reconstruccion (T-154, VGGT)"},
            "scene": 0, "scenes": [{"nodes": [1]}],
            "nodes": [{"name": "nube", "mesh": 0},
                      {"name": "coche", "children": [0], "rotation": [-math.sqrt(0.5), 0, 0, math.sqrt(0.5)]}],
            "meshes": [{"name": "nube", "primitives": [{"attributes": {"POSITION": 0, "COLOR_0": 1}, "mode": 0,
                                                       "material": 0}]}],
            "materials": [{"name": "puntos", "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1]},
                           "extras": {"point_size_m": 0.02}}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3",
                           "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
                          {"bufferView": 1, "componentType": 5121, "normalized": True, "count": len(col),
                           "type": "VEC4"}],
            "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": pos.nbytes, "target": 34962},
                            {"buffer": 0, "byteOffset": off_col, "byteLength": col.nbytes, "target": 34962}],
            "buffers": [{"byteLength": len(blob)}]}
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


def _metodo(video: str) -> str:
    st = json.loads((CACHE / video / "vggt.json").read_text(encoding="utf-8")) if (CACHE / video / "vggt.json").is_file() else {}
    ck = st.get("checkpoint", "facebook/VGGT-1B-Commercial")
    lic = "VGGT licence, commercial use allowed" if ck.endswith("Commercial") else "CC-BY-NC, hackathon demo only"
    return f"VGGT ({ck}, {lic}) on {st.get('frames', '?')} frames, {st.get('dispositivo', 'cpu')}"


def build(video: str, deteccion: str | None = None, largo: float = 4.2, max_puntos: int = 150_000,
          out_dir: Path = OUT, conf_pct: float = 10.0, completar: bool = True, con_simetria: bool = False) -> dict:
    z = np.load(CACHE / video / "vggt.npz")
    det_path = Path(deteccion) if deteccion else AUDIT / f"{video}_deteccion.json"
    det = json.loads(det_path.read_text(encoding="utf-8")) if det_path.is_file() else {"danos": []}
    danos = det.get("danos", [])
    cams, dirs = _centros(z["extr"])
    xyz, cams_c, dirs_c, coche, info = alinear(z["xyz"], cams, dirs, z["t"], danos, largo, _arriba(z["extr"]))
    coche = limpiar(xyz, z["conf"] if "conf" in z.files else None, coche, conf_pct)
    rec = pines(xyz, cams_c, dirs_c, z["t"], danos, coche)
    # thumbnails: reuse Track B's helper (same contract, same folder layout)
    from nivel5 import modelo3d as gen
    folder = out_dir / video
    vpath = ROOT / "data" / "rodi" / "nivel5" / f"{video}.mp4"
    if not vpath.is_file():  # our own videos (T-196: data/propio/nivel5/xsara_entrada.mp4)
        vpath = ROOT / "data" / "propio" / "nivel5" / f"{video}.mp4"
    by_id = {d.get("id"): d for d in danos}
    for p in rec:
        p["frame"] = gen._thumb(by_id.get(p["id"], {}), vpath, folder / "frames" / f"{p['id']:02d}.jpg")
    from nivel5.modelo3d.reconstruccion.vggt_cpu import _ply, _vistas
    _ply(CACHE / video / "coche.ply", xyz[coche].astype(np.float32), z["rgb"][coche])
    _vistas(xyz[coche], z["rgb"][coche], cams_c, CACHE / video / "coche_vistas.png")
    pts, cols = _voxel(xyz[coche], z["rgb"][coche], max_puntos)
    vox = info["largo_m"] / 140  # ≈ 3 cm cells to decide where the video saw nothing
    # Symmetry fill is OFF by default (Nil, 04:00: "it does not work well"); reference body stays on.
    sim_xyz, sim_rgb = simetria(pts, cols, vox) if (completar and con_simetria) else         (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.uint8))
    shell = carcasa(info["largo_m"], info["ancho_m"], info["alto_m"]) if completar else None
    size = write_glb_completo(folder / "reconstruccion.glb", (pts, cols), (sim_xyz, sim_rgb), shell)
    _ply(folder / "reconstruccion.ply", np.vstack([pts, sim_xyz]).astype(np.float32),
         np.vstack([cols, sim_rgb]).astype(np.uint8))  # real + paled symmetric points, for visor_nube.html
    doc = {"video": f"{video}.mp4", "origen": "reconstruccion", "unidades": "m", "escala": "normalizada",
           "ejes": "+X front of the car, +Y car's left, +Z up; origin = centre of the car's footprint on the ground",
           "modelo": "reconstruccion.glb", "modelo_bytes": size, "puntos": int(len(pts)),
           "completado": {"simetria_puntos": int(len(sim_xyz)), "carcasa_generica": bool(shell),
                          "nota": "GLB nodes: nube_real = seen in the video; nube_simetria = mirrored to fill what "
                                  "the video did not see (paled); carcasa_* = generic reference body, translucent. "
                                  "Damages are pinned on real points only."},
           "metodo": _metodo(video), "alineacion": info,
           "analisis": det.get("analisis"), "matricula": det.get("matricula"), "vehiculo": det.get("vehiculo"),
           "pines": rec}
    (folder / "pines_reconstruccion.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nivel5.modelo3d.reconstruccion.a_contrato")
    ap.add_argument("video")
    ap.add_argument("--deteccion")
    ap.add_argument("--largo", type=float, default=4.2)
    ap.add_argument("--max-puntos", type=int, default=150_000)
    ap.add_argument("--sin-completar", action="store_true", help="no reference body (and no symmetry)")
    ap.add_argument("--simetria", action="store_true", help="also mirror-fill what the video did not see (off: looked wrong)")
    ap.add_argument("--conf", type=float, default=10.0, help="drop the lowest N %% confidence of the car points")
    a = ap.parse_args(argv)
    doc = build(a.video, a.deteccion, a.largo, a.max_puntos, conf_pct=a.conf, completar=not a.sin_completar, con_simetria=a.simetria)
    print(json.dumps({k: v for k, v in doc.items() if k != "pines"}, ensure_ascii=False))
    print(len(doc["pines"]), "pins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
