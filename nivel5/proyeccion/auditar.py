"""T-206 · per-pin audit: part, side from the part name, side from the detection (`lado`), side of the camera at the
damage time (VGGT pose: which side of the car the phone was on) and side of the projected pin — they must agree.

    py -m nivel5.proyeccion.auditar            (5 Rodi cars + xsara)
"""
import json
import sys

from nivel5.proyeccion import FRONT, OUT, REAR, ROOT, pose_en

PROPIO = ROOT / "data" / "propio" / "nivel5"


def lado_nombre(pieza: str) -> str | None:
    if "izquierd" in pieza:
        return "izquierda"
    if "derech" in pieza:
        return "derecha"
    if any(pieza.startswith(f) for f in FRONT):
        return "delante"
    if any(pieza.startswith(r) for r in REAR):
        return "detras"
    return None


def lado_punto(p, largo: float = 4.2, margen: float = 0.15) -> set[str]:
    """Sides a point of the contract frame is on (a corner is on two). Cameras use a 1 m margin: a phone in front
    of the car, slightly to one side, sees both headlights."""
    x, y = p[0], p[1]
    s = set()
    if y > margen:
        s.add("izquierda")
    if y < -margen:
        s.add("derecha")
    if x > 0.3 * largo:
        s.add("delante")
    if x < -0.3 * largo:
        s.add("detras")
    return s


def auditar(doc: dict) -> list[dict]:
    cams = doc.get("camaras") or []
    filas = []
    for d in doc.get("danos", []):
        pieza = str(d.get("pieza") or "")
        nombre, det = lado_nombre(pieza), d.get("lado")
        cam = None
        if cams and d.get("t") is not None:
            c, _, _ = pose_en(cams, float(d["t"]))
            cam = lado_punto(c, margen=1.0)  # the camera stands on the side it films
        pin = lado_punto(d["xyz"]) if d.get("xyz") else set()
        problemas = []
        if nombre and det and nombre != det and not (nombre in ("delante", "detras") and det in ("izquierda", "derecha")):
            problemas.append(f"name {nombre} vs detection {det}")
        if nombre in ("izquierda", "derecha") and pin and nombre not in pin:
            problemas.append(f"pin on {'/'.join(sorted(pin))}, part says {nombre}")
        if nombre in ("izquierda", "derecha") and cam and ({"izquierda", "derecha"} & cam) and nombre not in cam:
            problemas.append(f"camera on {'/'.join(sorted(cam))} at t={d.get('t')}, part says {nombre}")
        filas.append({"id": d.get("id"), "pieza": pieza, "lado_det": det, "lado_nombre": nombre,
                      "camara": sorted(cam or []), "pin": sorted(pin), "problemas": problemas})
    return filas


def main() -> int:
    docs = [(p.stem, p) for p in sorted(OUT.glob("*.json")) if not p.stem.endswith("_deteccion")]
    docs += [(p.stem, p) for p in sorted((PROPIO / "xsara" / "proyeccion").glob("*.json"))]
    total = malos = 0
    for nombre, p in docs:
        filas = auditar(json.loads(p.read_text(encoding="utf-8")))
        m = [f for f in filas if f["problemas"]]
        total += len(filas)
        malos += len(m)
        print(f"{nombre}: {len(filas) - len(m)}/{len(filas)} agree")
        for f in m:
            print(f"   #{f['id']} {f['pieza']}: " + "; ".join(f["problemas"]))
    print(f"TOTAL {total - malos}/{total} agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
