"""Candidato D — LLM de visión (Gemini, D-007) estimando los mm del dibujo.

Usa core.llm (dueño: orq): caché en disco, reintentos y bloqueo de data/rodi/ (D-006).
"""
from __future__ import annotations

from core import llm

PROMPT = """Eres un técnico de neumáticos. En la(s) foto(s) se ve la banda de rodadura de un neumático.
Puede haber una referencia de tamaño: moneda de 1 € (Ø 23,25 mm, borde dorado ~3,5 mm de ancho)
metida de canto en un surco, una regla, o testigos de desgaste (TWI, 1,6 mm de alto).
Estima la profundidad del dibujo en mm en los surcos principales de la zona interior, central
y exterior (un neumático nuevo tiene ~8 mm; el mínimo legal es 1,6 mm). Si la foto solo muestra
una zona, da la misma cifra en las tres. Razona con la referencia si la hay.
Responde SOLO con JSON:
{"interior": mm, "centro": mm, "exterior": mm, "confianza": 0-1, "referencia": "moneda|regla|testigo|ninguna", "problema": null o "texto corto si la foto no sirve"}"""


def medir(rutas: list[str]) -> dict:
    from nivel3.api import ZONAS

    if not llm.disponible():
        return {"profundidad_mm": {}, "confianza": 0.0, "avisos": ["LLM no disponible (falta GEMINI_API_KEY)."]}
    d = llm.pedir_json(PROMPT, imagenes=rutas[:3])
    d = d if isinstance(d, dict) else {}
    prof = {}
    for z in ZONAS:
        try:
            prof[z] = float(d[z]) if d.get(z) is not None else None
        except (TypeError, ValueError):
            prof[z] = None
    avisos = [f"Foto: {d['problema']}"] if d.get("problema") else []
    if avisos:  # si el modelo dice que la foto no sirve, no nos creemos sus cifras
        prof = {z: None for z in ZONAS}
    try:
        conf = float(d.get("confianza") or 0.3) * 0.8
    except (TypeError, ValueError):
        conf = 0.2
    return {"profundidad_mm": prof, "confianza": conf, "avisos": avisos}
