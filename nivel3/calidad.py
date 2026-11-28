"""Control de calidad de la foto (antes de medir) -> avisos para el recepcionista.

revisar(img) -> (grave: bool, avisos: list[str])
  grave=True  -> la foto no sirve: medir() devuelve null + "repite la foto".
  grave=False -> se mide igualmente, pero con avisos.
Umbrales conservadores (provisionales): se recalibran con las fotos reales del dataset.
"""
from __future__ import annotations

import cv2
import numpy as np

LADO_MIN = 480          # px del lado corto
NITIDEZ_GRAVE = 8.0     # varianza del laplaciano a 1000 px (muy borrosa)
NITIDEZ_AVISO = 30.0


def nitidez(gris) -> float:
    """Varianza del laplaciano tras reescalar a 1000 px de lado largo (comparable entre móviles)."""
    e = 1000 / max(gris.shape[:2])
    g = cv2.resize(gris, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def revisar(img) -> tuple[bool, list[str]]:
    if img is None:
        return True, ["No se puede leer la imagen."]
    h, w = img.shape[:2]
    if min(h, w) < LADO_MIN:
        return True, [f"Foto con muy poca resolución ({w}x{h})."]
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    avisos, grave = [], False
    n = nitidez(gris)
    if n < NITIDEZ_GRAVE:
        grave = True
        avisos.append("Foto movida o desenfocada.")
    elif n < NITIDEZ_AVISO:
        avisos.append("Foto algo desenfocada: la medida puede fallar.")
    quemado = float((gris >= 250).mean())
    negro = float((gris <= 5).mean())
    media = float(gris.mean())
    if quemado > 0.25:
        avisos.append("Foto sobreexpuesta (¿flash?): apágalo o gírate.")
        grave = grave or quemado > 0.6
    if media < 25 or negro > 0.7:
        avisos.append("Foto muy oscura: busca más luz.")
        grave = grave or media < 10
    return grave, avisos
