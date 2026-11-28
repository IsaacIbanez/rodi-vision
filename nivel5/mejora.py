"""Level 5 frame enhancement before detection (T-112). Pure, local (OpenCV), a few ms per frame.

Rodi's hard videos: bea is dark (mean lightness L* ≈ 64/255) under a red parking light (R/G ≈ 1.30), jordi is dark
(L* ≈ 65). `mejorar(img)` only touches frames that need it:
- colour cast (R/G or B/G far from 1) → grey-world white balance;
- dark (mean L* < DARK_L) → CLAHE on the lightness channel + gamma towards TARGET_L.
Well-lit frames come back unchanged (same bytes → the LLM cache still hits).
"""
from __future__ import annotations

import math

import numpy as np

DARK_L = 85.0
TARGET_L = 115.0
CAST_MAX = 1.18   # R/G or B/G above this (or below 1/CAST_MAX) = coloured light


def _cv2():
    import cv2
    return cv2


def diagnostico(img: np.ndarray) -> dict:
    """{'L': mean lightness 0-255, 'rg': R/G, 'bg': B/G} of a BGR image."""
    cv2 = _cv2()
    small = cv2.resize(img, (160, max(1, int(160 * img.shape[0] / img.shape[1]))))
    b, g, r = (float(small[..., i].mean()) + 1e-6 for i in range(3))
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)
    return {"L": float(lab[..., 0].mean()), "rg": r / g, "bg": b / g}


def mejorar(img: np.ndarray) -> tuple[np.ndarray, list[str]]:
    """Returns (image, operations applied). Never raises: on any problem the original image comes back."""
    try:
        cv2 = _cv2()
        d = diagnostico(img)
        out, ops = img, []
        if max(d["rg"], d["bg"], 1 / d["rg"], 1 / d["bg"]) > CAST_MAX:
            f = out.reshape(-1, 3).astype(np.float32).mean(0) + 1e-6
            out = np.clip(out.astype(np.float32) * (f.mean() / f), 0, 255).astype(np.uint8)
            ops.append("balance")
        if d["L"] < DARK_L:
            lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
            l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(lab[..., 0])
            mean = max(float(l.mean()), 1.0)
            gamma = min(1.0, max(0.45, math.log(TARGET_L / 255) / math.log(mean / 255)))
            lut = np.array([((i / 255) ** gamma) * 255 for i in range(256)], np.uint8)
            lab[..., 0] = cv2.LUT(l, lut)
            out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            ops.append("clahe")
        return out, ops
    except Exception:  # noqa: BLE001 — enhancement is optional
        return img, []
