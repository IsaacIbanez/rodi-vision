"""Rodi Vision grading script.

    python -m eval.corregir --nivel N --entrada <folder|file> --salida out.json
    python -m eval.corregir --nivel N --entrada <folder> --salida <folder>/   (one JSON per element)

Calls ONLY levelX.api (D-005). Input format (Rodi answered #1: any output format is fine):

  Level 1  folder with one .txt per element (the transcribed code), or a single .txt/.csv with
           one code per line (id = line number).
  Level 2  folder with one image per element.
  Level 3  folder with one SUBFOLDER per tyre or one file per tyre (D-030: no coins):
           - wear-indicator side photos: each photo measures the groove named in its file name
             (int|cen|ext, interior|centro|exterior, i|c|e, 1|2|3); a tyre folder with 3 photos gives the
             3 grooves. A photo without a groove in its name is measured as the centre groove.
           - ToF depth captures: the .json saved by escaneo.html (capturas_xr), alone or in the tyre folder.
           The position (DI/DD/TI/TD) comes from the folder/file name if present.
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


ZONES = ("interior", "centro", "exterior")


def _groove_of(p: Path) -> str | None:
    chunks = [t for t in re.split(r"[^a-z0-9]+", p.stem.lower()) if t]
    z = next((_GROOVE_BY_WORD[t] for t in chunks if t in _GROOVE_BY_WORD and len(t) > 1),
             next((_GROOVE_BY_WORD[t] for t in chunks if t in _GROOVE_BY_WORD), None))
    return ZONES[z] if z is not None else None


def _accepts(fn: Callable[..., Any], param: str) -> bool:
    import inspect
    try:
        return param in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


def _level3(photos: list[Path], pos: str | None, xr: Path | None = None) -> Callable[[Callable[..., Any]], Any]:
    """Call for one tyre (D-030): ToF capture if present; otherwise one wear-indicator photo per groove, each
    measured on its own groove and merged into the 3-zone answer. Level functions that do not know
    `testigo_estria` / `capturas_xr` (older code, test doubles) get the plain call `f(photos, pos)`."""
    def call(f: Callable[..., Any]) -> Any:
        if xr is not None and _accepts(f, "capturas_xr"):
            return f([str(p) for p in photos], pos, capturas_xr=str(xr))
        if not photos or not _accepts(f, "testigo_estria"):
            return f([str(p) for p in photos], pos)
        grooves = [_groove_of(p) for p in photos]
        if len(photos) == 3 and any(g is None for g in grooves):
            grooves = list(ZONES)  # 3 unnamed photos: interior, centre, exterior in (sorted) order
        merged: dict | None = None
        per_groove: dict = {}
        for p, g in zip(photos, grooves):
            g = g or "centro"
            r = f([str(p)], pos, testigo_estria=g)
            if merged is None:
                merged = dict(r)
                merged["profundidad_mm"] = {z: None for z in ZONES}
                merged["avisos"] = []
            mm = (r.get("profundidad_mm") or {}).get(g)
            merged["profundidad_mm"][g] = mm
            per_groove[g] = {k: r.get(k) for k in ("testigo_mm", "dibujo_util_mm", "confianza") if k in r}
            for a in r.get("avisos") or []:
                if "sin medida" in a and len(photos) > 1:
                    continue  # recomputed below for the whole tyre
                if a not in merged["avisos"]:
                    merged["avisos"].append(a)
        measured = [g for g in ZONES if merged["profundidad_mm"][g] is not None]
        missing = [g for g in ZONES if merged["profundidad_mm"][g] is None]
        if len(photos) > 1 and missing:
            merged["avisos"].append("Estrías sin medida: " + ", ".join(missing) + " (falta su foto o no se distingue "
                                    "el testigo).")
        confs = [per_groove[g].get("confianza") for g in measured if per_groove.get(g, {}).get("confianza") is not None]
        merged["confianza"] = min(confs) if confs else 0.0
        merged["por_estria"] = per_groove
        return merged
    return call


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
                photos = ordenar_zonas([x for x in _visible(p) if x.suffix.lower() in EXT_IMAGEN])[:3]
                xr = next((x for x in _visible(p) if x.suffix.lower() == ".json"), None)
                if photos or xr:
                    elements.append((p.name, _level3(photos, posicion_desde_nombre(p.name), xr)))
            elif p.suffix.lower() in EXT_IMAGEN:
                elements.append((p.stem, _level3([p], posicion_desde_nombre(p.stem))))
            elif p.suffix.lower() == ".json":
                elements.append((p.stem, _level3([], posicion_desde_nombre(p.stem), p)))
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
        # D-037: an empty `danos` means "no damage" only when `analisis` is `completo`. List the videos that were
        # NOT fully analysed (no key, quota, unreadable video…) so nobody reads them as clean cars.
        **({"n5_sin_analisis_completo": {i: f"{d.get('analisis')}" + (f" ({d['motivo']})" if d.get("motivo") else "")
                                         for i, d in res.items()
                                         if "error" not in d and d.get("analisis") not in (None, "completo")}}
           if report.get("nivel") == 5 else {}),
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


def _consola_utf8() -> None:
    """On Windows a redirected stdout is cp1252 and the ✅/❌ lines crashed AFTER writing the results (T-106)."""
    for stream in (sys.stdout, sys.stderr):
        enc = (getattr(stream, "encoding", None) or "").lower().replace("-", "")
        if enc != "utf8" and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def main(argv: list[str] | None = None) -> int:
    _consola_utf8()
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
    if r.get("n5_sin_analisis_completo"):
        print(f"⚠️ Level 5: {len(r['n5_sin_analisis_completo'])} video(s) NOT fully analysed — an empty damage list "
              f"there does NOT mean no damage (D-037): {r['n5_sin_analisis_completo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
