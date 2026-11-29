"""T-169: put the damage pins of a REAL reconstruction on the right part and side.

Track A places each pin where the camera was looking at the damage's second (`pines_reconstruccion.json`). QA on
jordi showed that this follows the camera, not the part: pins of two damages seen in the same frame share one
point (4 pairs), two land on the wrong side (front-left headlight, rear-left wing) and roof/wheel pins sit at door
height. The rule here is the one of the generic body (Track B): the part decides the place.

For each pin: generic anchor of its part (nivel5.modelo3d.anchor), scaled to the reconstructed car's length /
width / height, then snapped to the cloud surface — the most outward point (along the part's normal) among the
cloud points within 0.30 m of the scaled anchor (nearest point if none). Several damages on one part are spread
along the face. The camera point is kept as `xyz_camara`.

    py -3 -m nivel5.modelo3d.pines_reales jordi        # rewrites data/rodi/nivel5/modelo3d/jordi/pines_reconstruccion.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from nivel5.modelo3d import OUT_DIR, _spread, anchor

GEN_L, GEN_W, GEN_H = 4.30, 1.80, 1.44   # generic body of Track B (metres)
RADIO = 0.30


def leer_ply(path: Path) -> np.ndarray:
    """xyz (N×3 float32) of a binary little-endian PLY with x, y, z float + optional uchar colours."""
    data = path.read_bytes()
    fin = data.index(b"end_header") + len(b"end_header")
    fin += 2 if data[fin:fin + 2] == b"\r\n" else 1
    head = data[:fin].decode("ascii", "replace").splitlines()
    n = next(int(x.split()[2]) for x in head if x.startswith("element vertex"))
    props = [x.split()[1:] for x in head if x.startswith("property")]
    dt = np.dtype([(name, {"float": "<f4", "double": "<f8", "uchar": "u1", "uint8": "u1"}[typ]) for typ, name in props])
    v = np.frombuffer(data, dtype=dt, count=n, offset=fin)
    return np.stack([v["x"], v["y"], v["z"]], axis=1).astype(np.float32)


def lateral(pieza: str) -> int:
    return 1 if "izquierd" in pieza else -1 if "derech" in pieza else 0


def rango_x(pieza: str, largo: float) -> tuple[float, float]:
    """Expected x range of a part on the reconstructed car (generic box scaled, ±0.15 m)."""
    from nivel5.modelo3d import BOXES, WHEELS, WHEEL_R
    k = largo / GEN_L
    if pieza in WHEELS:
        x = WHEELS[pieza][0] * k
        return x - WHEEL_R - 0.15, x + WHEEL_R + 0.15
    if pieza in BOXES:
        return BOXES[pieza][0] * k - 0.15, BOXES[pieza][1] * k + 0.15
    return -largo, largo


def ajustar(doc: dict, puntos: np.ndarray) -> dict:
    al = doc.get("alineacion") or {}
    largo, ancho, alto = al.get("largo_m", GEN_L), al.get("ancho_m", GEN_W), al.get("alto_m", GEN_H)
    k = np.array([largo / GEN_L, ancho / GEN_W, alto / GEN_H], np.float32)
    vistos: dict[str, int] = {}
    for p in doc.get("pines", []):
        base, normal = anchor(p.get("pieza"), p.get("lado"))
        n = np.array(normal, np.float32)
        objetivo = np.array(base, np.float32) * k
        cand = puntos
        s = lateral(p.get("pieza") or "")
        if s:
            cand = cand[cand[:, 1] * s > 0]   # never snap across to the other side of the car
        if len(cand) == 0:
            cand = puntos
        d = np.linalg.norm(cand - objetivo, axis=1)
        cerca, dc = cand[d < RADIO], d[d < RADIO]
        if len(cerca):
            fuera = cerca @ n
            capa = fuera >= fuera.max() - 0.08            # outer skin of the cloud around the anchor
            sitio = cerca[capa][np.argmin(dc[capa])]       # … and on it, the point closest to the anchor
        else:
            sitio = cand[np.argmin(d)]
        kk = vistos[p.get("pieza") or ""] = vistos.get(p.get("pieza") or "", -1) + 1
        p.setdefault("xyz_camara", p.get("xyz"))
        p["xyz"] = list(_spread(tuple(round(float(v), 3) for v in sitio), tuple(normal), kk))
        p["normal"] = list(normal)
        p["ajuste"] = "pieza"
    doc["pines_ajuste"] = "T-169: part anchor scaled to the reconstruction, snapped to the cloud (xyz_camara = old)"
    return doc


def qa(doc: dict, campo: str = "xyz") -> list[dict]:
    """Per pin: is it on the side of its part and in its front/middle/rear sector?"""
    largo = (doc.get("alineacion") or {}).get("largo_m", GEN_L)
    filas = []
    for p in doc.get("pines", []):
        xyz = p.get(campo) or p["xyz"]
        s = lateral(p["pieza"])
        x0, x1 = rango_x(p["pieza"], largo)
        filas.append({"id": p["id"], "pieza": p["pieza"], "lado_ok": s == 0 or xyz[1] * s > 0,
                      "sector_ok": x0 <= xyz[0] <= x1, "xyz": xyz})
    return filas


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    video = argv[0] if argv else "jordi"
    carpeta = OUT_DIR / video
    doc = json.loads((carpeta / "pines_reconstruccion.json").read_text(encoding="utf-8"))
    antes = qa(doc, "xyz_camara" if all("xyz_camara" in p for p in doc["pines"]) else "xyz")
    doc = ajustar(doc, leer_ply(carpeta / "reconstruccion.ply"))
    despues = qa(doc)
    (carpeta / "pines_reconstruccion.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = lambda f: sum(r["lado_ok"] and r["sector_ok"] for r in f)   # noqa: E731
    print(f"{video}: pins on their part's side+sector {ok(antes)}/{len(antes)} → {ok(despues)}/{len(despues)}")
    for a, b in zip(antes, despues):
        print(f"  {a['id']:>2} {a['pieza']:28} before side={'ok' if a['lado_ok'] else 'NO'} sector={'ok' if a['sector_ok'] else 'NO'}"
              f" → after side={'ok' if b['lado_ok'] else 'NO'} sector={'ok' if b['sector_ok'] else 'NO'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
