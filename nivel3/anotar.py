"""Imagen anotada del N3 para la demo (D-013): cómo se ha medido, dibujado sobre la foto.

componer(fotos, prof) -> "n3/<archivo>.jpg"  (servible por el backend desde data/cache/nivel3/)
- Una viñeta por foto (1 o 3 zonas), lado a lado.
- Moneda: círculo ajustado (verde), superficie de la banda (cian), parte tapada (naranja) y la cota en mm.
- Foto sin moneda: marco rojo y "No veo la moneda".
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import cv2
import numpy as np

DIR = Path(__file__).resolve().parent.parent / "data" / "cache" / "nivel3"
PREFIJO_URL = "n3"
ALTO = 520
VERDE, CIAN, NARANJA, ROJO, BLANCO = (90, 220, 90), (230, 200, 40), (40, 150, 255), (60, 60, 230), (255, 255, 255)
COLOR_ESTADO = {"ilegal": (40, 40, 220), "cambiar": (40, 140, 255), "planificar": (40, 210, 240),
                "correcto": (80, 200, 80)}


def _estado(mm):
    if mm is None:
        return None
    return "ilegal" if mm < 1.6 else "cambiar" if mm < 3 else "planificar" if mm < 4 else "correcto"


def _mm(v: float) -> str:
    return f"{v:.1f}".replace(".", ",") + " mm"


def _texto(img, txt, org, escala=0.8, color=BLANCO, grosor=2):
    if grosor > 1:  # contorno negro para que se lea sobre la foto (no en el pie, que ya es oscuro)
        cv2.putText(img, txt, org, cv2.FONT_HERSHEY_SIMPLEX, escala, (0, 0, 0), grosor + 3, cv2.LINE_AA)
    cv2.putText(img, txt, org, cv2.FONT_HERSHEY_SIMPLEX, escala, color, grosor, cv2.LINE_AA)


def _dibuja_plantilla(v, pl: dict, mm, e: float, t: int) -> None:
    """Modo plantilla (T-026): ArUco (verde), plano de la banda, silueta ajustada de la moneda (verde),
    su borde de arriba (magenta) y la altura sobre la tarjeta con la profundidad (naranja)."""
    from nivel3 import plantilla_medir as pm
    K, rvec, tvec = pl["K"], pl["rvec"], pl["tvec"]
    for esq in pl.get("arucos", {}).values():
        cv2.polylines(v, [np.round(esq).astype(np.int32)], True, VERDE, t, cv2.LINE_AA)
    if pl.get("h_mm") is None:
        _texto(v, (pl.get("aviso") or "Sin medida")[:40], (int(20 * e), int(v.shape[0] / 2)), 0.9 * e, ROJO, t)
        return
    sil = pm.silueta_3d(pl["h_mm"], 0.0)
    if len(sil) >= 3:
        casco = cv2.convexHull(np.round(pm._proy(K, rvec, tvec, sil)).astype(np.int32))
        cv2.polylines(v, [casco], True, VERDE, t, cv2.LINE_AA)
    base = pm._proy(K, rvec, tvec, [[0, 0, 0]])[0]
    tope = np.array(pl["tope"])
    plano = pm._proy(K, rvec, tvec, [[-20, 0, 0], [20, 0, 0]])
    cv2.line(v, tuple(np.round(plano[0]).astype(int)), tuple(np.round(plano[1]).astype(int)), CIAN, t, cv2.LINE_AA)
    cv2.line(v, tuple(np.round(base).astype(int)), tuple(np.round(tope).astype(int)), NARANJA, t + 1, cv2.LINE_AA)
    cv2.circle(v, tuple(np.round(tope).astype(int)), int(5 * e), (200, 60, 230), -1, cv2.LINE_AA)
    txt = f"{pl['h_mm']:.1f}".replace(".", ",") + " mm sobre la banda"
    if mm is not None:
        txt += "  ->  " + _mm(mm)
    _texto(v, txt, tuple((tope + [15 * e, -10 * e]).astype(int)), 0.8 * e, NARANJA, t)


def _dibuja_moneda(v, g: dict, mm, e: float, t: int, etiqueta: str | None = None) -> None:
    """Una moneda: elipse/círculo ajustado (verde), superficie de la banda (cian) y cota (naranja)."""
    (x0, y0), (x1, y1) = g["linea"]
    if "elipse" in g:  # moneda vista en perspectiva: se dibuja la elipse ajustada
        (ex, ey), (ea, eb), ang = g["elipse"]
        cv2.ellipse(v, ((ex, ey), (ea, eb), ang), VERDE, t, cv2.LINE_AA)
    else:
        cv2.circle(v, (int(g["cx"]), int(g["cy"])), int(g["R"]), VERDE, t, cv2.LINE_AA)
    cv2.line(v, (int(x0), int(y0)), (int(x1), int(y1)), CIAN, t, cv2.LINE_AA)
    d = np.array([x1 - x0, y1 - y0], float)
    d /= np.linalg.norm(d) + 1e-9
    if "cota" in g:  # de la parte más baja de la moneda a la superficie (ya en la foto)
        a, b = (np.array(g["cota"][0]).astype(int), np.array(g["cota"][1]).astype(int))
    else:
        n = np.array([-d[1], d[0]])
        if n[1] < 0:
            n = -n
        fondo = np.array([g["cx"], g["cy"]]) + n * g["R"]
        a = (fondo + d * g["R"] * 1.15).astype(int)
        b = (fondo - n * g["tapado_px"] + d * g["R"] * 1.15).astype(int)
    cv2.line(v, tuple(int(x) for x in a), tuple(int(x) for x in b), NARANJA, t + 1, cv2.LINE_AA)
    for p in (a, b):
        cv2.line(v, tuple((p - d * 12 * e).astype(int)), tuple((p + d * 12 * e).astype(int)), NARANJA, t, cv2.LINE_AA)
    if mm is not None:
        lado = 1 if (a[0] >= g["cx"]) else -1
        pos = ((a + b) / 2 + np.array([lado * 18 * e if lado > 0 else -150 * e, 8 * e])).astype(int)
        _texto(v, _mm(mm), tuple(int(x) for x in pos), 0.9 * e, NARANJA, t)
    if etiqueta:
        _texto(v, etiqueta.upper(), (int(g["cx"] - g["R"]), int(g["cy"] - g["R"] - 12 * e)), 0.8 * e, BLANCO, t)


def _vineta(foto: dict, zona: str | None) -> np.ndarray:
    img, g, mm = foto.get("img"), foto.get("geo"), foto.get("mm")
    if img is None:
        v = np.full((ALTO, int(ALTO * 0.75), 3), 40, np.uint8)
        _texto(v, "Foto ilegible", (20, ALTO // 2), 0.8, ROJO)
        return v
    v = img.copy()
    e = max(v.shape[:2]) / 900  # grosor de línea proporcional
    t = max(2, int(round(2 * e)))
    pl = foto.get("plantilla")
    if pl is not None:
        _dibuja_plantilla(v, pl, mm, e, t)
    elif foto.get("monedas"):  # D-026: varias monedas (una por estría) en la misma foto
        for m in foto["monedas"]:
            if m.get("geo") is not None:
                _dibuja_moneda(v, m["geo"], m.get("mm"), e, t, m.get("zona"))
    elif g is not None:
        _dibuja_moneda(v, g, mm, e, t)
    else:
        cv2.rectangle(v, (0, 0), (v.shape[1] - 1, v.shape[0] - 1), ROJO, 6 * t)
        _texto(v, "No veo la moneda", (int(20 * e), int(v.shape[0] / 2)), 1.1 * e, ROJO, t)
    # reescala a alto fijo y rotula
    s = ALTO / v.shape[0]
    v = cv2.resize(v, (int(v.shape[1] * s), ALTO), interpolation=cv2.INTER_AREA)
    est = _estado(mm)
    cv2.rectangle(v, (0, 0), (v.shape[1], 44), (25, 25, 25), -1)
    titulo = (zona or "").upper() + (f"  {_mm(mm)}" if mm is not None else "  sin medida")
    _texto(v, titulo, (12, 31), 0.8, COLOR_ESTADO.get(est, BLANCO), 2)
    return v


def componer(fotos: list[dict], zonas: list[str | None]) -> str | None:
    """Guarda la imagen anotada y devuelve su ruta servible ("n3/<archivo>.jpg"). Nunca lanza."""
    try:
        vs = [_vineta(f, z) for f, z in zip(fotos, zonas)]
        if not vs:
            return None
        sep = np.full((ALTO, 8, 3), 20, np.uint8)
        filas = [vs[0]]
        for v in vs[1:]:
            filas += [sep, v]
        lienzo = np.hstack(filas)
        pie = np.full((40, lienzo.shape[1], 3), 25, np.uint8)
        _texto(pie, "verde: moneda 1 EUR (23,25 mm)  cian: superficie de la banda  naranja: profundidad",
               (12, 27), 0.6, BLANCO, 1)
        lienzo = np.vstack([lienzo, pie])
        DIR.mkdir(parents=True, exist_ok=True)
        clave = hashlib.sha1(("|".join(str(f.get("ruta")) for f in fotos) + str(time.time())).encode()).hexdigest()[:12]
        nombre = f"{clave}.jpg"
        cv2.imwrite(str(DIR / nombre), lienzo, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return f"{PREFIJO_URL}/{nombre}"
    except Exception:  # noqa: BLE001
        return None
