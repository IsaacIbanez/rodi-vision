"""Realce de la foto del flanco para un segundo intento de lectura.

Las letras del flanco son goma negra en relieve sobre goma negra: el contraste es bajo y
depende de la luz rasante. CLAHE en gris + nitidez las hace mucho más legibles.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

DIR = Path("data/cache/n2")


def realzar(ruta: str | Path, lado_max: int = 2000) -> Optional[Path]:
    """Guarda una versión realzada (gris + CLAHE + nitidez) y devuelve su ruta, o None."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return None
    ruta = Path(ruta)
    img = cv2.imdecode(np.fromfile(str(ruta), np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gris.shape
    escala = lado_max / max(h, w)
    if escala < 1:
        gris = cv2.resize(gris, (int(w * escala), int(h * escala)), interpolation=cv2.INTER_AREA)
    gris = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gris)
    suave = cv2.GaussianBlur(gris, (0, 0), 3)
    gris = cv2.addWeighted(gris, 1.6, suave, -0.6, 0)
    DIR.mkdir(parents=True, exist_ok=True)
    destino = DIR / f"{ruta.stem}_clahe.jpg"
    cv2.imwrite(str(destino), gris, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return destino
