"""Nivel 3 — profundidad del dibujo. Contrato: docs/CONTRATOS.md ("Nivel 3").

medir() nunca lanza excepciones por una foto mala: devuelve null + aviso.
Los candidatos (moneda, regla, rasante, testigo, llm) se registran en METODOS
y se comparan con `python -m nivel3.evaluar --metodo <nombre>`.
"""
from __future__ import annotations

import os

ZONAS = ("interior", "centro", "exterior")
POSICIONES = ("DI", "DD", "TI", "TD")
AVISO_REPETIR = "No se ha podido medir la profundidad: repite la foto."


def _base(rutas: list[str]) -> dict:
    """Línea base tonta: 5.0 mm en las 3 zonas."""
    return {"profundidad_mm": {z: 5.0 for z in ZONAS}, "confianza": 0.1, "avisos": []}


# nombre -> función(rutas) -> {"profundidad_mm": {...}, "confianza": float, "avisos": [...]}
def _moneda(rutas):
    from nivel3 import moneda
    return moneda.medir(rutas)


def _llm(rutas):
    from nivel3 import llm
    return llm.medir(rutas)


METODOS = {"base": _base, "moneda": _moneda, "llm": _llm}
METODO_POR_DEFECTO = os.environ.get("RODI_N3_METODO", "base")


def _vacio(posicion, aviso):
    return {
        "posicion": posicion,
        "profundidad_mm": {z: None for z in ZONAS},
        "confianza": 0.0,
        "origen": "auto",
        "avisos": [aviso],
    }


def medir(rutas_imagenes: list[str], posicion: str | None = None, metodo: str | None = None) -> dict:
    posicion = posicion if posicion in POSICIONES else None
    if isinstance(rutas_imagenes, str):
        rutas_imagenes = [rutas_imagenes]
    rutas = [r for r in (rutas_imagenes or []) if r and os.path.isfile(r)]
    if not rutas:
        return _vacio(posicion, AVISO_REPETIR)
    fn = METODOS.get(metodo or METODO_POR_DEFECTO, _base)
    try:
        r = fn(rutas)
    except Exception as e:  # noqa: BLE001 — el contrato prohíbe propagar
        return _vacio(posicion, f"{AVISO_REPETIR} ({type(e).__name__})")
    prof = {}
    for z in ZONAS:
        v = (r.get("profundidad_mm") or {}).get(z)
        prof[z] = round(float(v), 1) if v is not None else None
    avisos = list(r.get("avisos") or [])
    if all(v is None for v in prof.values()) and AVISO_REPETIR not in avisos:
        avisos.append(AVISO_REPETIR)
    return {
        "posicion": posicion,
        "profundidad_mm": prof,
        "confianza": round(max(0.0, min(1.0, float(r.get("confianza") or 0.0))), 2),
        "origen": "auto",
        "avisos": avisos,
    }
