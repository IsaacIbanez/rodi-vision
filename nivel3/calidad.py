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
NITIDEZ_GRAVE = 8.0     # varianza del laplaciano a 1000 px (muy borrosa) — kept for reference
NITIDEZ_AVISO = 30.0
# Directional sharpness (T-006), calibrated on 25 real phone photos (11 coin + 14 sidewall) and degraded
# copies: worst axis of the 2nd derivative variance at 1000 px. Sharp originals ≥ 304; Gaussian blur σ2-3 and
# motion blur 10-15 px ≤ 142. Motion blur also kills one axis: ratio worst/best ≤ 0.22 (sharp ≥ 0.41).
DIR_GRAVE = 150.0
DIR_AVISO = 250.0
RATIO_MOVIDA = 0.25


def nitidez(gris) -> float:
    """Varianza del laplaciano tras reescalar a 1000 px de lado largo (comparable entre móviles)."""
    e = 1000 / max(gris.shape[:2])
    g = cv2.resize(gris, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def nitidez_dir(gris) -> tuple[float, float]:
    """(sharpness of the worst axis, worst/best ratio) at 1000 px."""
    e = 1000 / max(gris.shape[:2])
    g = cv2.resize(gris, None, fx=e, fy=e, interpolation=cv2.INTER_AREA).astype(np.float64)
    dxx = float(cv2.Sobel(g, cv2.CV_64F, 2, 0, ksize=3).var())
    dyy = float(cv2.Sobel(g, cv2.CV_64F, 0, 2, ksize=3).var())
    peor, mejor = min(dxx, dyy), max(dxx, dyy)
    return peor, peor / max(mejor, 1e-9)


def revisar(img) -> tuple[bool, list[str]]:
    """Exposure first: on a black or burnt photo the sharpness measure means nothing, and the right advice is
    about light, not about holding still (T-006; reported by n3data's robustness run)."""
    if img is None:
        return True, ["No se puede leer la imagen."]
    h, w = img.shape[:2]
    if min(h, w) < LADO_MIN:
        return True, [f"Foto con muy poca resolución ({w}x{h})."]
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    quemado = float((gris >= 250).mean())
    negro = float((gris <= 5).mean())
    media = float(gris.mean())
    if media < 10:
        return True, ["Foto muy oscura: busca más luz y repite la foto."]
    if quemado > 0.6 or media > 240:
        return True, ["Foto quemada (¿flash o sol directo?): apaga el flash o gírate y repite la foto."]
    avisos, grave = [], False
    if media < 25 or negro > 0.7:
        avisos.append("Foto oscura: con más luz la medida será más fiable.")
    if quemado > 0.25:
        avisos.append("Foto con zonas quemadas (¿flash?): apágalo o gírate.")
    # Gaussian/defocus blur: Laplacian variance (real photos: sharp ≥ 78, blurred σ3 ≤ 12). The directional
    # measure is NOT used as a hard threshold for defocus: wear-indicator photos are mostly smooth rubber and a
    # content-dependent threshold could reject good ones. It is used only to name motion blur (one axis lost).
    n = nitidez(gris)
    peor, ratio = nitidez_dir(gris)
    if n < NITIDEZ_GRAVE or (ratio < RATIO_MOVIDA and n < NITIDEZ_AVISO):
        grave = True
        movida = ratio < RATIO_MOVIDA
        avisos.append("Foto movida: sujeta el móvil quieto y repite la foto." if movida else
                      "Foto desenfocada: toca la pantalla para enfocar la banda y repite la foto.")
    elif n < NITIDEZ_AVISO:
        avisos.append("Foto algo desenfocada: la medida puede fallar.")
    return grave, avisos


def tabla(rutas) -> dict:
    """Hit table of the warnings on real photos and degraded copies (for docs/IDEAS.md)."""
    casos = {
        "original": lambda im: im,
        "borrosa σ3": lambda im: cv2.GaussianBlur(im, (0, 0), 3),
        "movida 15 px": lambda im: cv2.filter2D(im, -1, np.ones((1, 15), np.float32) / 15),
        "oscura ×0.05": lambda im: (im * 0.05).astype(np.uint8),
        "quemada": lambda im: np.clip(im.astype(np.float32) * 3 + 120, 0, 255).astype(np.uint8),
    }
    esperado = {"original": None, "borrosa σ3": "desenfocada", "movida 15 px": "movida", "oscura ×0.05": "oscura",
                "quemada": "quemada"}
    res = {k: [0, 0] for k in casos}
    for r in rutas:
        im = cv2.imread(str(r))
        if im is None:
            continue
        e = 1500 / max(im.shape[:2])
        im = cv2.resize(im, None, fx=e, fy=e, interpolation=cv2.INTER_AREA) if e < 1 else im
        for k, f in casos.items():
            grave, av = revisar(f(im))
            texto = " ".join(av).lower()
            ok = (not grave and not av) if esperado[k] is None else (grave and esperado[k] in texto)
            res[k][0] += int(ok)
            res[k][1] += 1
    return res
