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
from nivel2.preproceso import realzar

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


CAMPOS = ("ancho_mm", "perfil_pct", "construccion", "llanta_pulgadas", "indice_carga",
          "carga_kg", "codigo_velocidad", "velocidad_kmh", "dot")


def _una_lectura(ruta: Path, proveedor: str, modelo: str | None) -> tuple[dict | None, str | None]:
    try:
        lectura = llm.pedir_json(PROMPT, imagenes=[ruta], proveedor=proveedor, modelo=modelo)
        if not isinstance(lectura, dict):
            raise llm.LLMError("respuesta no es un objeto JSON")
        return lectura, None
    except Exception as e:  # foto mala, sin key, cuota... -> nunca lanza
        return None, type(e).__name__


def _de_lectura(lectura: dict) -> dict:
    out = interpretar(_texto(lectura))
    out["avisos"] += [f"Lectura dudosa: {d}" for d in (lectura.get("dudas") or [])]
    if lectura.get("marca_modelo"):
        out["marca_modelo"] = lectura["marca_modelo"]
    if lectura.get("dudas"):
        out["confianza"] = round(out["confianza"] * 0.85, 2)
    return out


def _combinar(a: dict, b: dict) -> dict:
    """Rellena los huecos de `a` con `b`; si discrepan, se queda `a` y lo avisa."""
    out, rellenos, choques = dict(a), 0, []
    for c in CAMPOS:
        if out.get(c) is None and b.get(c) is not None:
            out[c], rellenos = b[c], rellenos + 1
        elif b.get(c) is not None and out.get(c) != b[c]:
            choques.append(c)
    partes = [t for t in (a.get("texto_leido"), b.get("texto_leido")) if t]
    out["texto_leido"] = " | ".join(dict.fromkeys(partes)) or None
    avisos = [x for x in out["avisos"] if not x.startswith("No se encuentra")]
    avisos += [x for x in b["avisos"] if x.startswith("No se encuentra") and x in a["avisos"]]
    if choques:
        avisos.append(f"Dos lecturas no coinciden en: {', '.join(choques)}; revisar a mano")
    out["avisos"] = avisos
    conf = max(a["confianza"], b["confianza"]) - 0.15 * len(choques)
    if not choques and a["confianza"] and b["confianza"]:
        conf += 0.05  # dos lecturas coherentes
    out["confianza"] = round(max(0.0, min(1.0, conf)), 2)
    return out


def leer_flanco(ruta_imagen: str, proveedor: str = "gemini", modelo: str | None = None,
                reintento: bool = True) -> dict:
    ruta = Path(ruta_imagen)
    if not ruta.is_file():
        out = interpretar("")
        out["avisos"] = [f"No se encuentra la imagen: {ruta_imagen}"]
        return out

    lectura, error = _una_lectura(ruta, proveedor, modelo)
    out = _de_lectura(lectura) if lectura else None
    completa = out is not None and all(out.get(c) is not None for c in CAMPOS)
    if reintento and not completa:
        realzada = realzar(ruta)
        if realzada:
            lectura2, error2 = _una_lectura(realzada, proveedor, modelo)
            if lectura2:
                out2 = _de_lectura(lectura2)
                out = _combinar(out, out2) if out else out2
                out["reintento"] = "clahe"
            error = error or error2
    if out is None:
        out = interpretar("")
        out["avisos"] = [f"No se pudo leer el flanco ({error}): repite la foto o "
                         "introduce el código a mano"]
        return out
    out["modelo_ia"] = f"{proveedor}:{modelo or 'defecto'}"
    return out
