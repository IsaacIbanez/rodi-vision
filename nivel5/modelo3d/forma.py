"""T-175 · Semi-abstract car SHAPE fitted to a real VGGT reconstruction (Didac's request).

The VGGT clouds (reconstruccion.ply, Track A) show the car but are noisy, partial and sometimes tilted. This module
keeps only what they say about the SHAPE and rebuilds a clean, closed, semi-abstract body:

1. Re-align the cloud (PCA: longest axis = length, the remaining axis closest to +Z = up), ground at z = 0.
2. Slice it along its length and take, per slice, robust percentiles: roof/bonnet/boot height and half width
   (|y|, so both sides count: the hidden side is completed by symmetry). Smooth the two profiles.
3. Scale to the real dimensions of the model read from the video (`vehiculo`, e.g. "BMW X1"; table below,
   fallback = plausible clip of the cloud's own size) and colour it with the colour in that string.
4. Loft a closed mesh: one rounded cross-section per slice (narrower above the belt line = cabin), a darker glass
   band in the cabin, four wheels; pins re-anchored on the new surface by part (nivel5.modelo3d.anchor).

Output, same contract as Track B (nivel5/modelo3d/README.md: Z-up model, GLB root rotated −90° about X):
    data/rodi/nivel5/modelo3d/<video>/forma/modelo.glb + pines.json      (frames → ../frames/NN.jpg)
View: py -m http.server 8766 → /nivel5/modelo3d/visor.html?base=/data/rodi/nivel5/modelo3d/<video>/forma/
Run:  py -m nivel5.modelo3d.forma jordi sergi elisenda bea angel        (numpy only, no LLM, < 1 s per car)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from nivel5.modelo3d import BODY, GLASS, TYRE, _canonical, anchor, write_glb, _cylinder_y

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "rodi" / "nivel5" / "modelo3d"
N_SLICES, N_RING = 56, 40

# Real exterior dimensions (length, width without mirrors, height) in m, by model name found in `vehiculo`.
DIMENSIONES = [("x1", (4.45, 1.82, 1.60)), ("c-hr", (4.36, 1.80, 1.55)), ("chr", (4.36, 1.80, 1.55)),
               ("corolla", (4.65, 1.79, 1.46)), ("megane", (4.13, 1.70, 1.42)), ("mégane", (4.13, 1.70, 1.42)),
               ("clio", (4.05, 1.73, 1.44))]
COLORES = {"blanco": (0.93, 0.93, 0.92), "azul": (0.16, 0.30, 0.60), "gris": (0.52, 0.53, 0.55),
           "negro": (0.11, 0.11, 0.12), "rojo": (0.70, 0.12, 0.10), "plata": (0.76, 0.77, 0.79),
           "verde": (0.18, 0.42, 0.25), "amarillo": (0.90, 0.75, 0.15), "naranja": (0.90, 0.45, 0.12)}


# ---------------------------------------------------------------- input
def leer_ply(path: Path) -> tuple[np.ndarray, np.ndarray]:
    b = path.read_bytes()
    h = b.find(b"end_header\n") + len(b"end_header\n")
    a = np.frombuffer(b[h:], dtype=np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
                                             ("r", "u1"), ("g", "u1"), ("b", "u1")]))
    return np.stack([a["x"], a["y"], a["z"]], 1).astype(np.float64), np.stack([a["r"], a["g"], a["b"]], 1)


def alinear(xyz: np.ndarray) -> np.ndarray:
    """PCA frame: e1 = length (sign kept towards the old +X = front), up = remaining axis closest to old +Z."""
    c = np.median(xyz, 0)
    sub = xyz[:: max(1, len(xyz) // 40000)] - c
    _, vecs = np.linalg.eigh(np.cov(sub.T))
    vecs = vecs[:, ::-1]                       # largest variance first
    e1 = vecs[:, 0] * (1 if vecs[0, 0] >= 0 else -1)
    rest = [vecs[:, 1], vecs[:, 2]]
    up = max(rest, key=lambda v: abs(v[2]))
    up = up * (1 if up[2] >= 0 else -1)
    up = up - e1 * (up @ e1)
    up /= np.linalg.norm(up)
    e2 = np.cross(up, e1)                      # +Y = car's left
    p = (xyz - c) @ np.stack([e1, e2, up], 1)
    p[:, 2] -= np.percentile(p[:, 2], 1.0)     # ground
    p[:, 1] -= np.median(p[:, 1])
    return p


def dimensiones(vehiculo: str, p: np.ndarray) -> tuple[float, float, float, str]:
    v = (vehiculo or "").lower()
    for clave, dims in DIMENSIONES:
        if clave in v:
            return (*dims, "ficha del modelo")
    lx = np.percentile(p[:, 0], 98) - np.percentile(p[:, 0], 2)
    k = 4.2 / max(lx, 1e-6)
    w = float(np.clip(2 * np.percentile(np.abs(p[:, 1]), 92) * k, 1.65, 1.95))
    h = float(np.clip(np.percentile(p[:, 2], 97) * k, 1.35, 1.80))
    return 4.2, w, h, "nube (recortada a medidas plausibles)"


def color(vehiculo: str, rgb: np.ndarray, p: np.ndarray) -> tuple[float, float, float]:
    v = (vehiculo or "").lower()
    for nombre, c in COLORES.items():
        if nombre in v:
            return c
    z = p[:, 2] / max(p[:, 2].max(), 1e-6)
    sel = rgb[(z > 0.35) & (z < 0.6)]
    return tuple((np.median(sel, 0) / 255).round(3)) if len(sel) else (0.6, 0.6, 0.62)


# ---------------------------------------------------------------- profiles
def _suavizar(v: np.ndarray, k: int = 5) -> np.ndarray:
    n = len(v)
    med = np.array([np.median(v[max(0, i - k // 2): i + k // 2 + 1]) for i in range(n)])
    ker = np.array([1, 2, 3, 2, 1], float)
    ker /= ker.sum()
    pad = np.pad(med, 2, mode="edge")
    return np.convolve(pad, ker, mode="valid")


def perfiles(p: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """x in [-0.5, 0.5] (fraction of the length), top height and half width normalised to 1."""
    x0, x1 = np.percentile(p[:, 0], [2, 98])
    xs = np.linspace(-0.5, 0.5, N_SLICES)
    u = (p[:, 0] - x0) / (x1 - x0) - 0.5
    top, half = np.full(N_SLICES, np.nan), np.full(N_SLICES, np.nan)
    paso = 1.0 / (N_SLICES - 1)
    for i, x in enumerate(xs):
        m = np.abs(u - x) <= paso * 0.9
        if m.sum() < 60:
            continue
        top[i] = np.percentile(p[m, 2], 93)
        half[i] = np.percentile(np.abs(p[m, 1]), 90)
    for arr in (top, half):  # fill gaps by interpolation, ends by the nearest value
        ok = ~np.isnan(arr)
        if ok.sum() < 3:
            arr[:] = 1.0
        else:
            arr[~ok] = np.interp(xs[~ok], xs[ok], arr[ok])
    top = _suavizar(top) / max(np.percentile(top, 95), 1e-6)
    half = _suavizar(half) / max(np.percentile(half, 90), 1e-6)
    top = np.clip(top, 0.42, 1.0)
    half = np.ones_like(half)  # width: the clouds are too noisy for it; a car's width is ~constant
    # plan view: round the corners of the bumpers
    e = np.abs(xs) / 0.5
    half = half * np.where(e > 0.9, np.sqrt(np.clip(1 - ((e - 0.9) / 0.1) ** 2, 0.0, 1.0)) * 0.25 + 0.75, 1.0)
    # bumpers are lower than the bonnet/boot line: drop the last 3 % a little
    top = top * np.where(e > 0.97, 0.9, 1.0)
    return xs, top, half


# ---------------------------------------------------------------- car-profile prior (fitted, per car)
def perfil_coche(xs: np.ndarray, a: tuple) -> np.ndarray:
    """Side profile of a car (rear x=-0.5 → front x=+0.5), roof = 1: boot hb_t, rear window xr0→xr1,
    roof xr1→xw0, windscreen xw0→xw1, bonnet hb_f, both ends rounded down a little."""
    ht, xb, xr, xw, xf, hf = a
    y = np.interp(xs, [-0.5, xb, xr, xw, xf, 0.5], [ht * 0.93, ht, 1.0, 1.0, hf, hf * 0.92])
    return y


def ajustar_perfil(xs: np.ndarray, datos: np.ndarray) -> tuple[tuple, float]:
    """Grid search of the 6 profile parameters against the measured top profile (L1, robust to noise)."""
    import itertools
    best, best_c = None, 1e9
    HT, XB, XR, XW, XF, HF = (np.linspace(0.50, 0.95, 7), np.linspace(-0.46, -0.20, 6), np.linspace(-0.34, -0.02, 7),
                              np.linspace(-0.05, 0.25, 7), np.linspace(0.10, 0.36, 7), np.linspace(0.50, 0.78, 6))
    for xb, xr, xw, xf in itertools.product(XB, XR, XW, XF):
        if not (xb < xr - 0.05 and xr < xw - 0.15 and xw < xf - 0.06):
            continue
        for ht, hf in itertools.product(HT, HF):
            c = np.abs(perfil_coche(xs, (ht, xb, xr, xw, xf, hf)) - datos).mean()
            if c < best_c:
                best, best_c = (ht, xb, xr, xw, xf, hf), c
    return best, best_c


# ---------------------------------------------------------------- mesh
def _normales(pos: np.ndarray, idx: np.ndarray) -> np.ndarray:
    n = np.zeros_like(pos)
    t = idx.reshape(-1, 3)
    fn = np.cross(pos[t[:, 1]] - pos[t[:, 0]], pos[t[:, 2]] - pos[t[:, 0]])
    for k in range(3):
        np.add.at(n, t[:, k], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return n.astype(np.float32)


NL, NU = 9, 9  # ring points per side: bottom → belt line, belt line → roof (the belt line is always a vertex)


def cuerpo(xs, top, half, L, W, H, params):
    """Lofted closed body. Each cross-section is a superellipse (|y|^4 + |z|^4 = 1 in its box), narrower above
    the belt line in the cabin; its vertices are placed so that the belt line is a vertex of every section, so the
    glass bands (side windows, windscreen, rear window) come out as clean strips."""
    z0 = 0.20 if H > 1.52 else 0.16            # underbody clearance
    ht, xb, xr, xw, xf, hf = params
    belt = max(min(hf, ht) * H, z0 + 0.45 * (H - z0))  # belt line ≈ bonnet height
    n_ring = 2 * (NL + NU)
    pos, rows, zts = [], [], []
    for x, t, h in zip(xs, top, half):
        zt, hw = max(z0 + 0.25, t * H), h * W / 2
        cabina = zt > belt + 0.12
        zc, hz = (z0 + zt) / 2, (zt - z0) / 2
        vb = float(np.clip((min(belt, zt - 0.03) - zc) / hz, -0.95, 0.95))
        tb = math.asin(math.copysign(vb * vb, vb))  # angle of the belt line (z = zc + hz*sign(s)*|s|^0.5)
        thetas = list(np.linspace(-math.pi / 2, tb, NL, endpoint=False)) + list(np.linspace(tb, math.pi / 2, NU, endpoint=False))
        lado = []
        for a in thetas:  # right side (y < 0) from the bottom centre up to just below the roof centre
            cy, sz = math.cos(a), math.sin(a)
            z = zc + hz * math.copysign(abs(sz) ** 0.5, sz)
            k = 1.0 - 0.24 * min(1.0, (z - belt) / max(zt - belt, 1e-6)) if cabina and z > belt else 1.0
            lado.append((-hw * abs(cy) ** 0.5 * k, z))
        # ring: right side going up (incl. bottom centre), roof centre, left side going down
        ring = lado + [(0.0, zt)] + [(-y, z) for y, z in reversed(lado[1:])]
        rows.append(len(pos))
        zts.append(zt)
        pos += [(x * L, y, z) for y, z in ring]
    n_ring = len(ring)
    pos = np.array(pos, np.float32)
    up0, up1 = NL, NL + NU          # indices of the upper part on the right side (belt → roof centre)
    body, glass = [], []
    for i in range(N_SLICES - 1):
        a0, a1 = rows[i], rows[i + 1]
        xc = (xs[i] + xs[i + 1]) / 2
        cab = min(zts[i], zts[i + 1]) > belt + 0.12
        for j in range(n_ring):
            j1 = (j + 1) % n_ring
            q = [a0 + j, a1 + j, a1 + j1, a0 + j1]
            jr = j if j <= up1 else n_ring - j - 1   # mirror the left side onto the right-side index
            arriba = up0 <= jr < up1
            techo = jr >= up1 - 3                   # last 3 bands below the roof centre = roof edge / roof
            vidrio = False
            if cab and arriba:
                if xw <= xc <= xf or xb <= xc <= xr:
                    vidrio = True                   # windscreen / rear window: the whole upper part
                elif xb < xc < xf and not techo and jr >= up0 + 1:
                    vidrio = True                   # side windows: strip under the roof edge
            tri = [q[0], q[1], q[2], q[0], q[2], q[3]]   # outward winding (ring goes right side up, left down)
            (glass if vidrio else body).extend(tri)
    for r, signo in ((rows[0], -1), (rows[-1], 1)):  # end caps (fan)
        c = len(pos)
        centro = pos[r: r + n_ring].mean(0)
        pos = np.vstack([pos, centro[None]])
        for j in range(n_ring):
            j1 = (j + 1) % n_ring
            body.extend([c, r + j1, r + j] if signo > 0 else [c, r + j, r + j1])
    return pos, np.array(body, np.uint16), np.array(glass, np.uint16), z0, belt


def superficie_y(xs, top, half, L, W, H, z0, belt, x, z) -> float:
    """Half width of the body at (x, z): used to put pins on the skin."""
    i = int(np.clip(np.searchsorted(xs * L, x), 0, N_SLICES - 1))
    zt, hw = max(z0 + 0.25, top[i] * H), half[i] * W / 2
    zc, hz = (z0 + zt) / 2, (zt - z0) / 2
    v = np.clip((z - zc) / max(hz, 1e-6), -1, 1)
    yy = (1 - abs(v) ** 4) ** 0.25  # inverse of the superellipse with exponent 0.5 on cos/sin (|y|^4 + |z|^4 = 1)
    k = 1.0 - 0.24 * min(1.0, max(0.0, (z - belt) / max(zt - belt, 1e-6))) if zt > belt + 0.12 else 1.0
    return float(hw * yy * k)


# ---------------------------------------------------------------- pins
GEN_L, GEN_H = 4.2, 1.44  # size of Track B's generic body (nivel5/modelo3d BOXES)


def pines_forma(pines: list[dict], xs, top, half, L, W, H, z0, belt) -> list[dict]:
    out = []
    for pn in pines:
        (gx, gy, gz), n = anchor(_canonical(pn.get("pieza")), pn.get("lado"))
        x = gx * L / GEN_L
        if n[2] > 0.5:                                    # roof / bonnet / boot: on top
            i = int(np.clip(np.searchsorted(xs * L, x), 0, N_SLICES - 1))
            y, z = gy * W / 1.8, max(z0 + 0.25, top[i] * H) + 0.01
        elif abs(n[0]) > 0.5:                             # bumpers / lights: at the end of the car
            x = math.copysign(L / 2 + 0.01, n[0])
            z = min(gz * H / GEN_H, 0.55 * H)
            y = gy * W / 1.8
        else:                                             # sides and wheels
            z = min(gz * H / GEN_H, belt + 0.25)
            y = math.copysign(superficie_y(xs, top, half, L, W, H, z0, belt, x, z) + 0.01, gy or (1 if n[1] > 0 else -1))
        q = dict(pn)
        q["xyz"] = [round(float(x), 3), round(float(y), 3), round(float(z), 3)]
        q["normal"] = list(n)
        if q.get("frame") and not str(q["frame"]).startswith("../"):
            q["frame"] = "../" + q["frame"]
        q.pop("xyz_camara", None)
        q.pop("ajuste", None)
        out.append(q)
    return out


# ---------------------------------------------------------------- build
def build(video: str) -> dict:
    carpeta = DATA / video
    ply = carpeta / "reconstruccion.ply"
    meta = json.loads((carpeta / "pines_reconstruccion.json").read_text(encoding="utf-8"))
    xyz, rgb = leer_ply(ply)
    p = alinear(xyz)
    L, W, H, fuente = dimensiones(meta.get("vehiculo", ""), p)
    xs, datos, half = perfiles(p)
    params, coste = ajustar_perfil(xs, datos)
    if meta.get("alineacion", {}).get("frente_por") in (None, "sin_datos"):
        # front unknown: the bonnet is the lower end → mirror if the mirrored fit is better
        params_m, coste_m = ajustar_perfil(xs, datos[::-1])
        if coste_m < coste - 0.005:
            params, coste = params_m, coste_m
    top = perfil_coche(xs, params)
    pos, body_idx, glass_idx, z0, belt = cuerpo(xs, top, half, L, W, H, params)
    col = color(meta.get("vehiculo", ""), rgb, p)
    partes = [("carroceria", ("carroceria", (*col, 1.0)), (pos, _normales(pos, body_idx), body_idx))]
    if len(glass_idx):
        partes.append(("cristales", GLASS, (pos, _normales(pos, glass_idx), glass_idx)))
    r = 0.35 if H > 1.52 else 0.31
    eje_d, eje_t = L / 2 - 0.22 * L, -L / 2 + 0.23 * L
    for nombre, x, s in (("llanta_delantera_izquierda", eje_d, 1), ("llanta_delantera_derecha", eje_d, -1),
                         ("llanta_trasera_izquierda", eje_t, 1), ("llanta_trasera_derecha", eje_t, -1)):
        partes.append((nombre, TYRE, _cylinder_y(x, s * (W / 2 - 0.10), r, r, 0.22)))
    out = carpeta / "forma"
    n_bytes = write_glb(out / "modelo.glb", partes)
    doc = {k: meta.get(k) for k in ("video", "analisis", "matricula", "vehiculo")}
    doc.update({"origen": "forma", "unidades": "m", "modelo": "modelo.glb", "modelo_bytes": n_bytes,
                "ejes": "+X front of the car, +Y car's left, +Z up; origin = centre of the car's footprint on the ground",
                "metodo": "T-175: semi-abstract body fitted to the VGGT point cloud (height and width profiles per "
                          "slice, symmetry-completed), real dimensions of the model, not a scan",
                "dimensiones_m": {"largo": L, "ancho": W, "alto": H, "fuente": fuente},
                "perfil": dict(zip(("maletero", "fin_luna_trasera", "inicio_techo", "fin_techo", "fin_parabrisas",
                                    "capo"), [round(float(v), 3) for v in params])),
                "pines": pines_forma(meta.get("pines", []), xs, top, half, L, W, H, z0, belt)})
    (out / "pines.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"video": video, "kb": round(n_bytes / 1024), "pines": len(doc["pines"]), "dims": (L, W, H), "fuente": fuente,
            "perfil": [round(float(v), 2) for v in params], "ajuste_l1": round(float(coste), 3)}


def main(argv: list[str] | None = None) -> int:
    for v in (argv if argv is not None else sys.argv[1:]) or ["jordi", "sergi", "elisenda", "bea", "angel"]:
        print(build(v))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
