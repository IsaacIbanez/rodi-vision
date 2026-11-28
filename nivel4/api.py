"""Nivel 4 — informe para el cliente (contrato: docs/CONTRATOS.md → "Nivel 4").

    informe(vehiculo: dict) -> dict

Las REGLAS deciden todo (estado, avisos, recomendaciones). El LLM (Gemini, core/llm.py) solo
reescribe `resumen_cliente` en lenguaje llano a partir de lo que ya han decidido las reglas;
si no hay key o falla, se usa la plantilla. Nunca lanza por datos incompletos.
Idioma de los textos: `vehiculo["idioma"]` = "es" (por defecto) | "ca".
"""
from __future__ import annotations

import concurrent.futures
import datetime as _dt
import os
from typing import Any, Optional

POSICIONES = ("DI", "DD", "TI", "TD")
ZONAS = ("interior", "centro", "exterior")
EJES = {"delantero": ("DI", "DD"), "trasero": ("TI", "TD")}

# Umbrales (presentación de Rodi, slide 8, y brief de app)
LEGAL_MM = 1.6
CAMBIAR_MM = 3.0
PLANIFICAR_MM = 4.0
EDAD_AVISO = 5
EDAD_CAMBIAR = 10
DIF_EJE_MM = 1.5        # diferencia de dibujo entre ruedas del mismo eje
DIF_ZONA_MM = 1.0
MM_MAX_CREIBLE = 9.5    # más que un neumático nuevo: la medida no es creíble (foto mala)
CONF_MIN = 0.5          # por debajo, la medida del N3 es poco fiable (p. ej. IA sin moneda)       # diferencia entre zonas del mismo neumático → desgaste irregular

_PRIORIDAD = {"alta": 0, "media": 1, "baja": 2}

TXT: dict[str, dict[str, str]] = {
    "es": {
        "DI": "delantero izquierdo", "DD": "delantero derecho", "TI": "trasero izquierdo", "TD": "trasero derecho",
        "delantero": "delantero", "trasero": "trasero",
        "sin_medida": "Sin medida de dibujo",
        "edad_cambiar": "Tiene {e} años: más de {n}, hay que cambiarlo aunque tenga dibujo",
        "rec_edad": "Cambiar el neumático {pos} por antigüedad ({e} años)",
        "edad_aviso": "Tiene {e} años: revisar grietas y endurecimiento de la goma",
        "irregular": "Desgaste irregular: {txt}",
        "centro": "desgaste en el centro", "bordes": "desgaste en los dos bordes",
        "interior": "desgaste en el lado interior", "exterior": "desgaste en el lado exterior",
        "rec_presion_centro": "Revisar la presión de los neumáticos (desgaste en el centro: exceso de presión)",
        "rec_presion_bordes": "Revisar la presión de los neumáticos (desgaste en los bordes: falta de presión)",
        "rec_alineacion": "Revisar la alineación (desgaste en un solo lado)",
        "rec_ilegal": "Cambiar los neumáticos del eje {eje}: por debajo del mínimo legal (1,6 mm), no se debe circular así",
        "rec_cambiar": "Cambiar los neumáticos del eje {eje}",
        "rec_planificar": "Planificar el cambio del eje {eje} en los próximos meses",
        "dif_eje": "Diferencia de {d:.1f} mm con el otro neumático del eje {eje}",
        "rec_dif_eje": "Los dos neumáticos del eje {eje} están desgastados de forma distinta: igualar el eje y revisar la alineación",
        "rec_medidas_eje": "Las dos ruedas del eje {eje} tienen medidas distintas ({a} y {b}): deben ser iguales",
        "rec_medidas_ejes": "Medidas distintas delante ({a}) y detrás ({b}): comprobar que es la configuración del fabricante",
        "rec_ok": "Neumáticos en buen estado. Volver a revisar en la próxima visita",
        "res_revisados": "Hemos revisado {n} de sus 4 neumáticos.",
        "res_ilegal": "Alguno está por debajo del mínimo legal: por su seguridad, no debería circular así.",
        "res_uno": "El {pos} tiene poco dibujo y conviene cambiarlo ya.",
        "res_varios": "{n} tienen poco dibujo y conviene cambiarlos ya.",
        "res_plan": "Todavía están dentro de lo legal, pero conviene planificar el cambio en los próximos meses.",
        "res_ok": "Están en buen estado.", "res_atender": "Hay puntos que atender con prioridad.",
        "poco_fiable": "Medida poco fiable ({mm:.1f} mm): repetir la foto con la moneda", "rec_repetir": "Repetir la foto del dibujo del neumático {pos}", "res_ademas": "Además: ",
        "llm_idioma": "español",
        "zonas_no_vistas": "{zonas}: sin medida, repetir la foto o comprobar en el taller",
        "zonas_txt": {"interior": "interior", "centro": "centro", "exterior": "exterior"}, "y": "y",
        "rec_taller_zonas": "Comprobar en el taller el dibujo de las estrías que no se han podido medir",
        "res_diagnostico": "Es un diagnóstico rápido en recepción: orientativo, el mecánico lo confirma en el taller.",
    },
    "ca": {
        "DI": "davanter esquerre", "DD": "davanter dret", "TI": "posterior esquerre", "TD": "posterior dret",
        "delantero": "davanter", "trasero": "posterior",
        "sin_medida": "Sense mesura del dibuix",
        "edad_cambiar": "Té {e} anys: més de {n}, cal canviar-lo encara que tingui dibuix",
        "rec_edad": "Canviar el pneumàtic {pos} per antiguitat ({e} anys)",
        "edad_aviso": "Té {e} anys: revisar esquerdes i enduriment de la goma",
        "irregular": "Desgast irregular: {txt}",
        "centro": "desgast al centre", "bordes": "desgast a les dues vores",
        "interior": "desgast al costat interior", "exterior": "desgast al costat exterior",
        "rec_presion_centro": "Revisar la pressió dels pneumàtics (desgast al centre: excés de pressió)",
        "rec_presion_bordes": "Revisar la pressió dels pneumàtics (desgast a les vores: manca de pressió)",
        "rec_alineacion": "Revisar l'alineació (desgast en un sol costat)",
        "rec_ilegal": "Canviar els pneumàtics de l'eix {eje}: per sota del mínim legal (1,6 mm), no s'hi ha de circular",
        "rec_cambiar": "Canviar els pneumàtics de l'eix {eje}",
        "rec_planificar": "Planificar el canvi de l'eix {eje} en els propers mesos",
        "dif_eje": "Diferència de {d:.1f} mm amb l'altre pneumàtic de l'eix {eje}",
        "rec_dif_eje": "Els dos pneumàtics de l'eix {eje} estan desgastats de manera diferent: igualar l'eix i revisar l'alineació",
        "rec_medidas_eje": "Les dues rodes de l'eix {eje} tenen mides diferents ({a} i {b}): han de ser iguals",
        "rec_medidas_ejes": "Mides diferents davant ({a}) i darrere ({b}): comprovar que és la configuració del fabricant",
        "rec_ok": "Pneumàtics en bon estat. Tornar a revisar a la propera visita",
        "res_revisados": "Hem revisat {n} dels seus 4 pneumàtics.",
        "res_ilegal": "N'hi ha algun per sota del mínim legal: per la seva seguretat, no hauria de circular així.",
        "res_uno": "El {pos} té poc dibuix i convé canviar-lo ja.",
        "res_varios": "{n} tenen poc dibuix i convé canviar-los ja.",
        "res_plan": "Encara són dins del límit legal, però convé planificar el canvi en els propers mesos.",
        "res_ok": "Estan en bon estat.", "res_atender": "Hi ha punts a atendre amb prioritat.",
        "poco_fiable": "Mesura poc fiable ({mm:.1f} mm): repetir la foto amb la moneda", "rec_repetir": "Repetir la foto del dibuix del pneumàtic {pos}", "res_ademas": "A més: ",
        "llm_idioma": "català",
        "zonas_no_vistas": "{zonas}: sense mesura, repetir la foto o comprovar-ho al taller",
        "zonas_txt": {"interior": "interior", "centro": "centre", "exterior": "exterior"}, "y": "i",
        "rec_taller_zonas": "Comprovar al taller el dibuix de les estries que no s'han pogut mesurar",
        "res_diagnostico": "És un diagnòstic ràpid a la recepció: orientatiu, el mecànic ho confirma al taller.",
    },
}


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


_IRREGULAR = {  # tipo → (código de recomendación, clave de texto)
    "centro": ("presion", "rec_presion_centro"), "bordes": ("presion", "rec_presion_bordes"),
    "interior": ("alineacion", "rec_alineacion"), "exterior": ("alineacion", "rec_alineacion"),
}


# ------------------------------------------------------------------ informe
def informe(vehiculo: dict, redactar: Optional[bool] = None, hoy: Optional[_dt.date] = None) -> dict:
    """Informe del vehículo. `redactar`: usar el LLM para el resumen (por defecto, si hay
    GEMINI_API_KEY y RODI_N4_LLM != "0")."""
    vehiculo = vehiculo or {}
    T = TXT.get(vehiculo.get("idioma") or "es", TXT["es"])
    neums_in: dict = vehiculo.get("neumaticos") or {}
    salida: dict[str, dict] = {}
    recs: dict[str, dict] = {}
    parciales: list[str] = []  # neumáticos con alguna zona sin medir (D-020)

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
            avisos.append(T["sin_medida"])
        elif len(zonas) < len(ZONAS):  # D-023: alguna estría sin medir (foto fallida); no se inventa
            faltan = " ".join([T["zonas_txt"][z] for z in ZONAS if z not in zonas]).replace(" ", f" {T['y']} ")
            avisos.append(T["zonas_no_vistas"].format(zonas=faltan).capitalize())
            parciales.append(p)
        conf = _num((n.get("profundidad") or {}).get("confianza"))
        fiable = mm is None or (mm <= MM_MAX_CREIBLE and (conf is None or conf >= CONF_MIN))
        if not fiable:  # no se da semáforo (y menos verde) con una medida que no es creíble
            avisos.append(T["poco_fiable"].format(mm=mm))
            rec("media", f"repetir_medida_{p}", T["rec_repetir"].format(pos=T[p]))
        e_txt = int(edad) if edad is not None else None  # años cumplidos, igual que el N2
        if edad is not None and edad > EDAD_CAMBIAR:
            avisos.append(T["edad_cambiar"].format(e=e_txt, n=EDAD_CAMBIAR))
            rec("alta", f"cambiar_edad_{p}", T["rec_edad"].format(pos=T[p], e=e_txt))
        elif edad is not None and edad > EDAD_AVISO:
            avisos.append(T["edad_aviso"].format(e=e_txt))
        irr = desgaste_irregular(zonas)
        if irr:
            cod, clave = _IRREGULAR[irr]
            avisos.append(T["irregular"].format(txt=T[irr]))
            rec("media", f"revisar_{cod}", T[clave])
        salida[p] = {"min_mm": mm, "estado": estado_por_mm(mm) if fiable else None, "edad_anyos": edad, "avisos": avisos}

    # --- por eje
    for eje, (a, b) in EJES.items():
        ej = T[eje]
        estados = {salida[a]["estado"], salida[b]["estado"]}
        if "ilegal" in estados:
            rec("alta", f"cambiar_eje_{eje}", T["rec_ilegal"].format(eje=ej))
        elif "cambiar" in estados:
            rec("alta", f"cambiar_eje_{eje}", T["rec_cambiar"].format(eje=ej))
        elif "planificar" in estados:
            rec("media", f"planificar_eje_{eje}", T["rec_planificar"].format(eje=ej))
        ma, mb = salida[a]["min_mm"], salida[b]["min_mm"]
        fiables = salida[a]["estado"] is not None and salida[b]["estado"] is not None
        if fiables and ma is not None and mb is not None and abs(ma - mb) > DIF_EJE_MM:
            msg = T["dif_eje"].format(d=abs(ma - mb), eje=ej)
            salida[a]["avisos"].append(msg)
            salida[b]["avisos"].append(msg)
            rec("media", f"diferencia_eje_{eje}", T["rec_dif_eje"].format(eje=ej))
        da = _medida((neums_in.get(a) or {}).get("datos"))
        db = _medida((neums_in.get(b) or {}).get("datos"))
        if da and db and da != db:
            rec("alta", f"medidas_distintas_eje_{eje}",
                T["rec_medidas_eje"].format(eje=ej, a=_medida_txt(da), b=_medida_txt(db)))

    # --- entre ejes
    md = _medida((neums_in.get("DI") or {}).get("datos")) or _medida((neums_in.get("DD") or {}).get("datos"))
    mt = _medida((neums_in.get("TI") or {}).get("datos")) or _medida((neums_in.get("TD") or {}).get("datos"))
    if md and mt and md != mt:
        rec("baja", "medidas_distintas_ejes", T["rec_medidas_ejes"].format(a=_medida_txt(md), b=_medida_txt(mt)))

    if parciales:
        rec("baja", "revisar_taller_zonas", T["rec_taller_zonas"])
    if all(s["estado"] == "correcto" for s in salida.values()) and not (set(recs) - {"revisar_taller_zonas"}):
        rec("baja", "correcto", T["rec_ok"])

    recomendaciones = sorted(recs.values(), key=lambda r: _PRIORIDAD[r["prioridad"]])
    resumen = _resumen_plantilla(salida, recomendaciones, T)
    if redactar is None:
        redactar = bool(os.environ.get("GEMINI_API_KEY")) and os.environ.get("RODI_N4_LLM", "1") != "0"
    if redactar:
        resumen = _redactar_llm(salida, recomendaciones, resumen, T) or resumen
    return {"neumaticos": salida, "recomendaciones": recomendaciones, "resumen_cliente": resumen}


# ------------------------------------------------------------------ redacción
def _resumen_plantilla(salida: dict, recs: list[dict], T: dict) -> str:
    malos = [p for p, s in salida.items() if s["estado"] in ("ilegal", "cambiar")]
    ilegales = [p for p, s in salida.items() if s["estado"] == "ilegal"]
    plan = [p for p, s in salida.items() if s["estado"] == "planificar"]
    medidos = [p for p, s in salida.items() if s["min_mm"] is not None]
    partes = [T["res_revisados"].format(n=len(medidos))]
    if ilegales:
        partes.append(T["res_ilegal"])
    if malos:
        partes.append(T["res_uno"].format(pos=T[malos[0]]) if len(malos) == 1 else T["res_varios"].format(n=len(malos)))
    elif plan:
        partes.append(T["res_plan"])
    elif any(r["prioridad"] == "alta" for r in recs) or any(s["estado"] is None and s["min_mm"] is not None for s in salida.values()):
        partes.append(T["res_atender"])  # nunca "buen estado" con algo urgente o una medida dudosa
    elif medidos:
        partes.append(T["res_ok"])
    otras = [r for r in recs if not r["codigo"].startswith(("cambiar_eje", "planificar_eje", "correcto", "revisar_taller_zonas"))]
    if otras:
        partes.append(T["res_ademas"] + "; ".join(r["texto"][0].lower() + r["texto"][1:] for r in otras) + ".")
    partes.append(T["res_diagnostico"])
    return " ".join(partes)


def _redactar_llm(salida: dict, recs: list[dict], plantilla: str, T: dict) -> Optional[str]:
    try:
        from core import llm
        prompt = (
            f"Eres el recepcionista de un taller. Reescribe este resumen para el cliente en {T['llm_idioma']}, "
            "claro, amable y honesto, en 2-4 frases, sin tecnicismos. NO añadas datos, cifras ni "
            "recomendaciones que no estén aquí; no cambies ninguna decisión. Deja claro que es un diagnóstico rápido en recepción y que el mecánico lo confirma en el taller.\n\n"
            f"Resumen base: {plantilla}\n"
            f"Estado por rueda: { {p: (s['min_mm'], s['estado']) for p, s in salida.items()} }\n"
            f"Recomendaciones: {[r['texto'] for r in recs]}\n\nDevuelve solo el texto."
        )
        # Modelo barato y tope de tiempo: si el LLM tarda (reintentos por 429…), se usa la plantilla.
        hilo = _POOL.submit(llm.pedir_texto, prompt, modelo=MODELO_REDACCION)
        texto = (hilo.result(timeout=TIEMPO_MAX_LLM_S) or "").strip()
        return texto if 20 < len(texto) < 800 else None
    except Exception:  # noqa: BLE001 — la redacción es opcional (incluye TimeoutError)
        return None


# Redacción del resumen: el hilo sigue en segundo plano si se pasa del tope (y deja la respuesta
# en la caché del LLM para la próxima vez), pero el informe no lo espera.
# 2 s: el informe nunca hace esperar más (T-011). Si Gemini tarda (429, reintentos), sale la
# plantilla y la redacción queda en la caché para la siguiente vez que se pida el mismo informe.
TIEMPO_MAX_LLM_S = float(os.environ.get("RODI_N4_LLM_TIMEOUT", "2"))
MODELO_REDACCION = os.environ.get("RODI_N4_MODELO", "gemini-3.5-flash-lite")
_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=2)
