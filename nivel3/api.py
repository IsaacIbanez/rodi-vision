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
# D-023: se miden las 3 estrías (una foto por estría). Enfoque D-020: diagnóstico rápido, lo confirma el mecánico.
NOTA_MECANICO = "Diagnóstico rápido en recepción: orientativo, lo confirma el mecánico."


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


def _rasante(rutas):
    from nivel3 import rasante
    return rasante.medir(rutas)


CALIBRACION_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calibracion.json")


def _calibracion() -> dict:
    """{metodo: {"a": pendiente, "b": sesgo}} ajustado por `evaluar --calibrar`. mm' = a·mm + b."""
    try:
        import json
        with open(CALIBRACION_JSON, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _aplica_cal(metodo: str, prof: dict, cal: dict | None = None) -> dict:
    c = (cal if cal is not None else _calibracion()).get(metodo)
    if not c:
        return prof
    a, b = float(c.get("a", 1.0)), float(c.get("b", 0.0))
    return {z: (max(0.0, a * v + b) if v is not None else None) for z, v in prof.items()}


def _combo(rutas):
    """Media ponderada por confianza de los candidatos (cada uno ya calibrado).

    RODI_N3_COMBO elige cuáles (por defecto moneda,rasante,llm). Un candidato que falla o
    devuelve null en una zona no cuenta en esa zona. La confianza final premia el acuerdo.
    """
    nombres = [n.strip() for n in os.environ.get("RODI_N3_COMBO", "moneda,rasante,llm").split(",")]
    cal = _calibracion()
    votos = {z: [] for z in ZONAS}  # z -> [(mm, peso)]
    avisos = []
    for n in nombres:
        fn = METODOS.get(n)
        if fn is None or fn is _combo:
            continue
        try:
            r = fn(rutas)
        except Exception:  # noqa: BLE001
            continue
        conf = float(r.get("confianza") or 0.0)
        prof = _aplica_cal(n, dict(r.get("profundidad_mm") or {}), cal)
        for z in ZONAS:
            if prof.get(z) is not None and conf > 0:
                votos[z].append((float(prof[z]), conf))
        avisos += [a for a in (r.get("avisos") or []) if a not in avisos and "no disponible" not in a]
    prof, confs = {}, []
    for z in ZONAS:
        vs = votos[z]
        if not vs:
            prof[z] = None
            continue
        w = sum(p for _, p in vs)
        m = sum(v * p for v, p in vs) / w
        prof[z] = m
        dispersion = max(v for v, _ in vs) - min(v for v, _ in vs)
        acuerdo = 1.0 if len(vs) == 1 else max(0.3, 1.0 - dispersion / 2.0)  # 2 mm de desacuerdo → 0
        confs.append(min(1.0, max(p for _, p in vs) * acuerdo + 0.1 * (len(vs) - 1)))
        if len(vs) > 1 and dispersion > 1.5:
            aviso = f"Los métodos discrepan {dispersion:.1f} mm en la zona {z}: revisa la medida."
            avisos.append(aviso)
    return {"profundidad_mm": prof, "confianza": mean_or0(confs), "avisos": avisos, "_calibrado": True}


def mean_or0(xs):
    return sum(xs) / len(xs) if xs else 0.0


def _mm_txt(v: float) -> str:
    return f"{v:.1f}".replace(".", ",") + " mm"


def _mm_txt(v: float) -> str:
    return f"{v:.1f}".replace(".", ",") + " mm"


def _explicar(prof: dict, n_fotos: int, n_ok: int, como: str) -> str:
    vals = {z: v for z, v in prof.items() if v is not None}
    if not vals:
        return "No se ha podido medir: falta la moneda en la foto."
    txt = f"Medido con {como} en {n_ok} de {n_fotos} foto(s)."
    if len(set(round(v, 1) for v in vals.values())) > 1:
        z, v = min(vals.items(), key=lambda kv: kv[1])
        txt += f" Estría más gastada: {z} ({_mm_txt(v)})."
    return txt + " " + NOTA_MECANICO


def _anotar(fotos: list[dict]) -> str | None:
    from nivel3 import anotar
    n = len(fotos)
    etiquetas = ["banda"] if n == 1 else list(ZONAS[:n])
    return anotar.componer(fotos, etiquetas)


def _plantilla(rutas):
    """T-026: plantilla con 2 ArUco + moneda de pie en la ranura. Si en ninguna foto se ven los ArUco,
    devuelve None (el que llama cae a la moneda sola)."""
    from nivel3 import plantilla_medir
    r = plantilla_medir.medir(rutas)
    fotos = r.pop("_fotos", [])
    if not any(f is not None for f in fotos):
        return None
    prof = _aplica_cal("plantilla", dict(r.get("profundidad_mm") or {}))
    cal = _calibracion().get("plantilla") or {}
    a_, b_ = float(cal.get("a", 1.0)), float(cal.get("b", 0.0))
    vinetas = [{"img": (f or {}).get("img"), "plantilla": f, "ruta": rr,
                "mm": (max(0.0, a_ * f["mm"] + b_) if f and f.get("mm") is not None else None)}
               for f, rr in zip(fotos, rutas)]
    n_ok = sum(v["mm"] is not None for v in vinetas)
    r.update({"profundidad_mm": prof, "_calibrado": True, "metodo_usado": "plantilla",
              "explicacion": _explicar(prof, len(fotos), n_ok, "la plantilla de 2 marcas ArUco (la profundidad "
                                       "es lo que la moneda de 23,25 mm no sobresale de la tarjeta)") if n_ok else
              "Se ve la plantilla pero no se ha podido medir la moneda.",
              "anotada": _anotar(vinetas)})
    return r


def _auto(rutas):
    """Método de la demo (D-013/D-016): plantilla ArUco si se ve (T-026); si no, moneda sola; si no hay
    moneda en ninguna foto y hay LLM, estimación por IA marcada como tal (nunca un valor fijo)."""
    from nivel3 import moneda
    if os.environ.get("RODI_N3_PLANTILLA", "1") != "0":
        try:
            rp = _plantilla(rutas)
        except Exception:  # noqa: BLE001 — si la plantilla falla, la moneda sola sigue
            rp = None
        if rp is not None and any(v is not None for v in rp["profundidad_mm"].values()):
            return rp
    r = moneda.medir(rutas)
    fotos = r.pop("_fotos", [])
    prof = _aplica_cal("moneda", dict(r.get("profundidad_mm") or {}))
    cal = _calibracion().get("moneda") or {}
    a_, b_ = float(cal.get("a", 1.0)), float(cal.get("b", 0.0))
    for f in fotos:
        if f["mm"] is not None:
            f["mm"] = max(0.0, a_ * f["mm"] + b_)
    n_ok = sum(f["mm"] is not None for f in fotos)
    r.update({"profundidad_mm": prof, "_calibrado": True, "metodo_usado": "moneda",
              "explicacion": _explicar(prof, len(fotos), n_ok, "la moneda de 1 € (la profundidad es lo que la "
                                       "banda tapa de la moneda)"),
              "anotada": _anotar(fotos)})
    if n_ok == 0:
        try:
            from core import llm as _core_llm
            hay_llm = _core_llm.disponible() and os.environ.get("RODI_N3_SIN_LLM") != "1"
        except Exception:  # noqa: BLE001
            hay_llm = False
        if hay_llm:
            d = _llm(rutas)
            if any(v is not None for v in (d.get("profundidad_mm") or {}).values()):
                r["profundidad_mm"] = _aplica_cal("llm", d["profundidad_mm"])
                r["confianza"] = min(0.4, float(d.get("confianza") or 0.0))
                r["avisos"] = list(r.get("avisos") or []) + [
                    "Medida estimada por IA sin moneda (menos precisa): para medir bien, repite con la moneda."]
                r["explicacion"] = "Sin moneda en la foto: estimación del dibujo por IA de visión (orientativa)."
    return r


METODOS = {"base": _base, "moneda": _moneda, "llm": _llm, "rasante": _rasante, "combo": _combo,
           "auto": _auto, "plantilla": lambda rutas: _plantilla(rutas) or {"profundidad_mm": {}, "confianza": 0.0,
           "avisos": ["No veo la plantilla (los 2 cuadros ArUco): que salgan enteros."]}}
METODO_POR_DEFECTO = os.environ.get("RODI_N3_METODO", "auto")


def _vacio(posicion, aviso):
    return {
        "posicion": posicion,
        "profundidad_mm": {z: None for z in ZONAS},
        "confianza": 0.0,
        "origen": "auto",
        "avisos": [aviso],
    }


def medir(rutas_imagenes: list[str], posicion: str | None = None, metodo: str | None = None,
          calibrar: bool = True, testigo: str | None = None, testigo_estria: str | None = None) -> dict:
    """`testigo` (D-024/D-025, opcional): foto de lado del surco con el testigo de desgaste → añade
    `testigo_mm` y `dibujo_util_mm`, y aviso si discrepa > 1 mm de `testigo_estria` (o, si no se dice
    cuál es, de todas las estrías medidas)."""
    out = _medir(rutas_imagenes, posicion, metodo, calibrar)
    if testigo:
        try:
            _con_testigo(out, testigo, testigo_estria)
        except Exception as e:  # noqa: BLE001 — el testigo es un extra: nunca tumba la medida principal
            out["avisos"].append(f"No se pudo leer la foto del testigo ({type(e).__name__}).")
    return out


def _con_testigo(out: dict, ruta: str, estria: str | None) -> None:
    from nivel3 import testigo as tw
    from nivel3.imagen import normalizar
    util, aviso_ingesta = normalizar(ruta)
    r = tw.medir_foto(util) if util else {"mm": None, "aviso": aviso_ingesta or "No se puede leer la foto del testigo."}
    mm = r.get("mm")
    out["testigo_mm"] = round(float(mm), 1) if mm is not None else None
    out["dibujo_util_mm"] = round(float(r["util_mm"]), 1) if mm is not None else None
    if r.get("aviso") and r["aviso"] not in out["avisos"]:
        out["avisos"].append(r["aviso"])
    if mm is None:
        return
    prof = out["profundidad_mm"]
    if estria in ZONAS:
        aviso = tw.comprobar(mm, prof.get(estria), f"la estría {estria}")
    else:
        medidas = {z: v for z, v in prof.items() if v is not None}
        cerca = [z for z, v in medidas.items() if abs(v - mm) <= tw.DISCREPANCIA_MM]
        aviso = None
        if medidas and not cerca:
            z, v = min(medidas.items(), key=lambda kv: abs(kv[1] - mm))
            aviso = tw.comprobar(mm, v, f"la estría más parecida ({z})")
    if aviso:
        out["avisos"].append(aviso)
    texto = (f" Comprobación con el testigo de desgaste (1,6 mm): {_mm_txt(mm)}, dibujo útil "
             f"{_mm_txt(max(0.0, mm - tw.TWI_MM))}.")
    if out.get("explicacion"):
        out["explicacion"] += texto


def _medir(rutas_imagenes: list[str], posicion: str | None = None, metodo: str | None = None,
           calibrar: bool = True) -> dict:
    posicion = posicion if posicion in POSICIONES else None
    if isinstance(rutas_imagenes, str):
        rutas_imagenes = [rutas_imagenes]
    from nivel3.imagen import normalizar
    rutas, avisos_ingesta = [], []
    for r in rutas_imagenes or []:
        util, aviso = normalizar(r) if r else (None, None)
        if util:
            rutas.append(util)
        if aviso and aviso not in avisos_ingesta:
            avisos_ingesta.append(aviso)
    if not rutas:
        v = _vacio(posicion, AVISO_REPETIR)
        v["avisos"] = avisos_ingesta + v["avisos"]
        return v
    avisos_calidad = list(avisos_ingesta)
    try:
        import cv2
        from nivel3 import calidad
        graves = []
        for ruta in rutas:
            g, av = calidad.revisar(cv2.imread(ruta))
            graves.append(g)
            avisos_calidad += [a for a in av if a not in avisos_calidad]
        if all(graves):
            r = _vacio(posicion, AVISO_REPETIR)
            r["avisos"] = avisos_calidad + r["avisos"]
            return r
    except ImportError:
        pass
    nombre = metodo if metodo in METODOS else METODO_POR_DEFECTO
    fn = METODOS.get(nombre, _base)
    try:
        r = fn(rutas)
    except Exception as e:  # noqa: BLE001 — el contrato prohíbe propagar
        return _vacio(posicion, f"{AVISO_REPETIR} ({type(e).__name__})")
    if calibrar and not r.pop("_calibrado", False):
        r["profundidad_mm"] = _aplica_cal(nombre, dict(r.get("profundidad_mm") or {}))
    r.pop("_calibrado", None)
    r["avisos"] = avisos_calidad + [a for a in (r.get("avisos") or []) if a not in avisos_calidad]
    prof = {}
    for z in ZONAS:
        v = (r.get("profundidad_mm") or {}).get(z)
        prof[z] = round(float(v), 1) if v is not None else None
    avisos = list(r.get("avisos") or [])
    medidas = [z for z in ZONAS if prof[z] is not None]
    if medidas:  # D-023: una estría concreta sin medida → null + "repite la foto" de esa estría
        for z in ZONAS:
            if prof[z] is None:
                aviso = f"Estría {z} sin medida: repite su foto."
                if aviso not in avisos:
                    avisos.append(aviso)
    if all(v is None for v in prof.values()) and not any("repite" in a.lower() for a in avisos):
        avisos.append(AVISO_REPETIR)
    out = {
        "posicion": posicion,
        "profundidad_mm": prof,
        "confianza": round(max(0.0, min(1.0, float(r.get("confianza") or 0.0))), 2),
        "origen": "auto",
        "avisos": avisos,
    }
    for extra in ("explicacion", "anotada", "metodo_usado"):  # D-013: explicación visual (opcionales)
        if r.get(extra):
            out[extra] = r[extra]
    return out
