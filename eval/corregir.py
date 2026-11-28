"""Script de corrección de Rodi Vision.

    python -m eval.corregir --nivel N --entrada <carpeta|archivo> --salida out.json
    python -m eval.corregir --nivel N --entrada <carpeta> --salida <carpeta>/   (un JSON por elemento)

Llama SOLO a nivelX.api (D-005). Formato de entrada provisional hasta que Rodi responda la
pregunta #1 (docs/PREGUNTAS_RODI.md):

  Nivel 1  carpeta con un .txt por elemento (el código transcrito), o un único .txt/.csv con
           un código por línea (id = número de línea).
  Nivel 2  carpeta con una imagen por elemento.
  Nivel 3  carpeta con una SUBCARPETA por neumático (1-3 fotos dentro) o una imagen por
           neumático. La posición (DI/DD/TI/TD) se deduce del nombre si aparece.
  Nivel 4  carpeta con un .json de vehículo por elemento.
  Nivel 5  carpeta con un vídeo por elemento.

Un elemento que falla no para el resto: su resultado lleva "error" y "avisos".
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

# Permite `python eval/corregir.py` además de `python -m eval.corregir`.
_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from core.esquemas import POSICIONES, validar  # noqa: E402

EXT_IMAGEN = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp", ".tif", ".tiff"}
EXT_VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
EXT_TEXTO = {".txt", ".csv"}

FUNCION_POR_NIVEL = {1: "interpretar", 2: "leer_flanco", 3: "medir", 4: "informe", 5: "detectar"}

Elemento = tuple[str, Callable[[Callable[..., Any]], Any]]  # (id, llamada a la función del nivel)


def _ordenados(it):
    return sorted(it, key=lambda p: p.name.lower())


def _visibles(carpeta: Path):
    return [p for p in _ordenados(carpeta.iterdir()) if not p.name.startswith((".", "_"))]


def posicion_desde_nombre(nombre: str) -> str | None:
    """'coche1_DI' → 'DI'. Solo si DI/DD/TI/TD aparece como token separado."""
    tokens = re.split(r"[^A-Za-z]+", nombre.upper())
    for pos in POSICIONES:
        if pos in tokens:
            return pos
    return None


def descubrir(nivel: int, entrada: Path) -> list[Elemento]:
    """Convierte la entrada en una lista de (id, llamada)."""
    if nivel == 1:
        if entrada.is_file():
            lineas = entrada.read_text(encoding="utf-8-sig").splitlines()
            return [(f"{i:04d}", (lambda f, t=t.strip(): f(t)))
                    for i, t in enumerate(lineas, 1) if t.strip()]
        return [(p.stem, (lambda f, p=p: f(p.read_text(encoding="utf-8-sig").strip())))
                for p in _visibles(entrada) if p.is_file() and p.suffix.lower() in EXT_TEXTO]

    if nivel == 2:
        archivos = [entrada] if entrada.is_file() else _visibles(entrada)
        return [(p.stem, (lambda f, p=p: f(str(p))))
                for p in archivos if p.is_file() and p.suffix.lower() in EXT_IMAGEN]

    if nivel == 3:
        elementos: list[Elemento] = []
        for p in ([entrada] if entrada.is_file() else _visibles(entrada)):
            if p.is_dir():
                fotos = [str(x) for x in _visibles(p) if x.suffix.lower() in EXT_IMAGEN]
                if fotos:
                    elementos.append((p.name, (lambda f, fotos=fotos, pos=posicion_desde_nombre(p.name): f(fotos, pos))))
            elif p.suffix.lower() in EXT_IMAGEN:
                elementos.append((p.stem, (lambda f, p=p, pos=posicion_desde_nombre(p.stem): f([str(p)], pos))))
        return elementos

    if nivel == 4:
        archivos = [entrada] if entrada.is_file() else _visibles(entrada)
        return [(p.stem, (lambda f, p=p: f(json.loads(p.read_text(encoding="utf-8-sig")))))
                for p in archivos if p.is_file() and p.suffix.lower() == ".json"]

    if nivel == 5:
        archivos = [entrada] if entrada.is_file() else _visibles(entrada)
        return [(p.stem, (lambda f, p=p: f(str(p))))
                for p in archivos if p.is_file() and p.suffix.lower() in EXT_VIDEO]

    raise ValueError(f"Nivel {nivel} no válido (1-5)")


def cargar_funcion(nivel: int) -> Callable[..., Any]:
    modulo = importlib.import_module(f"nivel{nivel}.api")
    return getattr(modulo, FUNCION_POR_NIVEL[nivel])


def corregir(nivel: int, entrada: Path, funcion: Callable[..., Any] | None = None) -> dict:
    """Ejecuta el nivel sobre todos los elementos. Nunca lanza por un elemento malo."""
    funcion = funcion or cargar_funcion(nivel)
    resultados: dict[str, Any] = {}
    errores = 0
    for ident, llamada in descubrir(nivel, entrada):
        t0 = time.perf_counter()
        try:
            bruto = llamada(funcion)
            datos, problemas = validar(nivel, bruto)
            if problemas:
                datos = dict(datos)
                datos["avisos_contrato"] = problemas
        except Exception as e:  # una foto mala no puede tumbar la corrección
            errores += 1
            datos = {"error": f"{type(e).__name__}: {e}", "avisos": ["No se pudo procesar este elemento."],
                     "traza": traceback.format_exc(limit=3)}
        datos["_segundos"] = round(time.perf_counter() - t0, 3)
        resultados[ident] = datos
    return {"nivel": nivel, "total": len(resultados), "errores": errores, "resultados": resultados}


def escribir(salida: Path, informe: dict) -> None:
    if salida.suffix.lower() == ".json":
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
        return
    salida.mkdir(parents=True, exist_ok=True)  # un JSON por elemento
    for ident, datos in informe["resultados"].items():
        (salida / f"{ident}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eval.corregir", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nivel", type=int, required=True, choices=range(1, 6))
    ap.add_argument("--entrada", type=Path, required=True)
    ap.add_argument("--salida", type=Path, default=Path("out.json"),
                    help="archivo .json (todo junto) o carpeta (un JSON por elemento)")
    args = ap.parse_args(argv)

    if not args.entrada.exists():
        print(f"❌ No existe la entrada: {args.entrada}", file=sys.stderr)
        return 2
    try:
        funcion = cargar_funcion(args.nivel)
    except (ImportError, AttributeError) as e:
        print(f"❌ nivel{args.nivel}.api.{FUNCION_POR_NIVEL[args.nivel]} aún no existe ({e}).", file=sys.stderr)
        return 3

    informe = corregir(args.nivel, args.entrada, funcion)
    if informe["total"] == 0:
        print(f"⚠️ No se encontró ningún elemento del nivel {args.nivel} en {args.entrada}", file=sys.stderr)
    escribir(args.salida, informe)
    print(f"✅ Nivel {args.nivel}: {informe['total']} elementos, {informe['errores']} con error → {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
