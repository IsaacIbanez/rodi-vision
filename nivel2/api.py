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

import os
import re
import threading
import time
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
- dudas: lo que no se lee con seguridad, EN CASTELLANO y en pocas palabras (ej. "último dígito del DOT
  dudoso"); no lo pongas en los otros campos"""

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


# Tope por llamada al LLM (T-033). En la capa gratuita, con límite de peticiones, core.llm reintenta
# con espera creciente y una lectura puede irse a minutos. Pasado el tope se sigue sin esa lectura
# (en `auto` manda el OCR local); la llamada termina en segundo plano y queda en la caché de core.llm.
TOPE_LLM_S = float(os.getenv("RODI_N2_TOPE_LLM_S", "20"))


def _con_tope(fn, segundos: float):
    res: dict = {}

    def correr():
        try:
            res["v"] = fn()
        except Exception as e:  # noqa: BLE001
            res["e"] = e
    hilo = threading.Thread(target=correr, daemon=True)
    hilo.start()
    hilo.join(segundos)
    if hilo.is_alive():
        raise TimeoutError(f"el LLM tarda más de {segundos:.0f} s")
    if "e" in res:
        raise res["e"]
    return res["v"]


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
        lect = _con_tope(lambda: llm.pedir_json(prompt, imagenes=[ruta], proveedor=proveedor,
                                                modelo=modelo), TOPE_LLM_S)
        if not isinstance(lect, dict):
            raise llm.LLMError("respuesta no es un objeto JSON")
        return lect, None
    except Exception as e:  # foto mala, sin key, cuota... -> nunca lanza
        return None, type(e).__name__


def _parsear(lect: dict) -> dict:
    """Texto de la lectura -> postproceso de n3 (confusiones típicas del OCR/LLM) -> parser N1."""
    texto = _texto(lect)
    try:
        from nivel2.postproceso import corregir
        texto = corregir(texto)
    except Exception:  # noqa: BLE001 — si el postproceso falla, se usa el texto tal cual
        pass
    return interpretar(texto)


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

MOTORES = ("local", "barato", "auto", "completo")
MODELO_BARATO = os.getenv("RODI_MODELO_BARATO", "gemini-3.5-flash-lite")
# Coste ESTIMADO por llamada (1 imagen ~1.300 tokens de entrada + ~200 de salida).
COSTE_LLAMADA_EUR = {"lite": 0.0002, "flash": 0.0008, "otro": 0.002}
UMBRAL_AUTO = 0.7
# D-032 (local-first): by default `auto` only calls the cloud when the local OCR is missing or unsure.
# RODI_N2_CONFIRM=1 makes the cheap model also confirm confident local reads (T-027): on Didac's real photos
# that fixes didac_04 (84 % -> 86 % of fields) at ~0.0002 EUR per photo, but it always uses the network.
CONFIRMAR = os.getenv("RODI_N2_CONFIRM", "0") == "1"


def _coste(modelo: Optional[str], llamadas: int) -> float:
    m = (modelo or llm.MODELO_GEMINI).lower()
    k = "lite" if "lite" in m else "flash" if "flash" in m else "otro"
    return round(COSTE_LLAMADA_EUR[k] * llamadas, 5)


def _lecturas_local(ruta: Path) -> tuple[list, list]:
    """El OCR local ya prueba sus variantes por dentro (recorte, CLAHE, rasante, polar):
    una sola llamada con el recorte del neumático (~9 s en CPU)."""
    lect, err = _leer(preproceso.recortar(ruta) or ruta, PROMPT_A, "local", None)
    if lect is None:
        return [], [err]
    return [(lect, _parsear(lect))], []


def _lecturas_llm(ruta: Path, proveedor: str, modelo: Optional[str],
                  desempate: bool) -> tuple[list, list, int]:
    """Lecturas A (recorte) y B (CLAHE); C (desenrollado) si discrepan. -> (lect, err, llamadas)"""
    recorte = preproceso.recortar(ruta) or ruta
    realzada = preproceso.realzar(recorte) or recorte
    lecturas, errores, llamadas = [], [], 0
    for img, prompt in ((recorte, PROMPT_A), (realzada, PROMPT_B)):
        lect, err = _leer(img, prompt, proveedor, modelo)
        llamadas += 1
        if lect is not None:
            lecturas.append((lect, _parsear(lect)))
        else:
            errores.append(err)
            if err == "TimeoutError":
                return lecturas, errores, llamadas  # si una tarda, las demás también: no esperar más
    hace_falta_c = (len(lecturas) == 1 or
                    (len(lecturas) == 2 and any(a in ("empate", "uno", "nada")
                                                for a in _votar(lecturas)[1].values())))
    if desempate and hace_falta_c:
        polar = preproceso.desenrollar(ruta)
        if polar:
            lect, err = _leer(polar, PROMPT_C, proveedor, modelo)
            llamadas += 1
            if lect is not None:
                lecturas.append((lect, _parsear(lect)))
    return lecturas, errores, llamadas


def _componer(lecturas: list, solo_local: bool) -> dict:
    """Vota entre lecturas y monta la respuesta del contrato (sin motor ni coste)."""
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
    base = next((l for l, _ in lecturas if l.get("medida") or l.get("servicio")), lecturas[0][0])
    medida = " ".join(str(x) for x in (base.get("medida"), base.get("servicio"),
                                       *(base.get("marcas") or [])) if x)
    if not medida:
        medida = next((l["texto_libre"] for l, _ in lecturas if l.get("texto_libre")), "")
    dot_completo = next((l.get("dot_completo") for l, _ in lecturas if l.get("dot_completo")), None)
    fecha = None
    for l, p in lecturas:
        if p.get("dot") and (p["dot"]["semana"], p["dot"]["anyo"]) == _valor(out, "dot"):
            fecha = _fecha(l) or f"{p['dot']['semana']:02d}{p['dot']['anyo'] % 100:02d}"
            break
    out["texto_leido"] = " · ".join(x for x in (medida, dot_completo,
                                                f"fecha {fecha}" if fecha else None) if x) or None
    out["dot_completo"] = dot_completo
    out["dot_fecha"] = fecha
    marca = next((l.get("marca_modelo") for l, _ in lecturas if l.get("marca_modelo")), None)
    if marca:
        out["marca_modelo"] = marca

    nombres = {"medida": "la medida", "servicio": "carga/velocidad", "dot": "la fecha DOT"}
    for g, a in acuerdo.items():
        if a == "nada":
            out["avisos"].append(f"No se ha podido leer {nombres[g]}: introdúcelo a mano")
        elif a == "empate":
            out["avisos"].append(f"Lecturas distintas de {nombres[g]}: revisar a mano")
        elif a == "uno" and not solo_local:
            out["avisos"].append(f"{nombres[g].capitalize()} solo se ha leído una vez: comprobar")
    if out["dot"] and out["dot"]["edad_anyos"] >= 6:
        out["avisos"].append(f"Neumático de {out['dot']['edad_anyos']} años")
    # Las dudas del OCR local sobran si además hay lecturas del LLM (ya las ha resuelto).
    hay_llm = any("conf_ocr" not in l for l, _ in lecturas)
    dudas = {d for l, _ in lecturas for d in (l.get("dudas") or [])
             if not (hay_llm and "conf_ocr" in l)}
    # T-067: las dudas del LLM solo se enseñan si algo no se ha validado (si la medida, la carga y el DOT
    # coinciden entre lecturas, un "no se ve la medida" contradice lo que ve el recepcionista), y nunca
    # en inglés (los modelos a veces contestan en inglés aunque se les pida castellano).
    validado = all(a in ("unanime", "mayoria") for a in acuerdo.values())
    ingles = re.compile(r"\b(the|is|are|not|partially|visible|obscured|unclear|cannot|code)\b", re.I)
    dudas = {d for d in dudas if not ingles.search(str(d))}
    if not validado:
        out["avisos"] += [f"Lectura dudosa: {d}" for d in sorted(dudas)][:2]
    if solo_local:  # una sola lectura: grupos leídos × confianza del OCR
        pesos = [0.0 if a == "nada" else 1.0 for a in acuerdo.values()]
    else:
        pesos = [_PESO[a] for a in acuerdo.values()]
    conf = sum(pesos) / len(pesos)
    conf_ocr = lecturas[0][0].get("conf_ocr")
    if solo_local and isinstance(conf_ocr, (int, float)):
        conf *= max(0.0, min(1.0, float(conf_ocr))) ** 0.5
    if dudas and not solo_local:
        conf -= 0.05
    out["confianza"] = round(max(0.0, min(1.0, conf)), 2)
    out["lecturas"] = len(lecturas)
    out["acuerdo"] = acuerdo
    return out


def _sin_lectura(avisos: list[str]) -> dict:
    out = interpretar("")
    out["avisos"] = avisos
    return out


def leer_flanco(ruta_imagen: str, motor: str = "auto", modelo: str | None = None,
                proveedor: str = "gemini", desempate: bool = True) -> dict:
    """Foto del flanco -> datos del neumático (D-014).

    motor: "local" (OCR en CPU, sin internet, 0 €) · "barato" (Gemini Flash-Lite) ·
    "auto" (local y, si no valida o confianza < 0,7, también barato y voto) ·
    "completo" (Gemini por defecto, el más preciso). `proveedor="local"` = motor local.
    La respuesta añade `motor_usado`, `coste_estimado_eur` y `tiempo_s`.
    """
    t0 = time.perf_counter()
    if proveedor == "local":
        motor = "local"
    if motor not in MOTORES:
        motor = "auto"
    ruta = Path(ruta_imagen)
    if not ruta.is_file():
        return _sin_lectura([f"No se encuentra la imagen: {ruta_imagen}"])
    if preproceso._leer(ruta) is None:  # no es una imagen: no se gasta nada en el LLM
        out = _sin_lectura(["El archivo no es una imagen legible: repite la foto"])
        out.update(motor_usado="ninguno", coste_estimado_eur=0.0,
                   tiempo_s=round(time.perf_counter() - t0, 1))
        return out

    lecturas, errores, llamadas, usado = [], [], 0, []
    modelo_llm = None
    if motor in ("local", "auto"):
        lect, err = _lecturas_local(ruta)
        lecturas += lect
        errores += err
        usado.append("local")
    if motor == "auto" and lecturas:
        prov = _componer(lecturas, solo_local=True)
        local_ok = prov["confianza"] >= UMBRAL_AUTO and all(a != "nada" for a in prov["acuerdo"].values())
        if local_ok and not CONFIRMAR:
            motor = "local"  # D-032 local-first: the cloud is only a fallback
        elif local_ok:
            # El local parece seguro, pero con fotos reales su confianza engaña (T-027): una sola
            # llamada barata lo confirma. Si coinciden, listo; si no, lectura barata completa y voto.
            # Sin red (falla la llamada) manda el local.
            recorte = preproceso.recortar(ruta) or ruta
            lect, err = _leer(recorte, PROMPT_A, "gemini", modelo or MODELO_BARATO)
            if lect is None:
                motor = "local"
                errores.append(err)
            else:
                llamadas += 1
                lecturas.append((lect, _parsear(lect)))
                if all(a == "unanime" for a in _votar(lecturas)[1].values()):
                    motor = "local"  # confirmado: no hace falta más
                    modelo_llm = modelo or MODELO_BARATO
                    usado.append("barato")
                else:
                    lecturas.pop()  # la A se repite (sale de la caché) dentro de la lectura completa
                    llamadas -= 1
    if motor in ("barato", "auto", "completo"):
        barato = motor in ("barato", "auto")
        modelo_llm = modelo or (MODELO_BARATO if barato else None)
        lect, err, n = _lecturas_llm(ruta, "gemini" if barato else proveedor, modelo_llm, desempate)
        lecturas += lect
        errores += err
        llamadas += n
        usado.append("barato" if barato else "completo")

    if not lecturas:
        motivo = ", ".join(e for e in errores if e)
        out = _sin_lectura([f"No se pudo leer el flanco ({motivo}): repite la foto o "
                            "introduce el código a mano"])
    else:
        out = _componer(lecturas, solo_local=(usado == ["local"]))
        if usado == ["local", "barato"] and llamadas == 1:
            out["confirmado"] = True  # el barato ha confirmado la lectura local
    if "TimeoutError" in errores:
        out["avisos"].append(f"La IA en la nube tarda más de {TOPE_LLM_S:.0f} s (límite de peticiones): "
                             "se usa lo leído hasta ahora; revisa la medida")
    out["motor_usado"] = "+".join(usado)
    out["coste_estimado_eur"] = _coste(modelo_llm, llamadas) if llamadas else 0.0
    out["tiempo_s"] = round(time.perf_counter() - t0, 1)
    if llamadas:
        out["modelo_ia"] = f"{'gemini' if 'barato' in usado else proveedor}:{modelo_llm or 'defecto'}"
    return out
