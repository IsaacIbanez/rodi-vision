"""Level 4 — customer report (contract: docs/CONTRATOS.md → "Nivel 4").

    informe(vehiculo: dict) -> dict

The RULES decide everything (status, warnings, recommendations). The LLM (Gemini, core/llm.py) only
rewrites `resumen_cliente` in plain language from what the rules already decided; without a key or
if it fails, the template is used. Never raises on incomplete data.
Text language: `vehiculo["idioma"]` = "es" (default) | "ca". User-facing texts (TXT) stay ca/es (D-028).
"""
from __future__ import annotations

import concurrent.futures
import datetime as _dt
import os
from typing import Any, Optional

POSICIONES = ("DI", "DD", "TI", "TD")
ZONAS = ("interior", "centro", "exterior")
EJES = {"delantero": ("DI", "DD"), "trasero": ("TI", "TD")}

# Thresholds (Rodi's presentation, slide 8, and the app brief)
LEGAL_MM = 1.6
CAMBIAR_MM = 3.0
PLANIFICAR_MM = 4.0
EDAD_AVISO = 5
EDAD_CAMBIAR = 10
DIF_EJE_MM = 1.5        # tread difference between the two tyres of an axle
DIF_ZONA_MM = 1.0       # difference between grooves of one tyre → irregular wear
MM_MAX_CREIBLE = 9.5    # more than a new tyre: not a credible measurement (bad photo)
CONF_MIN = 0.5          # below this, the N3 measurement is unreliable (e.g. an AI estimate)
# T-141: an ORIENTATIVE depth (Face ID / TrueDepth scan, D-035/D-037: about ±1 mm) gives no verdict when it is
# within this margin of a decision threshold (1.6 mm legal, 3 mm change); far from them it may conclude, labelled.
MARGEN_ORIENTATIVA_MM = 1.0
METODOS_ORIENTATIVOS = ("tof", "truedepth")

_PRIORITY = {"alta": 0, "media": 1, "baja": 2}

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
        "dif_eje": "Diferencia de {d} mm con el otro neumático del eje {eje}",
        "rec_dif_eje": "Los dos neumáticos del eje {eje} están desgastados de forma distinta: igualar el eje y revisar la alineación",
        "rec_medidas_eje": "Las dos ruedas del eje {eje} tienen medidas distintas ({a} y {b}): deben ser iguales",
        "rec_medidas_ejes": "Medidas distintas delante ({a}) y detrás ({b}): comprobar que es la configuración del fabricante",
        "rec_ok": "Neumáticos en buen estado. Volver a revisar en la próxima visita",
        "res_revisados": "Hemos revisado {n} de sus 4 neumáticos.", "res_sin_dibujo": "El dibujo no se ha medido en la recepción: el mecánico lo mide en el taller.",
        "res_ilegal": "Alguno está por debajo del mínimo legal: por su seguridad, no debería circular así.",
        "res_uno": "El {pos} tiene poco dibujo y conviene cambiarlo ya.",
        "res_varios": "{n} tienen poco dibujo y conviene cambiarlos ya.",
        "res_plan": "Todavía están dentro de lo legal, pero conviene planificar el cambio en los próximos meses.",
        "res_ok": "Están en buen estado.", "res_atender": "Hay puntos que atender con prioridad.",
        "poco_fiable": "Medida poco fiable ({mm} mm): repetir la foto del testigo de desgaste", "rec_repetir": "Repetir la foto del dibujo del neumático {pos}", "res_ademas": "Además: ",
        "orientativa": "Medida orientativa con el sensor de profundidad Face ID (±1 mm aprox.)",
        "orientativa_cerca": "{mm} mm está cerca del límite de {lim} mm: sin veredicto, confirmar en el taller",
        "rec_confirmar": "Confirmar el dibujo del neumático {pos} con la foto del testigo de desgaste o en el taller",
        "res_confirmar": "La medida del {n} es orientativa y está cerca de un límite: la confirmamos antes de recomendar nada.",
        "res_confirmar_pl": "Las medidas de los neumáticos {n} son orientativas y están cerca de un límite: las confirmamos antes de recomendar nada.",
        "res_faltan": "No se ha podido medir el dibujo del {pos}.",
        "res_faltan_pl": "No se ha podido medir el dibujo de los neumáticos {pos}.",
        "res_ok_resto": "Los demás están en buen estado.",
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
        "dif_eje": "Diferència de {d} mm amb l'altre pneumàtic de l'eix {eje}",
        "rec_dif_eje": "Els dos pneumàtics de l'eix {eje} estan desgastats de manera diferent: igualar l'eix i revisar l'alineació",
        "rec_medidas_eje": "Les dues rodes de l'eix {eje} tenen mides diferents ({a} i {b}): han de ser iguals",
        "rec_medidas_ejes": "Mides diferents davant ({a}) i darrere ({b}): comprovar que és la configuració del fabricant",
        "rec_ok": "Pneumàtics en bon estat. Tornar a revisar a la propera visita",
        "res_revisados": "Hem revisat {n} dels seus 4 pneumàtics.", "res_sin_dibujo": "El dibuix no s'ha mesurat a la recepció: el mecànic el mesura al taller.",
        "res_ilegal": "N'hi ha algun per sota del mínim legal: per la seva seguretat, no hauria de circular així.",
        "res_uno": "El {pos} té poc dibuix i convé canviar-lo ja.",
        "res_varios": "{n} tenen poc dibuix i convé canviar-los ja.",
        "res_plan": "Encara són dins del límit legal, però convé planificar el canvi en els propers mesos.",
        "res_ok": "Estan en bon estat.", "res_atender": "Hi ha punts a atendre amb prioritat.",
        "poco_fiable": "Mesura poc fiable ({mm} mm): repetir la foto del testimoni de desgast", "rec_repetir": "Repetir la foto del dibuix del pneumàtic {pos}", "res_ademas": "A més: ",
        "orientativa": "Mesura orientativa amb el sensor de profunditat Face ID (±1 mm aprox.)",
        "orientativa_cerca": "{mm} mm és a prop del límit de {lim} mm: sense veredicte, confirmar-ho al taller",
        "rec_confirmar": "Confirmar el dibuix del pneumàtic {pos} amb la foto del testimoni de desgast o al taller",
        "res_confirmar": "La mesura del {n} és orientativa i és a prop d'un límit: la confirmem abans de recomanar res.",
        "res_confirmar_pl": "Les mesures dels pneumàtics {n} són orientatives i són a prop d'un límit: les confirmem abans de recomanar res.",
        "res_faltan": "No s'ha pogut mesurar el dibuix del {pos}.",
        "res_faltan_pl": "No s'ha pogut mesurar el dibuix dels pneumàtics {pos}.",
        "res_ok_resto": "Els altres estan en bon estat.",
        "llm_idioma": "català",
        "zonas_no_vistas": "{zonas}: sense mesura, repetir la foto o comprovar-ho al taller",
        "zonas_txt": {"interior": "interior", "centro": "centre", "exterior": "exterior"}, "y": "i",
        "rec_taller_zonas": "Comprovar al taller el dibuix de les estries que no s'han pogut mesurar",
        "res_diagnostico": "És un diagnòstic ràpid a la recepció: orientatiu, el mecànic ho confirma al taller.",
    },
}


# ------------------------------------------------------------------ basic rules
def estado_por_mm(mm: Optional[float]) -> Optional[str]:
    """Rodi's traffic light: < 1.6 illegal · 1.6–3 change · 3–4 plan · > 4 correct."""
    if mm is None:
        return None
    if mm < LEGAL_MM:
        return "ilegal"
    if mm < CAMBIAR_MM:
        return "cambiar"
    if mm <= PLANIFICAR_MM:
        return "planificar"
    return "correcto"


def _mm(x: float) -> str:
    """1 decimal with a decimal comma (ca/es customer text)."""
    return f"{x:.1f}".replace(".", ",")


def _orientativa(depth: dict) -> bool:
    """Depth from the Face ID scan (D-037: `metodo_usado` tof/truedepth or a `calibracion` block): about ±1 mm."""
    return str(depth.get("metodo_usado") or "") in METODOS_ORIENTATIVOS or bool(depth.get("calibracion"))


def _cerca_de_umbral(mm: float) -> Optional[float]:
    """The decision threshold (1.6 / 3 mm) an orientative reading is too close to, or None."""
    return next((u for u in (LEGAL_MM, CAMBIAR_MM) if abs(mm - u) < MARGEN_ORIENTATIVA_MM), None)


def _to_float(x: Any) -> Optional[float]:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def _zones_of(neum: dict) -> dict[str, float]:
    depth = (neum or {}).get("profundidad") or {}
    mm = depth.get("profundidad_mm") or {}
    return {z: v for z in ZONAS if (v := _to_float(mm.get(z))) is not None}


def edad_anyos(datos: dict, hoy: Optional[_dt.date] = None) -> Optional[float]:
    """Age from the DOT code (week + year). Uses `edad_anyos` if it is already given."""
    dot = (datos or {}).get("dot") or {}
    anyo, semana = dot.get("anyo"), dot.get("semana")
    if anyo:
        hoy = hoy or _dt.date.today()
        try:
            made_on = _dt.date.fromisocalendar(int(anyo), min(max(int(semana or 26), 1), 52), 1)
            return round((hoy - made_on).days / 365.25, 1)
        except ValueError:
            pass
    return _to_float(dot.get("edad_anyos"))


def _tyre_size(datos: dict) -> Optional[tuple]:
    m = tuple((datos or {}).get(k) for k in ("ancho_mm", "perfil_pct", "llanta_pulgadas"))
    return m if all(v is not None for v in m) else None


def _size_text(m: tuple) -> str:
    return f"{m[0]}/{m[1]} R{m[2]:g}" if isinstance(m[2], (int, float)) else f"{m[0]}/{m[1]} R{m[2]}"


def desgaste_irregular(zonas: dict[str, float]) -> Optional[str]:
    """'centro' (over-inflation), 'bordes' (under-inflation), 'interior'/'exterior'
    (alignment) or None. Needs the 3 grooves."""
    if len(zonas) < 3:
        return None
    i, c, e = zonas["interior"], zonas["centro"], zonas["exterior"]
    if abs(i - e) > DIF_ZONA_MM:
        return "interior" if i < e else "exterior"
    edges = (i + e) / 2
    if edges - c > DIF_ZONA_MM:
        return "centro"
    if c - edges > DIF_ZONA_MM:
        return "bordes"
    return None


_IRREGULAR_RECS = {  # wear type → (recommendation code, text key)
    "centro": ("presion", "rec_presion_centro"), "bordes": ("presion", "rec_presion_bordes"),
    "interior": ("alineacion", "rec_alineacion"), "exterior": ("alineacion", "rec_alineacion"),
}


def _as_dict(x: Any) -> dict:
    return x if isinstance(x, dict) else {}


def _clean_tyres(raw: Any) -> dict[str, dict]:
    """Malformed input (strings, lists, nulls where objects are expected) becomes empty objects, so
    the rules never crash on it (T-048/T-068): a tyre without usable data just reads "no measurement"."""
    out: dict[str, dict] = {}
    for pos, tyre in _as_dict(raw).items():
        tyre = _as_dict(tyre)
        data = dict(_as_dict(tyre.get("datos")))
        data["dot"] = _as_dict(data.get("dot"))
        depth = dict(_as_dict(tyre.get("profundidad")))
        depth["profundidad_mm"] = _as_dict(depth.get("profundidad_mm"))
        out[str(pos)] = {"datos": data, "profundidad": depth}
    return out


# ------------------------------------------------------------------ report
def informe(vehiculo: dict, redactar: Optional[bool] = None, hoy: Optional[_dt.date] = None) -> dict:
    """Vehicle report. `redactar`: rewrite the summary with the LLM. Default (D-032, local first):
    only if RODI_N4_LLM=1 and GEMINI_API_KEY is set. `redaccion` in the answer says which text was used:
    "plantilla" (local template) or "llm"."""
    vehiculo = vehiculo or {}
    T = TXT.get(str(vehiculo.get("idioma") or "es"), TXT["es"])
    tyres_in = _clean_tyres(vehiculo.get("neumaticos"))
    out: dict[str, dict] = {}
    recs: dict[str, dict] = {}
    partial_tyres: list[str] = []  # tyres with some groove not measured (D-020/D-023)
    to_confirm: list[str] = []     # orientative depth near a threshold: no verdict (T-141)

    def add_rec(prioridad: str, codigo: str, text: str) -> None:
        if codigo not in recs or _PRIORITY[prioridad] < _PRIORITY[recs[codigo]["prioridad"]]:
            recs[codigo] = {"prioridad": prioridad, "codigo": codigo, "texto": text}

    # --- per tyre
    for p in POSICIONES:
        n = tyres_in.get(p) or {}
        datos = n.get("datos") or {}
        zonas = _zones_of(n)
        mm = round(min(zonas.values()), 1) if zonas else None
        age = edad_anyos(datos, hoy)
        warnings: list[str] = []
        if mm is None:
            warnings.append(T["sin_medida"])
        elif len(zonas) < len(ZONAS):  # D-023: a groove was not measured (failed photo); never invent it
            missing = " ".join([T["zonas_txt"][z] for z in ZONAS if z not in zonas]).replace(" ", f" {T['y']} ")
            warnings.append(T["zonas_no_vistas"].format(zonas=missing).capitalize())
            partial_tyres.append(p)
        conf = _to_float((n.get("profundidad") or {}).get("confianza"))
        reliable = mm is None or (0 <= mm <= MM_MAX_CREIBLE and (conf is None or conf >= CONF_MIN))
        if not reliable:  # no traffic light (let alone green) for a measurement that is not credible
            warnings.append(T["poco_fiable"].format(mm=_mm(mm)))
            add_rec("media", f"repetir_medida_{p}", T["rec_repetir"].format(pos=T[p]))
        orientative_near = False
        if reliable and mm is not None and _orientativa(n.get("profundidad") or {}):
            warnings.append(T["orientativa"])
            limit = _cerca_de_umbral(mm)
            if limit is not None:  # T-141: no "replace now / legal" verdict from a ±1 mm reading near a threshold
                orientative_near = True
                warnings.append(T["orientativa_cerca"].format(mm=_mm(mm), lim=_mm(limit)))
                add_rec("media", f"confirmar_medida_{p}", T["rec_confirmar"].format(pos=T[p]))
        age_int = int(age) if age is not None else None  # completed years, same as N2
        if age is not None and age > EDAD_CAMBIAR:
            warnings.append(T["edad_cambiar"].format(e=age_int, n=EDAD_CAMBIAR))
            add_rec("alta", f"cambiar_edad_{p}", T["rec_edad"].format(pos=T[p], e=age_int))
        elif age is not None and age > EDAD_AVISO:
            warnings.append(T["edad_aviso"].format(e=age_int))
        wear = desgaste_irregular(zonas)
        if wear:
            code, key = _IRREGULAR_RECS[wear]
            warnings.append(T["irregular"].format(txt=T[wear]))
            add_rec("media", f"revisar_{code}", T[key])
        out[p] = {"min_mm": mm, "estado": estado_por_mm(mm) if reliable and not orientative_near else None,
                  "edad_anyos": age, "avisos": warnings}
        if orientative_near:
            to_confirm.append(p)

    # --- per axle
    for eje, (a, b) in EJES.items():
        axle_name = T[eje]
        states = {out[a]["estado"], out[b]["estado"]}
        if "ilegal" in states:
            add_rec("alta", f"cambiar_eje_{eje}", T["rec_ilegal"].format(eje=axle_name))
        elif "cambiar" in states:
            add_rec("alta", f"cambiar_eje_{eje}", T["rec_cambiar"].format(eje=axle_name))
        elif "planificar" in states:
            add_rec("media", f"planificar_eje_{eje}", T["rec_planificar"].format(eje=axle_name))
        min_a, min_b = out[a]["min_mm"], out[b]["min_mm"]
        fiables = out[a]["estado"] is not None and out[b]["estado"] is not None
        if fiables and min_a is not None and min_b is not None and abs(min_a - min_b) > DIF_EJE_MM:
            msg = T["dif_eje"].format(d=_mm(abs(min_a - min_b)), eje=axle_name)
            out[a]["avisos"].append(msg)
            out[b]["avisos"].append(msg)
            add_rec("media", f"diferencia_eje_{eje}", T["rec_dif_eje"].format(eje=axle_name))
        size_a = _tyre_size((tyres_in.get(a) or {}).get("datos"))
        size_b = _tyre_size((tyres_in.get(b) or {}).get("datos"))
        if size_a and size_b and size_a != size_b:
            add_rec("alta", f"medidas_distintas_eje_{eje}",
                T["rec_medidas_eje"].format(eje=axle_name, a=_size_text(size_a), b=_size_text(size_b)))

    # --- between axles
    size_front = _tyre_size((tyres_in.get("DI") or {}).get("datos")) or _tyre_size((tyres_in.get("DD") or {}).get("datos"))
    size_rear = _tyre_size((tyres_in.get("TI") or {}).get("datos")) or _tyre_size((tyres_in.get("TD") or {}).get("datos"))
    if size_front and size_rear and size_front != size_rear:
        add_rec("baja", "medidas_distintas_ejes", T["rec_medidas_ejes"].format(a=_size_text(size_front), b=_size_text(size_rear)))

    if partial_tyres:
        add_rec("baja", "revisar_taller_zonas", T["rec_taller_zonas"])
    if all(s["estado"] == "correcto" for s in out.values()) and not (set(recs) - {"revisar_taller_zonas"}):
        add_rec("baja", "correcto", T["rec_ok"])

    recommendations = sorted(recs.values(), key=lambda r: _PRIORITY[r["prioridad"]])
    summary = _template_summary(out, recommendations, T, to_confirm)
    # D-032 local first: the summary comes from the local ca/es templates unless LLM wording is
    # explicitly enabled (parameter or RODI_N4_LLM=1) and a key is available.
    if redactar is None:
        redactar = os.environ.get("RODI_N4_LLM", "0") == "1" and bool(os.environ.get("GEMINI_API_KEY"))
    wording = "plantilla"
    if redactar:
        rewritten = _llm_rewrite(out, recommendations, summary, T)
        if rewritten:
            summary, wording = rewritten, "llm"
    return {"neumaticos": out, "recomendaciones": recommendations, "resumen_cliente": summary,
            "redaccion": wording}


# ------------------------------------------------------------------ wording
def _pos_list(ps: list[str], T: dict) -> str:
    names = [T[p] for p in ps]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + f" {T['y']} " + names[-1]


def _template_summary(out: dict, recs: list[dict], T: dict, to_confirm: Optional[list[str]] = None) -> str:
    bad = [p for p, s in out.items() if s["estado"] in ("ilegal", "cambiar")]
    illegal = [p for p, s in out.items() if s["estado"] == "ilegal"]
    to_plan = [p for p, s in out.items() if s["estado"] == "planificar"]
    measured = [p for p, s in out.items() if s["min_mm"] is not None]
    # T-203: no depth at all (phone without Face ID) → not "we checked 0 of your 4 tyres"
    parts = [T["res_revisados"].format(n=len(measured)) if measured else T["res_sin_dibujo"]]
    missing = [p for p, s in out.items() if s["min_mm"] is None]
    if missing and measured:  # say which ones were not measured, so "good condition" is not read as all four
        parts.append(T["res_faltan" if len(missing) == 1 else "res_faltan_pl"].format(pos=_pos_list(missing, T)))
    if to_confirm:
        parts.append(T["res_confirmar" if len(to_confirm) == 1 else "res_confirmar_pl"].format(n=_pos_list(to_confirm, T)))
    if illegal:
        parts.append(T["res_ilegal"])
    if bad:
        parts.append(T["res_uno"].format(pos=T[bad[0]]) if len(bad) == 1 else T["res_varios"].format(n=len(bad)))
    elif to_plan:
        parts.append(T["res_plan"])
    elif any(r["prioridad"] == "alta" for r in recs) or any(
            s["estado"] is None and s["min_mm"] is not None and p not in (to_confirm or []) for p, s in out.items()):
        parts.append(T["res_atender"])  # never "good condition" with something urgent or a doubtful measurement
    elif measured:  # "the others" when some wheel is unconfirmed, so the sentence never covers it
        parts.append(T["res_ok_resto"] if to_confirm or missing else T["res_ok"])
    others = [r for r in recs if not r["codigo"].startswith(("cambiar_eje", "planificar_eje", "correcto", "revisar_taller_zonas",
                                                             "confirmar_medida"))]
    if others:
        parts.append(T["res_ademas"] + "; ".join(r["texto"][0].lower() + r["texto"][1:] for r in others) + ".")
    parts.append(T["res_diagnostico"])
    return " ".join(parts)


def _llm_rewrite(out: dict, recs: list[dict], plantilla: str, T: dict) -> Optional[str]:
    try:
        from core import llm
        prompt = (
            f"Eres el recepcionista de un taller. Reescribe este resumen para el cliente en {T['llm_idioma']}, "
            "claro, amable y honesto, en 2-4 frases, sin tecnicismos. NO añadas datos, cifras ni "
            "recomendaciones que no estén aquí; no cambies ninguna decisión. Deja claro que es un diagnóstico rápido en recepción y que el mecánico lo confirma en el taller.\n\n"
            f"Resumen base: {plantilla}\n"
            f"Estado por rueda: { {p: (s['min_mm'], s['estado']) for p, s in out.items()} }\n"
            f"Recomendaciones: {[r['texto'] for r in recs]}\n\nDevuelve solo el texto."
        )
        # Cheap model and a time cap: if the LLM is slow (429 retries…), the template is used.
        future = _POOL.submit(llm.pedir_texto, prompt, modelo=MODELO_REDACCION)
        text = (future.result(timeout=TIEMPO_MAX_LLM_S) or "").strip()
        return text if 20 < len(text) < 800 else None
    except Exception:  # noqa: BLE001 — wording is optional (includes TimeoutError)
        return None


# Summary wording: the worker keeps running in the background if it exceeds the cap (and leaves the
# answer in the LLM cache for next time), but the report does not wait for it.
# 2 s: the report never makes anyone wait longer (T-011). If Gemini is slow (429, retries), the
# template is used and the wording stays cached for the next time the same report is requested.
TIEMPO_MAX_LLM_S = float(os.environ.get("RODI_N4_LLM_TIMEOUT", "2"))
MODELO_REDACCION = os.environ.get("RODI_N4_MODELO", "gemini-3.5-flash-lite")
_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=2)
