"""Sidewall photo pre-processing: tyre crop, enhancement and unwrapping.

Sidewall letters are black embossed rubber on black rubber: low contrast that depends on raking light.
Grey CLAHE + sharpening makes them much more legible. Cropping to the tyre removes background (car, ground)
and leaves more pixels for the text when the LLM downscales.
Every function returns None if something fails (never raises).
Public names (`recortar`, `realzar`, `desenrollar`, `circulo`, `caja_goma`, `DIR`) are used by other modules
and kept as they are (D-028 phase 1).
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


def _load(path: Path):
    cv2, np = _cv()
    if cv2 is None:
        return None
    try:
        return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        return None


_leer = _load  # backwards-compatible alias (used before the D-028 rename)


def _target(path: Path, suffix: str) -> Path:
    DIR.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(path.read_bytes()).hexdigest()[:12]
    return DIR / f"{h}_{suffix}.jpg"


def _shrink(img, max_side: int):
    cv2, _ = _cv()
    h, w = img.shape[:2]
    e = max_side / max(h, w)
    return cv2.resize(img, (int(w * e), int(h * e)), interpolation=cv2.INTER_AREA) if e < 1 else img


def circulo(img) -> Optional[tuple[int, int, int]]:
    """(cx, cy, r) of the tyre's outer edge, or None if it is not clear."""
    cv2, np = _cv()
    h, w = img.shape[:2]
    e = 600 / max(h, w)
    small = cv2.resize(img, (int(w * e), int(h * e))) if e < 1 else img
    e = min(e, 1.0)
    grey = cv2.medianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), 5)
    side = min(grey.shape)
    cs = cv2.HoughCircles(grey, cv2.HOUGH_GRADIENT, dp=1.5, minDist=side,
                          param1=100, param2=40, minRadius=int(side * 0.3), maxRadius=int(side * 0.75))
    if cs is None:
        return None
    cx, cy, r = cs[0][0]
    return int(cx / e), int(cy / e), int(r / e)


def caja_goma(img) -> Optional[tuple[int, int, int, int]]:
    """(x0, y0, x1, y1) of the largest dark blob (the rubber). Robust to perspective (ellipse), where Hough
    finds too-small circles and cuts the text off."""
    cv2, np = _cv()
    h, w = img.shape[:2]
    e = min(1.0, 600 / max(h, w))
    small = cv2.resize(img, (int(w * e), int(h * e))) if e < 1 else img
    grey = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    _, mask = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    x, y, bw, bh = cv2.boundingRect(c)
    area = bw * bh
    if not 0.15 * small.shape[0] * small.shape[1] < area < 0.97 * small.shape[0] * small.shape[1]:
        return None  # too small (not the wheel) or the whole photo (nothing to crop)
    m = int(0.04 * max(bw, bh))
    return (max(int((x - m) / e), 0), max(int((y - m) / e), 0),
            min(int((x + bw + m) / e), w), min(int((y + bh + m) / e), h))


def recortar(ruta: str | Path, lado_max: int = 2000) -> Optional[Path]:
    """Crop to the tyre: box of the rubber (dark blob) or, failing that, Hough circle + 5 %.
    If nothing is found, it only downscales."""
    path = Path(ruta)
    img = _load(path)
    if img is None:
        return None
    cv2, _ = _cv()
    h, w = img.shape[:2]
    box = caja_goma(img)
    if box is None:
        c = circulo(img)
        if c:
            cx, cy, r = c
            m = int(r * 1.05)
            box = (max(cx - m, 0), max(cy - m, 0), min(cx + m, w), min(cy + m, h))
            if (box[2] - box[0]) * (box[3] - box[1]) <= 0.15 * h * w:
                box = None  # discard tiny circles (hubcaps)
    if box:
        x0, y0, x1, y1 = box
        img = img[y0:y1, x0:x1]
    out = _target(path, "recorte")
    cv2.imwrite(str(out), _shrink(img, lado_max), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return out


def realzar(ruta: str | Path, lado_max: int = 2000) -> Optional[Path]:
    """Grey + CLAHE + sharpening version."""
    path = Path(ruta)
    img = _load(path)
    if img is None:
        return None
    cv2, _ = _cv()
    grey = cv2.cvtColor(_shrink(img, lado_max), cv2.COLOR_BGR2GRAY)
    grey = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(grey)
    soft = cv2.GaussianBlur(grey, (0, 0), 3)
    grey = cv2.addWeighted(grey, 1.6, soft, -0.6, 0)
    out = _target(path, "clahe")
    cv2.imwrite(str(out), grey, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return out


def teselas_foto(ruta: str | Path, nx: int = 3, ny: int = 2, solape: float = 0.25, escala: float = 1.5) -> list[Path]:
    """T-185: the whole photo at full resolution cut into nx × ny overlapping pieces, enlarged ×`escala`. No wheel
    detection: on the photos where the tyre crop or the Hough circle is wrong (the circle lands on the rim or on
    the wheel arch) the size is still inside one piece, big enough to read. [] if the photo is small (< 2000 px:
    nothing to gain) or unreadable."""
    path = Path(ruta)
    img = _load(path)
    if img is None:
        return []
    cv2, _ = _cv()
    h, w = img.shape[:2]
    if max(h, w) < 2000:
        return []
    tw, th = int(w / (nx - (nx - 1) * solape)), int(h / (ny - (ny - 1) * solape))
    out = []
    for j in range(ny):
        for i in range(nx):
            x0, y0 = min(int(i * tw * (1 - solape)), w - tw), min(int(j * th * (1 - solape)), h - th)
            piece = cv2.resize(img[y0:y0 + th, x0:x0 + tw], None, fx=escala, fy=escala, interpolation=cv2.INTER_CUBIC)
            target = _target(path, f"trozo{nx}x{ny}_{j}{i}")
            cv2.imwrite(str(target), piece, [cv2.IMWRITE_JPEG_QUALITY, 92])
            out.append(target)
    return out


def teselas_dot(ruta: str | Path, n: int = 5, solape: float = 0.5, escala: float = 2.0) -> list[Path]:
    """T-185: the sidewall ring of a whole-wheel photo, unwrapped at the photo's FULL resolution and cut into `n`
    overlapping tiles (each one 360/n · (1 + solape) degrees), enlarged ×`escala`, text upright (outer edge on top).
    On a whole-wheel photo the DOT date is ~25 px high: read from the downscaled whole it loses a digit (0920 for
    0924); alone in a tile the cheap model reads it. The overlap keeps a whole DOT code (~30° long) inside at least
    one tile. [] when the wheel circle is not found (close-ups: the text is already big)."""
    path = Path(ruta)
    img = _load(path)
    if img is None:
        return []
    cv2, np = _cv()
    c = circulo(img)
    if not c:
        return []
    cx, cy, r = c
    outer, inner = 1.03, 0.58  # the Hough circle is a few % off; the rim starts at ~0.6 r
    width, rad = int(2 * np.pi * r * 0.95), int(r * outer)
    if rad < 300:  # a tiny wheel in the frame: nothing to gain
        return []
    polar = cv2.warpPolar(img, (rad, width), (cx, cy), r * outer, cv2.WARP_POLAR_LINEAR + cv2.INTER_CUBIC)
    ring = cv2.rotate(polar[:, int(rad * inner / outer):], cv2.ROTATE_90_COUNTERCLOCKWISE)  # outer radius on top
    step = width // n
    extra = int(step * solape)
    ring = np.hstack([ring, ring[:, :extra]])
    out = []
    for k in range(n):
        tile = cv2.resize(ring[:, k * step:k * step + step + extra], None, fx=escala, fy=escala,
                          interpolation=cv2.INTER_CUBIC)
        target = _target(path, f"dot{n}_{k}")
        cv2.imwrite(str(target), tile, [cv2.IMWRITE_JPEG_QUALITY, 92])
        out.append(target)
    return out


def desenrollar(ruta: str | Path) -> Optional[Path]:
    """Sidewall in polar coordinates: the curved text ends up in a horizontal strip.

    The outer ring (60-100 % of the radius) is saved as 2 stacked, overlapping strips (0-225° and 180-405°)
    so the image is not too elongated. Enhanced with CLAHE.
    """
    path = Path(ruta)
    img = _load(path)
    if img is None:
        return None
    cv2, np = _cv()
    c = circulo(img)
    if not c:
        return None
    cx, cy, r = c
    height, width = int(r * 0.4), int(2 * np.pi * r * 0.85)
    width = min(width, 4000)
    polar = cv2.warpPolar(img, (int(r), width), (cx, cy), r, cv2.WARP_POLAR_LINEAR)
    # warpPolar: rows = angle, columns = radius. Keep 60-100 % of the radius.
    ring = polar[:, int(r * 0.6):]
    ring = cv2.rotate(ring, cv2.ROTATE_90_COUNTERCLOCKWISE)  # outer radius on top
    ring = cv2.resize(ring, (width, height))
    # Two strips overlapping 45° so no text is split by the seam.
    half, overlap = width // 2, width // 8
    ext = np.hstack([ring, ring[:, :overlap]])
    strip = np.vstack([ext[:, :half + overlap], ext[:, half:half * 2 + overlap]])
    grey = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 16)).apply(
        cv2.cvtColor(strip, cv2.COLOR_BGR2GRAY))
    out = _target(path, "polar")
    cv2.imwrite(str(out), _shrink(grey, 3000), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return out
