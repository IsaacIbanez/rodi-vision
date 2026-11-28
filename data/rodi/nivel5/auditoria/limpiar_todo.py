"""T-108: apply nivel5.postproceso.limpiar to every <video>_deteccion.json → <video>_limpio.json, then score with
`puntuar.py limpio`. The reflection check makes one cached Flash-Lite call per dent/knock.

    py -3 data/rodi/nivel5/auditoria/limpiar_todo.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
from nivel5.postproceso import limpiar  # noqa: E402

for f in sorted(HERE.glob("*_deteccion.json")):
    data = json.loads(f.read_text(encoding="utf-8"))
    before = len(data.get("danos", []))
    data["danos"] = limpiar(data.get("danos", []), frames_dir=ROOT / "data/cache/nivel5")
    for x in data["danos"]:
        if "verificacion" in x:
            print(f"   kept {x['pieza']} {x['tipo']}: {x['verificacion'][:80]}")
    (HERE / f.name.replace("_deteccion", "_limpio")).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{f.name}: {before} -> {len(data['danos'])}")
