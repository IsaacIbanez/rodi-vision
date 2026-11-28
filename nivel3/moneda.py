"""Candidato A — moneda de 1 € de canto en el surco.

Geometría: la moneda (Ø 23,25 mm) entra hasta el fondo del surco; lo que queda tapado por
la banda es la profundidad. Con la foto de frente (cara de la moneda hacia la cámara):
  1. segmenta la moneda (blob claro/metálico sobre goma oscura),
  2. ajusta un círculo al borde visible (sin el corte recto de abajo) -> centro y radio R px,
  3. el corte inferior del blob = superficie de la banda (y_t),
  4. profundidad = (cy + R - y_t) px * 23,25 / (2R).
Una foto = una zona. Si no encuentra moneda -> None + aviso.
"""
from __future__ import annotations

import cv2
import numpy as np

DIAMETRO_MM = 23.25


def _blob_moneda(img):
    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    v = hsv[..., 2]
    # La goma es oscura; la moneda, bastante más clara. Umbral adaptado a la foto (Otsu).
    _, m = cv2.threshold(cv2.GaussianBlur(v, (7, 7), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    mejor, mejor_p = None, 0.0
    for c in cs:
        a = cv2.contourArea(c)
        if a < 0.005 * h * w or a > 0.6 * h * w:
            continue
        x, y, bw, bh = cv2.boundingRect(c)
        if not (0.5 < bw / max(bh, 1) < 2.5):
            continue
        # puntúa: grande y cerca del centro (el protocolo pide la moneda centrada)
        cx, cy = x + bw / 2, y + bh / 2
        d = np.hypot((cx - w / 2) / w, (cy - h / 2) / h)
        p = a * (1.0 - d)
        if p > mejor_p:
            mejor, mejor_p = c, p
    return mejor


def _ajusta_circulo(pts):
    x, y = pts[:, 0].astype(float), pts[:, 1].astype(float)
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    b = x ** 2 + y ** 2
    (cx, cy, c), *_ = np.linalg.lstsq(A, b, rcond=None)
    return cx, cy, float(np.sqrt(c + cx ** 2 + cy ** 2))


def medir_foto(ruta: str) -> tuple[float | None, float, list[str]]:
    img = cv2.imread(ruta)
    if img is None:
        return None, 0.0, ["No se puede leer la imagen."]
    escala = 1200 / max(img.shape[:2])
    if escala < 1:
        img = cv2.resize(img, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
    c = _blob_moneda(img)
    if c is None:
        return None, 0.0, ["No veo la moneda de 1 € en el surco."]
    pts = c.reshape(-1, 2)
    y_t = np.percentile(pts[:, 1], 98)  # corte inferior = superficie de la banda
    borde = pts[pts[:, 1] < y_t - 0.04 * (y_t - pts[:, 1].min())]
    if len(borde) < 30:
        return None, 0.0, ["Moneda demasiado pequeña o tapada."]
    cx, cy, R = _ajusta_circulo(borde)
    tapado_px = cy + R - y_t
    mm = tapado_px * DIAMETRO_MM / (2 * R)
    # residuo del ajuste -> confianza
    res = np.abs(np.hypot(borde[:, 0] - cx, borde[:, 1] - cy) - R).mean() / R
    conf = float(np.clip(1.0 - res * 20, 0.1, 0.9))
    avisos = []
    if not (0.0 <= mm <= 12.0):
        return None, 0.0, ["La moneda no parece estar dentro del surco."]
    if res > 0.03:
        avisos.append("Borde de la moneda poco nítido: la medida puede fallar.")
    return mm, conf, avisos


def medir(rutas: list[str]) -> dict:
    """1 foto -> misma medida en las 3 zonas; 3 fotos -> interior, centro, exterior."""
    from nivel3.api import ZONAS

    res = [medir_foto(r) for r in rutas[:3]]
    avisos = sorted({a for _, _, av in res for a in av})
    if len(res) == 3:
        prof = {z: r[0] for z, r in zip(ZONAS, res)}
    else:
        prof = {z: res[0][0] for z in ZONAS}
    confs = [r[1] for r in res if r[0] is not None]
    return {"profundidad_mm": prof, "confianza": min(confs) if confs else 0.0, "avisos": avisos}
