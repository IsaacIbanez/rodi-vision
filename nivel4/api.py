"""Nivel 4 — informe para el cliente (contrato: docs/CONTRATOS.md → "Nivel 4").

    informe(vehiculo: dict) -> dict

Las REGLAS deciden todo (estado, avisos, recomendaciones). El LLM (Gemini, core/llm.py) solo
reescribe `resumen_cliente` en lenguaje llano a partir de lo que ya han decidido las reglas;
si no hay key o falla, se usa la plantilla. Nunca lanza por datos incompletos.
"""
from __future__ import annotations

import datetime as _dt
import os
from typing import Any, Optional

POSICIONES = ("DI", "DD", "TI", "TD")
ZONAS = ("interior", "centro", "exterior")
NOMBRE = {"DI": "delantero izquierdo", "DD": "delantero derecho",
          "TI": "trasero izquierdo", "TD": "trasero derecho"}
EJES = {"delantero": ("DI", "DD"), "trasero": ("TI", "TD")}

# Umbrales (presentación de Rodi, slide 8, y brief de app)
LEGAL_MM = 1.6
CAMBIAR_MM = 3.0
PLANIFICAR_MM = 4.0
EDAD_AVISO = 5
EDAD_CAMBIAR = 10
DIF_EJE_MM = 1.5        # diferencia de dibujo entre ruedas del mismo eje
DIF_ZONA_MM = 1.0       # diferencia entre zonas del mismo neumático → desgaste irregular

_PRIORIDAD = {"alta": 0, "media": 1, "baja": 2}


# ------------------------------------------------------------------ reglas básicas
def estado_por_mm(mm: Optional[float]) -> Optional[str]:
    """Semáforo de Rodi: < 1,6 ilegal · 1,6–3 cambiar · 3–4 planificar · > 4 correcto."""
    if mm is None:
        return None
    if mm < LEGAL_MM:
        return "ilegal"
    if mm < CAMBIAR_MM:
        return "cambiar"
    if mm <= PLANIFICAR_MM:
        return "planificar"
    return "correcto"


def _num(x: Any) -> Optional[float]:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def _zonas(neum: dict) -> dict[str, float]:
    prof = (neum or {}).get("profundidad") or {}
    mm = prof.get("profundidad_mm") or {}
    return {z: v for z in ZONAS if (v := _num(mm.get(z))) is not None}


def edad_anyos(datos: dict, hoy: Optional[_dt.date] = None) -> Optional[float]:
    """Edad desde el DOT (semana + año). Usa `edad_anyos` si ya viene calculada."""
    dot = (datos or {}).get("dot") or {}
    anyo, semana = dot.get("anyo"), dot.get("semana")
    if anyo:
        hoy = hoy or _dt.date.today()
        try:
            fab = _dt.date.fromisocalendar(int(anyo), min(max(int(semana or 26), 1), 52), 1)
            return round((hoy - fab).days / 365.25, 1)
        except ValueError:
            pass
    return _num(dot.get("edad_anyos"))


def _medida(datos: dict) -> Optional[tuple]:
    m = tuple((datos or {}).get(k) for k in ("ancho_mm", "perfil_pct", "llanta_pulgadas"))
    return m if all(v is not None for v in m) else None


def _medida_txt(m: tuple) -> str:
    return f"{m[0]}/{m[1]} R{m[2]:g}" if isinstance(m[2], (int, float)) else f"{m[0]}/{m[1]} R{m[2]}"


def desgaste_irregular(zonas: dict[str, float]) -> Optional[str]:
    """'centro' (exceso de presión), 'bordes' (falta de presión), 'interior'/'exterior'
    (alineación) o None. Necesita las 3 zonas."""
    if len(zonas) < 3:
        return None
    i, c, e = zonas["interior"], zonas["centro"], zonas["exterior"]
    if abs(i - e) > DIF_ZONA_MM:
        return "interior" if i < e else "exterior"
    bordes = (i + e) / 2
    if bordes - c > DIF_ZONA_MM:
        return "centro"
    if c - bordes > DIF_ZONA_MM:
        return "bordes"
    return None


_TXT_IRREGULAR = {
    "centro": ("desgaste en el centro", "presion", "Revisar la presión de los neumáticos (desgaste en el centro: exceso de presión)"),
    "bordes": ("desgaste en los dos bordes", "presion", "Revisar la presión de los neumáticos (desgaste en los bordes: falta de presión)"),
    "interior": ("desgaste en el lado interior", "alineacion", "Revisar la alineación (desgaste en un solo lado)"),
    "exterior": ("desgaste en el lado exterior", "alineacion", "Revisar la alineación (desgaste en un solo lado)"),
}


# ------------------------------------------------------------------ informe
def informe(vehiculo: dict, redactar: Optional[bool] = None, hoy: Optional[_dt.date] = None) -> dict:
    """Informe del vehículo. `redactar`: usar el LLM para el resumen (por defecto, si hay
    GEMINI_API_KEY y RODI_N4_LLM != "0")."""
    vehiculo = vehiculo or {}
    neums_in: dict = vehiculo.get("neumaticos") or {}
    salida: dict[str, dict] = {}
    recs: dict[str, dict] = {}

    def rec(prioridad: str, codigo: str, texto: str) -> None:
        if codigo not in recs or _PRIORIDAD[prioridad] < _PRIORIDAD[recs[codigo]["prioridad"]]:
            recs[codigo] = {"prioridad": prioridad, "codigo": codigo, "texto": texto}

    # --- por neumático
    for p in POSICIONES:
        n = neums_in.get(p) or {}
        datos = n.get("datos") or {}
        zonas = _zonas(n)
        mm = round(min(zonas.values()), 1) if zonas else None
        edad = edad_anyos(datos, hoy)
        avisos: list[str] = []
        if mm is None:
            avisos.append("Sin medida de dibujo")
        if edad is not None and edad > EDAD_CAMBIAR:
            avisos.append(f"Tiene {edad:.0f} años: más de {EDAD_CAMBIAR}, hay que cambiarlo aunque tenga dibujo")
            rec("alta", f"cambiar_edad_{p}", f"Cambiar el neumático {NOMBRE[p]} por antigüedad ({edad:.0f} años)")
        elif edad is not None and edad > EDAD_AVISO:
            avisos.append(f"Tiene {edad:.0f} años: revisar grietas y endurecimiento de la goma")
        irr = desgaste_irregular(zonas)
        if irr:
            txt, cod, texto_rec = _TXT_IRREGULAR[irr]
            avisos.append(f"Desgaste irregular: {txt}")
            rec("media", f"revisar_{cod}", texto_rec)
        salida[p] = {"min_mm": mm, "estado": estado_por_mm(mm), "edad_anyos": edad, "avisos": avisos}

    # --- por eje
    for eje, (a, b) in EJES.items():
        ea, eb = salida[a]["estado"], salida[b]["estado"]
        estados = {ea, eb}
        if "ilegal" in estados:
            rec("alta", f"cambiar_eje_{eje}",
                f"Cambiar los neumáticos del eje {eje}: por debajo del mínimo legal (1,6 mm), no se debe circular así")
        elif "cambiar" in estados:
            rec("alta", f"cambiar_eje_{eje}", f"Cambiar los neumáticos del eje {eje}")
        elif "planificar" in estados:
            rec("media", f"planificar_eje_{eje}", f"Planificar el cambio del eje {eje} en los próximos meses")
        ma, mb = salida[a]["min_mm"], salida[b]["min_mm"]
        if ma is not None and mb is not None and abs(ma - mb) > DIF_EJE_MM:
            msg = f"Diferencia de {abs(ma - mb):.1f} mm con el otro neumático del eje {eje}"
            salida[a]["avisos"].append(msg)
            salida[b]["avisos"].append(msg)
            rec("media", f"diferencia_eje_{eje}",
                f"Los dos neumáticos del eje {eje} están desgastados de forma distinta: igualar el eje y revisar la alineación")
        da = _medida((neums_in.get(a) or {}).get("datos"))
        db = _medida((neums_in.get(b) or {}).get("datos"))
        if da and db and da != db:
            rec("alta", f"medidas_distintas_eje_{eje}",
                f"Las dos ruedas del eje {eje} tienen medidas distintas ({_medida_txt(da)} y {_medida_txt(db)}): deben ser iguales")

    # --- entre ejes
    md = _medida((neums_in.get("DI") or {}).get("datos")) or _medida((neums_in.get("DD") or {}).get("datos"))
    mt = _medida((neums_in.get("TI") or {}).get("datos")) or _medida((neums_in.get("TD") or {}).get("datos"))
    if md and mt and md != mt:
        rec("baja", "medidas_distintas_ejes",
            f"Medidas distintas delante ({_medida_txt(md)}) y detrás ({_medida_txt(mt)}): comprobar que es la configuración del fabricante")

    if not recs and all(s["estado"] == "correcto" for s in salida.values()):
        rec("baja", "correcto", "Neumáticos en buen estado. Volver a revisar en la próxima visita")

    recomendaciones = sorted(recs.values(), key=lambda r: _PRIORIDAD[r["prioridad"]])
    resumen = _resumen_plantilla(salida, recomendaciones)
    if redactar is None:
        redactar = bool(os.environ.get("GEMINI_API_KEY")) and os.environ.get("RODI_N4_LLM", "1") != "0"
    if redactar:
        resumen = _redactar_llm(salida, recomendaciones, resumen) or resumen
    return {"neumaticos": salida, "recomendaciones": recomendaciones, "resumen_cliente": resumen}


# ------------------------------------------------------------------ redacción
def _resumen_plantilla(salida: dict, recs: list[dict]) -> str:
    malos = [p for p, s in salida.items() if s["estado"] in ("ilegal", "cambiar")]
    ilegales = [p for p, s in salida.items() if s["estado"] == "ilegal"]
    plan = [p for p, s in salida.items() if s["estado"] == "planificar"]
    medidos = [p for p, s in salida.items() if s["min_mm"] is not None]
    partes = [f"Hemos revisado {len(medidos)} de sus 4 neumáticos."]
    if ilegales:
        partes.append("Alguno está por debajo del mínimo legal: por su seguridad, no debería circular así.")
    if malos:
        partes.append(f"{'El ' + NOMBRE[malos[0]] + ' tiene' if len(malos) == 1 else str(len(malos)) + ' tienen'} poco dibujo y conviene cambiarlo{'s' if len(malos) > 1 else ''} ya.")
    elif plan:
        partes.append("Todavía están dentro de lo legal, pero conviene planificar el cambio en los próximos meses.")
    elif medidos:
        partes.append("Están en buen estado.")
    otras = [r for r in recs if not r["codigo"].startswith(("cambiar_eje", "planificar_eje", "correcto"))]
    if otras:
        partes.append("Además: " + "; ".join(r["texto"][0].lower() + r["texto"][1:] for r in otras) + ".")
    return " ".join(partes)


def _redactar_llm(salida: dict, recs: list[dict], plantilla: str) -> Optional[str]:
    try:
        from core import llm
        prompt = (
            "Eres el recepcionista de un taller. Reescribe este resumen para el cliente en español, "
            "claro, amable y honesto, en 2-4 frases, sin tecnicismos. NO añadas datos, cifras ni "
            "recomendaciones que no estén aquí; no cambies ninguna decisión.\n\n"
            f"Resumen base: {plantilla}\n"
            f"Estado por rueda: { {p: (s['min_mm'], s['estado']) for p, s in salida.items()} }\n"
            f"Recomendaciones: {[r['texto'] for r in recs]}\n\nDevuelve solo el texto."
        )
        texto = (llm.pedir_texto(prompt) or "").strip()
        return texto if 20 < len(texto) < 800 else None
    except Exception:  # noqa: BLE001 — la redacción es opcional
        return None
