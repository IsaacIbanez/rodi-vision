"""Nivel 2: foto del flanco -> datos del neumático.

    from nivel2.api import leer_flanco
    leer_flanco("data/propio/nivel2/flanco1.jpg")

1. Recorte del neumático (Hough) para que el texto ocupe más píxeles.
2. Dos lecturas independientes con el LLM de visión (core.llm): A = recorte en color con el
   prompt normal; B = recorte realzado (CLAHE) con un prompt "carácter a carácter".
3. Cada lectura pasa por nivel1.api.interpretar (validación). Voto campo a campo; si A y B
   discrepan, tercera lectura C (flanco desenrollado en polares) para desempatar.
4. `confianza` real: alta si todo coincide y el parser valida, baja si hay discrepancias.
Nunca lanza por una foto mala: campos null + avisos.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Optional

from core import llm
from nivel1.api import interpretar
from nivel2 import preproceso

_FORMATO = """Devuelve solo JSON:
{"medida": str|null, "servicio": str|null, "dot_completo": str|null, "dot_fecha": str|null,
 "marcas": [str], "marca_modelo": str|null, "dudas": [str]}
- medida: ej. "205/55 R16" (también "225/45 ZR17", "215/65 R16C")
- servicio: índice de carga + código de velocidad, ej. "91V" o "109/107T"
- dot_completo: todo el código que sigue a "DOT", ej. "DOT EJ8J 3RT1 3423"
- dot_fecha: SOLO los 4 dígitos finales del DOT (semana+año, ej. "3423"); suele estar en un
  óvalo aparte. Si no se ve, null.
- marcas: XL, M+S, RunFlat/RFT, 3PMSF... solo si aparecen
- dudas: lo que no se lee con seguridad (no lo pongas en los otros campos)"""

PROMPT_A = f"""Eres un experto en neumáticos. La foto muestra el flanco de un neumático.
Transcribe EXACTAMENTE los códigos grabados en la goma. No inventes ni completes nada que no
se lea: es mejor null que un valor supuesto. El texto sigue la curva del neumático.
{_FORMATO}"""

PROMPT_B = f"""Imagen en blanco y negro realzada del flanco de un neumático (letras en relieve).
Lee carácter a carácter los códigos grabados, comprobando cada dígito (0/8, 1/7, 3/8, 5/6 se
confunden con facilidad). No supongas valores habituales: solo lo que se ve.
{_FORMATO}"""

PROMPT_C = f"""Imagen del flanco de un neumático "desenrollado": la corona circular se ha
convertido en dos franjas horizontales que se solapan un poco (arriba 0-225°, abajo
180-405°). El texto puede estar
girado o invertido. Transcribe los códigos grabados sin inventar nada.
{_FORMATO}"""

CAMPOS = ("ancho_mm", "perfil_pct", "construccion", "llanta_pulgadas", "indice_carga",
          "carga_kg", "codigo_velocidad", "velocidad_kmh", "dot")
# Campos que se votan juntos (si coinciden la medida, coinciden sus partes).
GRUPOS = {
    "medida": ("ancho_mm", "perfil_pct", "construccion", "llanta_pulgadas"),
    "servicio": ("indice_carga", "carga_kg", "codigo_velocidad", "velocidad_kmh"),
    "dot": ("dot",),
}


def _texto(lect: dict) -> str:
    """Texto para el parser N1 a partir de la lectura del LLM (o del OCR local)."""
    if lect.get("texto_libre") is not None:
        return lect["texto_libre"]
    partes = [lect.get("medida"), lect.get("servicio"), *(lect.get("marcas") or [])]
    fecha = _fecha(lect)
    if fecha:
        partes.append(f"DOT {fecha}")
    return " ".join(str(p) for p in partes if p)


def _fecha(lect: dict) -> Optional[str]:
    """Los 4 dígitos de fecha: `dot_fecha`, o los 4 últimos dígitos de `dot_completo`."""
    import re
    for c in (lect.get("dot_fecha"), lect.get("dot_completo"), lect.get("dot")):
        if c:
            m = re.findall(r"(?<!\d)(\d{4})(?!\d)", str(c))
            if m:
                return m[-1]
    return None


def _leer(ruta: Path, prompt: str, proveedor: str, modelo: Optional[str]):
    if proveedor == "local":  # plan B sin APIs (D-010): OCR en el portátil, lo hace n3
        try:
            from nivel2 import ocr_local
            r = ocr_local.leer(ruta)
            return {"texto_libre": r.get("texto") or "", "dudas": r.get("avisos") or [],
                    "conf_ocr": r.get("confianza")}, None
        except Exception as e:  # noqa: BLE001
            return None, type(e).__name__
    try:
        lect = llm.pedir_json(prompt, imagenes=[ruta], proveedor=proveedor, modelo=modelo)
        if not isinstance(lect, dict):
            raise llm.LLMError("respuesta no es un objeto JSON")
        return lect, None
    except Exception as e:  # foto mala, sin key, cuota... -> nunca lanza
        return None, type(e).__name__


def _valor(parsed: dict, grupo: str):
    v = tuple(parsed.get(c) for c in GRUPOS[grupo])
    if grupo == "dot":
        d = parsed.get("dot")
        return (d["semana"], d["anyo"]) if d else None
    return v if all(x is not None for x in v[:2]) else None


def _votar(lecturas: list[tuple[dict, dict]]) -> tuple[dict, dict]:
    """lecturas = [(lectura_llm, parsed)]. Devuelve (resultado por grupo, acuerdo por grupo).

    acuerdo: "unanime" | "mayoria" | "uno" (solo una lectura lo vio) | "empate" | "nada"
    """
    elegido, acuerdo = {}, {}
    for g in GRUPOS:
        votos = [(_valor(p, g), p) for _, p in lecturas]
        validos = [(v, p) for v, p in votos if v is not None]
        if not validos:
            elegido[g], acuerdo[g] = None, "nada"
            continue
        cuenta = Counter(v for v, _ in validos)
        (top, n), *resto = cuenta.most_common()
        empate = bool(resto) and resto[0][1] == n
        fuente = next(p for v, p in validos if v == top)  # la primera (A) gana un empate
        elegido[g] = fuente
        if len(cuenta) == 1:
            acuerdo[g] = "unanime" if n >= 2 else "uno"
        else:
            acuerdo[g] = "empate" if empate else "mayoria"
    return elegido, acuerdo


_PESO = {"unanime": 1.0, "mayoria": 0.75, "uno": 0.6, "empate": 0.4, "nada": 0.0}


def leer_flanco(ruta_imagen: str, proveedor: str = "gemini", modelo: str | None = None,
                desempate: bool = True) -> dict:
    ruta = Path(ruta_imagen)
    if not ruta.is_file():
        out = interpretar("")
        out["avisos"] = [f"No se encuentra la imagen: {ruta_imagen}"]
        return out

    lecturas, errores = [], []
    if proveedor == "local":
        # El OCR local ya prueba sus variantes por dentro (recorte, CLAHE, rasante, polar):
        # una sola llamada con el recorte del neumático (~9 s en CPU en vez de ~28 s).
        pares = ((preproceso.recortar(ruta) or ruta, PROMPT_A),)
        desempate = False
    else:
        recorte = preproceso.recortar(ruta) or ruta
        realzada = preproceso.realzar(recorte) or recorte
        pares = ((recorte, PROMPT_A), (realzada, PROMPT_B))
    for img, prompt in pares:
        lect, err = _leer(img, prompt, proveedor, modelo)
        if lect is not None:
            lecturas.append((lect, interpretar(_texto(lect))))
        else:
            errores.append(err)

    def _hace_falta_c() -> bool:
        if len(lecturas) < 2:
            return bool(lecturas) or not errores
        _, ac = _votar(lecturas)
        return any(a in ("empate", "uno", "nada") for a in ac.values())

    if desempate and lecturas and _hace_falta_c():
        polar = preproceso.desenrollar(ruta)
        if polar:
            lect, err = _leer(polar, PROMPT_C, proveedor, modelo)
            if lect is not None:
                lecturas.append((lect, interpretar(_texto(lect))))

    if not lecturas:
        out = interpretar("")
        out["avisos"] = [f"No se pudo leer el flanco ({', '.join(errores)}): repite la foto o "
                         "introduce el código a mano"]
        return out

    elegido, acuerdo = _votar(lecturas)
    out = interpretar("")
    out["avisos"] = []
    for g, campos in GRUPOS.items():
        if elegido[g] is not None:
            for c in campos:
                out[c] = elegido[g].get(c)
            for extra in ("xl", "runflat", "ms", "zr", "indice_carga_doble"):
                if g != "dot" and extra in elegido[g]:
                    out[extra] = elegido[g][extra]

    # Texto leído: medida+servicio · DOT completo · fecha (4 últimos) por separado.
    base = lecturas[0][0]
    medida = " ".join(str(x) for x in (base.get("medida"), base.get("servicio"),
                                       *(base.get("marcas") or [])) if x)
    dot_completo = next((l.get("dot_completo") for l, _ in lecturas if l.get("dot_completo")), None)
    fecha = next((_fecha(l) for l, p in lecturas if p.get("dot") and
                  (p["dot"]["semana"], p["dot"]["anyo"]) == _valor(out, "dot")), None)
    out["texto_leido"] = " · ".join(x for x in (medida, dot_completo,
                                                f"fecha {fecha}" if fecha else None) if x) or None
    out["dot_completo"] = dot_completo
    out["dot_fecha"] = fecha
    marca = next((l.get("marca_modelo") for l, _ in lecturas if l.get("marca_modelo")), None)
    if marca:
        out["marca_modelo"] = marca

    # Avisos y confianza.
    nombres = {"medida": "la medida", "servicio": "carga/velocidad", "dot": "la fecha DOT"}
    for g, a in acuerdo.items():
        if a == "nada":
            out["avisos"].append(f"No se ha podido leer {nombres[g]}: introdúcelo a mano")
        elif a == "empate":
            out["avisos"].append(f"Lecturas distintas de {nombres[g]}: revisar a mano")
        elif a == "uno" and proveedor != "local":
            out["avisos"].append(f"{nombres[g].capitalize()} solo se ha leído una vez: comprobar")
    if out["dot"] and out["dot"]["edad_anyos"] >= 6:
        out["avisos"].append(f"Neumático de {out['dot']['edad_anyos']} años")
    dudas = {d for l, _ in lecturas for d in (l.get("dudas") or [])}
    out["avisos"] += [f"Lectura dudosa: {d}" for d in sorted(dudas)][:3]
    pesos = [_PESO[a] for a in acuerdo.values()]
    if proveedor == "local":  # una sola lectura: grupos leídos × confianza del OCR
        pesos = [0.0 if a == "nada" else 1.0 for a in acuerdo.values()]
    conf = sum(pesos) / len(pesos)
    if proveedor == "local" and isinstance(lecturas[0][0].get("conf_ocr"), (int, float)):
        conf *= max(0.0, min(1.0, float(lecturas[0][0]["conf_ocr"])) ** 0.5)
    if dudas:
        conf -= 0.05
    out["confianza"] = round(max(0.0, min(1.0, conf)), 2)
    out["lecturas"] = len(lecturas)
    out["acuerdo"] = acuerdo
    out["modelo_ia"] = f"{proveedor}:{modelo or 'defecto'}"
    return out
