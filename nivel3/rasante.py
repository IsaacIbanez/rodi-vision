"""Candidato B — regla (escala) + luz rasante (sombra en el surco).

Foto: banda de frente con los surcos longitudinales en vertical, una regla cruzando la banda
(marcas de mm en horizontal) y una linterna a un lado, inclinada un ángulo α sobre la banda.
  1. Escala px/mm = periodo de las marcas de la regla (FFT del gradiente por filas).
  2. Perfil de columnas (media por filas, sin la franja de la regla): los tramos muy oscuros
     son la sombra que la pared del surco proyecta en el fondo: ancho_sombra = prof / tan(α).
  3. prof_mm = K * ancho_sombra_mm, con K = tan(α) calibrado con el dataset (RODI_N3_K_RASANTE).
La banda se parte en tercios -> interior / centro / exterior (izquierda = interior, provisional).
Si la sombra llena todo el surco (luz demasiado baja), la medida es solo una cota inferior.
"""
from __future__ import annotations

import os

import cv2
import numpy as np

K = float(os.environ.get("RODI_N3_K_RASANTE", "1.0"))  # tan(45°) hasta calibrar


def escala_px_mm(gris) -> tuple[float | None, tuple[int, int] | None]:
    """Busca la franja de filas con marcas periódicas más fuertes. Devuelve (px/mm, (y0, y1))."""
    h, w = gris.shape
    gx = np.abs(np.diff(gris.astype(float), axis=1))
    banda = max(8, h // 60)
    mejor = (0.0, None, None)
    for y0 in range(0, h - banda, banda // 2):
        perfil = gx[y0:y0 + banda].mean(axis=0)
        perfil = perfil - perfil.mean()
        esp = np.abs(np.fft.rfft(perfil * np.hanning(len(perfil))))
        f = np.fft.rfftfreq(len(perfil))
        valido = (f > 1 / 60) & (f < 1 / 3)  # periodo de 3 a 60 px por mm
        if not valido.any():
            continue
        i = np.argmax(np.where(valido, esp, 0))
        pico = esp[i] / (np.median(esp[valido]) + 1e-9)
        if pico > mejor[0]:
            mejor = (pico, 1 / f[i], (y0, y0 + banda))
    if mejor[0] < 8:
        return None, None
    return float(mejor[1]), mejor[2]


def sombras(perfil, px_mm) -> list[tuple[int, float]]:
    """Tramos oscuros del perfil -> [(x_centro, ancho_mm)]."""
    p = np.convolve(perfil.astype(float), np.ones(3) / 3, mode="same")
    negro = np.percentile(p, 1)
    umbral = negro + 0.4 * (np.median(p) - negro)
    oscuro = p < umbral
    res, x = [], 0
    while x < len(p):
        if oscuro[x]:
            x0 = x
            while x < len(p) and oscuro[x]:
                x += 1
            ancho = (x - x0) / px_mm
            if 0.3 <= ancho <= 15:
                res.append(((x0 + x) // 2, ancho))
        x += 1
    return res


def medir(rutas: list[str]) -> dict:
    from nivel3.api import ZONAS

    img = cv2.imread(rutas[0])
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    px_mm, franja = escala_px_mm(gris)
    if px_mm is None:
        return {"profundidad_mm": {}, "confianza": 0.0, "avisos": ["No veo la regla para la escala."]}
    filas = np.ones(gris.shape[0], bool)
    y0, y1 = franja
    filas[max(0, y0 - 2 * (y1 - y0)):y1 + 2 * (y1 - y0)] = False
    perfil = gris[filas].mean(axis=0)
    w = gris.shape[1]
    prof = {}
    for k, z in enumerate(ZONAS):
        s = [a for x, a in sombras(perfil, px_mm) if k * w / 3 <= x < (k + 1) * w / 3]
        prof[z] = K * float(np.median(s)) if s else None
    avisos = [] if any(v is not None for v in prof.values()) else ["No veo sombra en los surcos (luz rasante)."]
    return {"profundidad_mm": prof, "confianza": 0.4, "avisos": avisos}
