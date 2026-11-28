"""Candidato D — LLM de visión (Gemini, D-007) estimando los mm del dibujo.

- Usa core.llm si ya existe (dueño: orq); si no, google-genai directo con GEMINI_API_KEY.
- Respuestas cacheadas en data/cache/nivel3_llm/ (capa gratuita con límite de peticiones).
- D-006: nunca manda fotos de data/rodi/ hasta que Rodi responda la #6.
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / "data/cache/nivel3_llm"
MODELO = os.environ.get("RODI_GEMINI_MODELO", "gemini-2.5-flash")

PROMPT = """Eres un técnico de neumáticos. En la(s) foto(s) se ve la banda de rodadura de un neumático.
Puede haber una referencia de tamaño: moneda de 1 € (Ø 23,25 mm, borde dorado ~3,5 mm de ancho)
metida de canto en un surco, una regla, o testigos de desgaste (TWI, 1,6 mm de alto).
Estima la profundidad del dibujo en mm en los surcos principales de la zona interior, central
y exterior (un neumático nuevo tiene ~8 mm; el mínimo legal es 1,6 mm). Si la foto solo muestra
una zona, da la misma cifra en las tres. Razona con la referencia si la hay.
Responde SOLO con JSON:
{"interior": mm, "centro": mm, "exterior": mm, "confianza": 0-1, "referencia": "moneda|regla|testigo|ninguna", "problema": null o "texto corto si la foto no sirve"}"""


def _llamar(partes: list[tuple[bytes, str]], prompt: str) -> str:
    try:
        from core import llm as core_llm  # type: ignore
        if hasattr(core_llm, "vision"):
            return core_llm.vision([b for b, _ in partes], prompt)
    except ImportError:
        pass
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("sin GEMINI_API_KEY")
    from google import genai
    from google.genai import types

    cli = genai.Client(api_key=key)
    contenido = [types.Part.from_bytes(data=b, mime_type=m) for b, m in partes] + [prompt]
    r = cli.models.generate_content(
        model=MODELO, contents=contenido,
        config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"),
    )
    return r.text or ""


def _json(texto: str) -> dict:
    m = re.search(r"\{.*\}", texto, re.S)
    return json.loads(m.group(0)) if m else {}


def medir(rutas: list[str]) -> dict:
    from nivel3.api import ZONAS

    if any("data/rodi" in Path(r).resolve().as_posix() for r in rutas):
        return {"profundidad_mm": {}, "confianza": 0.0,
                "avisos": ["D-006: fotos de Rodi no se envían a APIs externas."]}
    partes = []
    for r in rutas[:3]:
        partes.append((Path(r).read_bytes(), mimetypes.guess_type(r)[0] or "image/jpeg"))
    h = hashlib.sha256((MODELO + PROMPT).encode())
    for b, _ in partes:
        h.update(hashlib.sha256(b).digest())
    f = CACHE / f"{h.hexdigest()[:24]}.json"
    if f.is_file():
        texto = f.read_text(encoding="utf-8")
    else:
        texto = _llamar(partes, PROMPT)
        CACHE.mkdir(parents=True, exist_ok=True)
        f.write_text(texto, encoding="utf-8")
    d = _json(texto)
    prof = {}
    for z in ZONAS:
        try:
            prof[z] = float(d.get(z)) if d.get(z) is not None else None
        except (TypeError, ValueError):
            prof[z] = None
    avisos = [f"Foto: {d['problema']}"] if d.get("problema") else []
    return {"profundidad_mm": prof, "confianza": float(d.get("confianza") or 0.3) * 0.8, "avisos": avisos}
