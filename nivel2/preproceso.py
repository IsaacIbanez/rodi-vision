"""Preproceso de la foto del flanco: recorte del neumático, realce y desenrollado.

Las letras del flanco son goma negra en relieve sobre goma negra: el contraste es bajo y
depende de la luz rasante. CLAHE en gris + nitidez las hace mucho más legibles. Recortar el
neumático quita fondo (coche, suelo) y deja más píxeles al texto cuando el LLM reescala.
Todas las funciones devuelven None si algo falla (nunca lanzan).
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

DIR = Path("data/cache/n2")


def _cv():
    try:
        import cv2
        import numpy as np
        return cv2, np
    except ImportError:
        return None, None


def _leer(ruta: Path):
    cv2, np = _cv()
    if cv2 is None:
        return None
    try:
        return cv2.imdecode(np.fromfile(str(ruta), np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        return None


def _destino(ruta: Path, sufijo: str) -> Path:
    DIR.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(ruta.read_bytes()).hexdigest()[:12]
    return DIR / f"{h}_{sufijo}.jpg"


def _reducir(img, lado_max: int):
    cv2, _ = _cv()
    h, w = img.shape[:2]
    e = lado_max / max(h, w)
    return cv2.resize(img, (int(w * e), int(h * e)), interpolation=cv2.INTER_AREA) if e < 1 else img


def circulo(img) -> Optional[tuple[int, int, int]]:
    """(cx, cy, r) del borde exterior del neumático, o None si no se ve claro."""
    cv2, np = _cv()
    h, w = img.shape[:2]
    e = 600 / max(h, w)
    peq = cv2.resize(img, (int(w * e), int(h * e))) if e < 1 else img
    e = min(e, 1.0)
    gris = cv2.medianBlur(cv2.cvtColor(peq, cv2.COLOR_BGR2GRAY), 5)
    lado = min(gris.shape)
    cs = cv2.HoughCircles(gris, cv2.HOUGH_GRADIENT, dp=1.5, minDist=lado,
                          param1=100, param2=40, minRadius=int(lado * 0.3), maxRadius=int(lado * 0.75))
    if cs is None:
        return None
    cx, cy, r = cs[0][0]
    return int(cx / e), int(cy / e), int(r / e)


def caja_goma(img) -> Optional[tuple[int, int, int, int]]:
    """(x0, y0, x1, y1) de la mancha oscura más grande (la goma). Aguanta perspectiva
    (elipse), donde Hough encuentra círculos de menos y corta el texto."""
    cv2, np = _cv()
    h, w = img.shape[:2]
    e = min(1.0, 600 / max(h, w))
    peq = cv2.resize(img, (int(w * e), int(h * e))) if e < 1 else img
    gris = cv2.GaussianBlur(cv2.cvtColor(peq, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    _, mask = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    x, y, bw, bh = cv2.boundingRect(c)
    area = bw * bh
    if not 0.15 * peq.shape[0] * peq.shape[1] < area < 0.97 * peq.shape[0] * peq.shape[1]:
        return None  # demasiado pequeña (no es la rueda) o es toda la foto (no recorta nada)
    m = int(0.04 * max(bw, bh))
    return (max(int((x - m) / e), 0), max(int((y - m) / e), 0),
            min(int((x + bw + m) / e), w), min(int((y + bh + m) / e), h))


def recortar(ruta: str | Path, lado_max: int = 2000) -> Optional[Path]:
    """Recorta al neumático: caja de la goma (mancha oscura) o, si no, círculo de Hough + 5 %.
    Si no encuentra nada, solo reduce."""
    ruta = Path(ruta)
    img = _leer(ruta)
    if img is None:
        return None
    cv2, _ = _cv()
    h, w = img.shape[:2]
    caja = caja_goma(img)
    if caja is None:
        c = circulo(img)
        if c:
            cx, cy, r = c
            m = int(r * 1.05)
            caja = (max(cx - m, 0), max(cy - m, 0), min(cx + m, w), min(cy + m, h))
            if (caja[2] - caja[0]) * (caja[3] - caja[1]) <= 0.15 * h * w:
                caja = None  # descarta círculos minúsculos (tapacubos)
    if caja:
        x0, y0, x1, y1 = caja
        img = img[y0:y1, x0:x1]
    destino = _destino(ruta, "recorte")
    cv2.imwrite(str(destino), _reducir(img, lado_max), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return destino


def realzar(ruta: str | Path, lado_max: int = 2000) -> Optional[Path]:
    """Versión gris + CLAHE + nitidez."""
    ruta = Path(ruta)
    img = _leer(ruta)
    if img is None:
        return None
    cv2, _ = _cv()
    gris = cv2.cvtColor(_reducir(img, lado_max), cv2.COLOR_BGR2GRAY)
    gris = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gris)
    suave = cv2.GaussianBlur(gris, (0, 0), 3)
    gris = cv2.addWeighted(gris, 1.6, suave, -0.6, 0)
    destino = _destino(ruta, "clahe")
    cv2.imwrite(str(destino), gris, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return destino


def desenrollar(ruta: str | Path) -> Optional[Path]:
    """Flanco en coordenadas polares: el texto curvado queda en una franja horizontal.

    Se guarda la corona exterior (60-100 % del radio) como 2 franjas apiladas que se solapan (0-225° y
    180-360°) para que la imagen no sea demasiado alargada. Realzada con CLAHE.
    """
    ruta = Path(ruta)
    img = _leer(ruta)
    if img is None:
        return None
    cv2, np = _cv()
    c = circulo(img)
    if not c:
        return None
    cx, cy, r = c
    alto, ancho = int(r * 0.4), int(2 * np.pi * r * 0.85)
    ancho = min(ancho, 4000)
    polar = cv2.warpPolar(img, (int(r), ancho), (cx, cy), r, cv2.WARP_POLAR_LINEAR)
    # warpPolar: filas = ángulo, columnas = radio. Nos quedamos con 60-100 % del radio.
    corona = polar[:, int(r * 0.6):]
    corona = cv2.rotate(corona, cv2.ROTATE_90_COUNTERCLOCKWISE)  # radio exterior arriba
    corona = cv2.resize(corona, (ancho, alto))
    # Dos franjas que se solapan 45° para que ningún texto quede partido por la costura.
    mitad, solape = ancho // 2, ancho // 8
    ext = np.hstack([corona, corona[:, :solape]])
    tira = np.vstack([ext[:, :mitad + solape], ext[:, mitad:mitad * 2 + solape]])
    gris = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 16)).apply(
        cv2.cvtColor(tira, cv2.COLOR_BGR2GRAY))
    destino = _destino(ruta, "polar")
    cv2.imwrite(str(destino), _reducir(gris, 3000), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return destino
