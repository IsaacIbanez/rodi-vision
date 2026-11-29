"""T-172: publish a real reconstruction to the app's 3D tab.

    py -3 -m nivel5.modelo3d.a_la_app sergi [elisenda …]

For each video: snap its pins to their parts (pines_reales, T-169), copy reconstruccion.glb + pines_reconstruccion.json
to app/public/reconstruccion/<video>/ and (re)write its entry in app/public/reconstruccion/indice.json with the
damage signature of the cached detection (pieza@round(timestamp_s) of data/rodi/nivel5/auditoria/<video>_deteccion.json),
which is how the app recognises the car. No LLM, no network.
"""
from __future__ import annotations

import json
import shutil
import sys

from nivel5.modelo3d import AUDIT_DIR, OUT_DIR, ROOT
from nivel5.modelo3d import pines_reales

APP = ROOT / "app" / "public" / "reconstruccion"


def firma(video: str) -> list[str]:
    det = json.loads((AUDIT_DIR / f"{video}_deteccion.json").read_text(encoding="utf-8"))
    return [f"{d['pieza']}@{round(d['timestamp_s'])}" for d in det.get("danos", []) if d.get("timestamp_s") is not None]


def publicar(video: str) -> dict:
    src = OUT_DIR / video
    doc = json.loads((src / "pines_reconstruccion.json").read_text(encoding="utf-8"))
    if not all(p.get("ajuste") == "pieza" for p in doc.get("pines", [])) and (src / "reconstruccion.ply").exists():
        doc = pines_reales.ajustar(doc, pines_reales.leer_ply(src / "reconstruccion.ply"))
        (src / "pines_reconstruccion.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    dst = APP / video
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "reconstruccion.glb", dst / "reconstruccion.glb")
    shutil.copy2(src / "pines_reconstruccion.json", dst / "pines_reconstruccion.json")
    forma = src / "forma"   # T-175/T-176: app's semi-abstract shape (Track B contract)
    if (forma / "modelo.glb").exists():
        (dst / "forma").mkdir(exist_ok=True)
        shutil.copy2(forma / "modelo.glb", dst / "forma" / "modelo.glb")
        shutil.copy2(forma / "pines.json", dst / "forma" / "pines.json")
    extra = {}
    if (src / "malla.glb").exists():   # T-183 / D-043: clean base mesh + damages projected by n3 (T-186)
        shutil.copy2(src / "malla.glb", dst / "malla.glb")
        extra["malla"] = f"{video}/malla.glb"
        from nivel5.modelo3d.forma import COLORES   # body paint from the detected vehicle ("BMW X1 (blanco)")
        veh = json.loads((AUDIT_DIR / f"{video}_deteccion.json").read_text(encoding="utf-8")).get("vehiculo", "").lower()
        pintura = next((c for nombre, c in COLORES.items() if nombre in veh), None)
        if pintura:
            extra["pintura"] = list(pintura)
        proy = ROOT / "data" / "rodi" / "nivel5" / "proyeccion" / f"{video}.json"
        if proy.exists():
            shutil.copy2(proy, dst / "proyeccion.json")
            extra["proyeccion"] = f"{video}/proyeccion.json"
    idx_path = APP / "indice.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else []
    entrada = {"clave": video, "firma": firma(video), "glb": f"{video}/reconstruccion.glb",
               "pines": f"{video}/pines_reconstruccion.json",
               **extra,
               # T-179: the lofted "forma" mesh is no longer offered in the app (Nil: the point cloud is the view)
               "licencia": doc.get("metodo", "VGGT, research model, demo only")}
    idx = [e for e in idx if e.get("clave") != video] + [entrada]
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    qa = pines_reales.qa(doc)
    return {"video": video, "pins": len(doc.get("pines", [])), "firma": len(entrada["firma"]),
            "lado_ok": sum(r["lado_ok"] for r in qa), "glb_kb": (dst / "reconstruccion.glb").stat().st_size // 1024}


if __name__ == "__main__":
    for v in sys.argv[1:] or ["jordi"]:
        print(publicar(v))
