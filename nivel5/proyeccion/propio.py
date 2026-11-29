"""T-196 · 3D for our own videos (data/propio/nivel5/<car>/): Track A reconstruction + base mesh + damage projection.

    py -m nivel5.proyeccion.propio xsara xsara_entrada xsara_salida

Needs `data/cache/modelo3d/<video>/vggt.npz` (vggt_cpu run on the video), the detection `<car>/<video>.json`
(api output pushed by whoever ran it) and the base mesh `<car>/modelo3d/<video>/malla.glb`.
Writes `<car>/modelo3d/<video>/{reconstruccion.glb, pines_reconstruccion.json}` and `<car>/proyeccion/<video>.json`.
"""
import json
import sys
from pathlib import Path

from nivel5.proyeccion import ROOT, build

PROPIO = ROOT / "data" / "propio" / "nivel5"


def a_la_app(coche: str, v: str) -> dict:
    """Same as nivel5.modelo3d.a_la_app but for our own videos: copy the 3D files to app/public/reconstruccion/<v>/
    and (re)write its entry in indice.json (recognised by damage signature or plate)."""
    import shutil
    base = PROPIO / coche
    app = ROOT / "app" / "public" / "reconstruccion"
    dst = app / v
    dst.mkdir(parents=True, exist_ok=True)
    src = base / "modelo3d" / v
    for f in ("reconstruccion.glb", "pines_reconstruccion.json", "malla.glb"):
        shutil.copy2(src / f, dst / f)
    shutil.copy2(base / "proyeccion" / f"{v}.json", dst / "proyeccion.json")
    det = json.loads((base / f"{v}.json").read_text(encoding="utf-8"))
    doc = json.loads((src / "pines_reconstruccion.json").read_text(encoding="utf-8"))
    entrada = {"clave": v, "firma": [f"{d['pieza']}@{round(d['timestamp_s'])}" for d in det.get("danos", [])
                                     if d.get("timestamp_s") is not None],
               "glb": f"{v}/reconstruccion.glb", "pines": f"{v}/pines_reconstruccion.json", "malla": f"{v}/malla.glb",
               "proyeccion": f"{v}/proyeccion.json", "licencia": doc.get("metodo", "VGGT")}
    if det.get("matricula"):
        entrada["matricula"] = det["matricula"]
    from nivel5.modelo3d.forma import COLORES
    pintura = next((c for nombre, c in COLORES.items() if nombre in str(det.get("vehiculo", "")).lower()), None)
    if pintura:
        entrada["pintura"] = list(pintura)
    idx_path = app / "indice.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    idx = [e for e in idx if e.get("clave") != v] + [entrada]
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"video": v, "firma": len(entrada["firma"]), "matricula": entrada.get("matricula")}


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    coche, videos = argv[0], argv[1:]
    base = PROPIO / coche
    from nivel5.modelo3d.reconstruccion.a_contrato import build as track_a
    for v in videos:
        det = base / f"{v}.json"
        track_a(v, deteccion=str(det), out_dir=base / "modelo3d")
        doc = build(v, str(base / "modelo3d" / v / "malla.glb"), out_dir=base / "proyeccion", mod3d=base / "modelo3d",
                    audit=base, deteccion=det)
        res = {}
        for d in doc["danos"]:
            res[d["metodo"]] = res.get(d["metodo"], 0) + 1
        print(v, json.dumps({"danos": res, "color_real": doc["color_real"],
                             "en_su_zona": f"{doc['revision']['en_su_zona']}/{doc['revision']['danos']}"}))
        print(a_la_app(coche, v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
