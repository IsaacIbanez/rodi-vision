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


METODOS = {"base": _base, "moneda": _moneda, "llm": _llm, "rasante": _rasante, "combo": _combo}
METODO_POR_DEFECTO = os.environ.get("RODI_N3_METODO", "base")


def _vacio(posicion, aviso):
    return {
        "posicion": posicion,
        "profundidad_mm": {z: None for z in ZONAS},
        "confianza": 0.0,
        "origen": "auto",
        "avisos": [aviso],
    }


def medir(rutas_imagenes: list[str], posicion: str | None = None, metodo: str | None = None,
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
    if all(v is None for v in prof.values()) and AVISO_REPETIR not in avisos:
        avisos.append(AVISO_REPETIR)
    return {
        "posicion": posicion,
        "profundidad_mm": prof,
        "confianza": round(max(0.0, min(1.0, float(r.get("confianza") or 0.0))), 2),
        "origen": "auto",
        "avisos": avisos,
    }
