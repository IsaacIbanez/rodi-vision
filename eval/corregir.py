"""Rodi Vision grading script.

    python -m eval.corregir --nivel N --entrada <folder|file> --salida out.json
    python -m eval.corregir --nivel N --entrada <folder> --salida <folder>/   (one JSON per element)

Calls ONLY levelX.api (D-005). Input format (Rodi answered #1: any output format is fine):

  Level 1  folder with one .txt per element (the transcribed code), or a single .txt/.csv with
           one code per line (id = line number).
  Level 2  folder with one image per element.
  Level 3  folder with one SUBFOLDER per tyre (1-3 photos inside) or one image per tyre. Photos
           are wear-indicator side photos (D-030). The position (DI/DD/TI/TD) comes from the name
           if present. With 3 photos, interior/centre/exterior order comes from the name
           (int|cen|ext, i|c|e, 1|2|3).
  Level 4  folder with one vehicle .json per element.
  Level 5  folder with one video per element.

Output: one .json with everything, or a folder with one JSON per element (<id>.json) + _resumen.json.
A failing element does not stop the rest: its result carries "error" and "avisos".
JSON keys stay in Spanish until "contract v3" (D-028 phase 2).
"""
from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Callable

# Allows `python eval/corregir.py` as well as `python -m eval.corregir`.
_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from core.esquemas import POSICIONES, validar  # noqa: E402

EXT_IMAGEN = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp", ".tif", ".tiff"}
EXT_VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
EXT_TEXTO = {".txt", ".csv"}

FUNCION_POR_NIVEL = {1: "interpretar", 2: "leer_flanco", 3: "medir", 4: "informe", 5: "detectar"}

Elemento = tuple[str, Callable[[Callable[..., Any]], Any]]  # (id, call of the level function)


def _sorted(it):
    return sorted(it, key=lambda p: p.name.lower())


def _visible(folder: Path):
    return [p for p in _sorted(folder.iterdir()) if not p.name.startswith((".", "_"))]


def posicion_desde_nombre(nombre: str) -> str | None:
    """'coche1_DI' → 'DI'. Only if DI/DD/TI/TD appears as a separate token."""
    tokens = re.split(r"[^A-Za-z]+", nombre.upper())
    for pos in POSICIONES:
        if pos in tokens:
            return pos
    return None


_GROOVE_BY_WORD = {**{w: 0 for w in ("int", "interior", "interna", "i", "1")},
                     **{w: 1 for w in ("cen", "centro", "central", "c", "2")},
                     **{w: 2 for w in ("ext", "exterior", "externa", "e", "3")}}


def ordenar_zonas(photos: list[Path]) -> list[Path]:
    """With 3 photos, order interior → centre → exterior if the names say so (R01_int, cen.jpg,
    2.jpg…); otherwise alphabetical. Without this, 'cen' < 'ext' < 'int' would swap the grooves."""
    def groove(p: Path):
        chunks = [t for t in re.split(r"[^a-z0-9]+", p.stem.lower()) if t]
        return next((_GROOVE_BY_WORD[t] for t in chunks if t in _GROOVE_BY_WORD and len(t) > 1),
                    next((_GROOVE_BY_WORD[t] for t in chunks if t in _GROOVE_BY_WORD), None))
    grooves = [groove(p) for p in photos]
    if len(photos) == 3 and sorted(z for z in grooves if z is not None) == [0, 1, 2]:
        return [p for _, p in sorted(zip(grooves, photos), key=lambda x: x[0])]
    return photos


def descubrir(nivel: int, entrada: Path) -> list[Elemento]:
    """Turns the input into a list of (id, call)."""
    if nivel == 1:
        if entrada.is_file():
            lines = entrada.read_text(encoding="utf-8-sig").splitlines()
            return [(f"{i:04d}", (lambda f, t=t.strip(): f(t)))
                    for i, t in enumerate(lines, 1) if t.strip()]
        return [(p.stem, (lambda f, p=p: f(p.read_text(encoding="utf-8-sig").strip())))
                for p in _visible(entrada) if p.is_file() and p.suffix.lower() in EXT_TEXTO]

    if nivel == 2:
        files = [entrada] if entrada.is_file() else _visible(entrada)
        return [(p.stem, (lambda f, p=p: f(str(p))))
                for p in files if p.is_file() and p.suffix.lower() in EXT_IMAGEN]

    if nivel == 3:
        elements: list[Elemento] = []
        for p in ([entrada] if entrada.is_file() else _visible(entrada)):
            if p.is_dir():
                photos = [str(x) for x in ordenar_zonas([x for x in _visible(p) if x.suffix.lower() in EXT_IMAGEN])[:3]]
                if photos:
                    elements.append((p.name, (lambda f, photos=photos, pos=posicion_desde_nombre(p.name): f(photos, pos))))
            elif p.suffix.lower() in EXT_IMAGEN:
                elements.append((p.stem, (lambda f, p=p, pos=posicion_desde_nombre(p.stem): f([str(p)], pos))))
        return elements

    if nivel == 4:
        files = [entrada] if entrada.is_file() else _visible(entrada)
        return [(p.stem, (lambda f, p=p: f(json.loads(p.read_text(encoding="utf-8-sig")))))
                for p in files if p.is_file() and p.suffix.lower() == ".json"]

    if nivel == 5:
        files = [entrada] if entrada.is_file() else _visible(entrada)
        return [(p.stem, (lambda f, p=p: f(str(p))))
                for p in files if p.is_file() and p.suffix.lower() in EXT_VIDEO]

    raise ValueError(f"Invalid level {nivel} (1-5)")


def cargar_funcion(nivel: int) -> Callable[..., Any]:
    module = importlib.import_module(f"nivel{nivel}.api")
    return getattr(module, FUNCION_POR_NIVEL[nivel])


def corregir(nivel: int, entrada: Path, funcion: Callable[..., Any] | None = None) -> dict:
    """Runs the level on every element. Never raises because of one bad element."""
    funcion = funcion or cargar_funcion(nivel)
    results: dict[str, Any] = {}
    errors = 0
    for ident, call in descubrir(nivel, entrada):
        t0 = time.perf_counter()
        try:
            raw = call(funcion)
            data, problems = validar(nivel, raw)
            if problems:
                data = dict(data)
                data["avisos_contrato"] = problems
        except Exception as e:  # one bad photo must not bring the grading down
            errors += 1
            data = {"error": f"{type(e).__name__}: {e}", "avisos": ["No se pudo procesar este elemento."],
                     "traza": traceback.format_exc(limit=3)}
        data["_segundos"] = round(time.perf_counter() - t0, 3)
        results[ident] = data
    return {"nivel": nivel, "total": len(results), "errores": errors, "resultados": results}


def resumen(report: dict) -> dict:
    """Summary for `_resumen.json` (folder mode) and the console."""
    res = report.get("resultados") or {}
    secs = [d.get("_segundos", 0) for d in res.values()]
    return {
        "nivel": report.get("nivel"), "total": report.get("total", len(res)),
        "errores": report.get("errores", sum("error" in d for d in res.values())),
        "con_error": [i for i, d in res.items() if "error" in d],
        "con_avisos": [i for i, d in res.items() if d.get("avisos") and "error" not in d],
        "contrato_roto": [i for i, d in res.items() if d.get("avisos_contrato")],
        "segundos_total": round(sum(secs), 2),
        "segundos_medio": round(sum(secs) / len(secs), 3) if secs else 0.0,
        "elementos": sorted(res),
    }


def escribir(salida: Path, report: dict) -> None:
    if salida.suffix.lower() == ".json":
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return
    salida.mkdir(parents=True, exist_ok=True)  # one JSON per element + _resumen.json
    for ident, data in report["resultados"].items():
        (salida / f"{ident}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (salida / "_resumen.json").write_text(json.dumps(resumen(report), ensure_ascii=False, indent=2),
                                         encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eval.corregir", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nivel", type=int, required=True, choices=range(1, 6))
    ap.add_argument("--entrada", type=Path, required=True)
    ap.add_argument("--salida", type=Path, default=Path("out.json"),
                    help=".json file (everything together) or folder (one JSON per element)")
    args = ap.parse_args(argv)

    if not args.entrada.exists():
        print(f"❌ Input does not exist: {args.entrada}", file=sys.stderr)
        return 2
    try:
        funcion = cargar_funcion(args.nivel)
    except (ImportError, AttributeError) as e:
        print(f"❌ nivel{args.nivel}.api.{FUNCION_POR_NIVEL[args.nivel]} does not exist yet ({e}).", file=sys.stderr)
        return 3

    report = corregir(args.nivel, args.entrada, funcion)
    if report["total"] == 0:
        print(f"⚠️ No level {args.nivel} element found in {args.entrada}", file=sys.stderr)
    escribir(args.salida, report)
    r = resumen(report)
    print(f"✅ Level {args.nivel}: {r['total']} elements, {r['errores']} with error, {len(r['con_avisos'])} with warnings, "
          f"{r['segundos_medio']} s/element → {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
