"""Nivel 2: foto del flanco -> datos del neumático (prototipo Fase 0).

    from nivel2.api import leer_flanco
    leer_flanco("data/propio/nivel2/flanco1.jpg")

LLM de visión (core.llm) transcribe los códigos -> nivel1.api.interpretar los valida.
Nunca lanza por una foto mala: campos null + avisos.
"""
from __future__ import annotations

from pathlib import Path

from core import llm
from nivel1.api import interpretar

PROMPT = """Eres un experto en neumáticos. En la foto se ve el flanco de un neumático.
Transcribe EXACTAMENTE los códigos grabados en la goma (no inventes nada que no se lea):
- medida (ej. "205/55 R16"), índice de carga + código de velocidad (ej. "91V"),
- marcas XL / M+S / RunFlat si aparecen,
- el código DOT completo (ej. "DOT EJ8J 3RT1 3423"); los 4 últimos dígitos son semana+año.
Si un trozo no se lee con seguridad, déjalo fuera y explícalo en "dudas".
Devuelve solo JSON: {"medida": str|null, "servicio": str|null, "dot": str|null,
"marcas": [str], "marca_modelo": str|null, "dudas": [str]}"""


def _texto(lectura: dict) -> str:
    partes = [lectura.get("medida"), lectura.get("servicio"), *(lectura.get("marcas") or [])]
    if lectura.get("dot"):
        dot = str(lectura["dot"])
        partes.append(dot if dot.upper().startswith("DOT") else f"DOT {dot}")
    return " ".join(str(p) for p in partes if p)


def leer_flanco(ruta_imagen: str, proveedor: str = "gemini", modelo: str | None = None) -> dict:
    ruta = Path(ruta_imagen)
    if not ruta.is_file():
        out = interpretar("")
        out["avisos"] = [f"No se encuentra la imagen: {ruta_imagen}"]
        return out
    try:
        lectura = llm.pedir_json(PROMPT, imagenes=[ruta], proveedor=proveedor, modelo=modelo)
        if not isinstance(lectura, dict):
            raise llm.LLMError("respuesta no es un objeto JSON")
    except Exception as e:  # foto mala, sin key, cuota... -> nunca lanza
        out = interpretar("")
        out["avisos"] = [f"No se pudo leer el flanco ({type(e).__name__}): repite la foto o "
                         "introduce el código a mano"]
        return out

    out = interpretar(_texto(lectura))
    out["avisos"] += [f"Lectura dudosa: {d}" for d in (lectura.get("dudas") or [])]
    if lectura.get("marca_modelo"):
        out["marca_modelo"] = lectura["marca_modelo"]
    out["modelo_ia"] = f"{proveedor}:{modelo or 'defecto'}"
    if lectura.get("dudas"):
        out["confianza"] = round(out["confianza"] * 0.85, 2)
    return out
