"""Fotos sintéticas de la variante `moneda` (para tests y robustez, no para medir el error real).

Moneda de 1 € de pie en un surco, cara hacia la cámara: anillo dorado (Ø 23,25 mm) con centro
plateado (Ø ~16 mm). La banda tapa la parte de abajo: lo tapado = profundidad del surco.

    py -m nivel3.sintetico            # genera data/sintetico/nivel3/*.jpg + verdad.csv
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

DIAM_MM = 23.25
CENTRO_MM = 16.25
DIR = Path(__file__).resolve().parent.parent / "data" / "sintetico" / "nivel3"
DEGRADACIONES = ("limpia", "desenfoque", "sombra", "torcida", "oscura", "ruido", "lejos", "reflejo",
                 "perspectiva", "perspectiva_torcida")


def generar(mm: float, degradacion: str = "limpia", semilla: int = 0, px_mm: float = 14.0,
            tam=(1200, 1600)) -> np.ndarray:
    rnd = np.random.default_rng(semilla)
    if degradacion == "lejos":
        px_mm *= 0.45
    h, w = tam
    # goma: gris oscuro con textura
    img = np.full((h, w, 3), 48, np.float32)
    img += cv2.GaussianBlur(rnd.normal(0, 14, (h, w, 1)).astype(np.float32), (0, 0), 3)[..., None]
    # superficie de la banda en y_t; por encima, el fondo del surco (más oscuro) y las paredes
    y_t = int(h * 0.62 + rnd.integers(-40, 40))
    cx = int(w / 2 + rnd.integers(-80, 80))
    ancho_surco = int(11 * px_mm)
    img[: y_t, :] *= 0.55  # al fondo, detrás de la moneda, la otra pared del surco (en sombra)
    R = DIAM_MM / 2 * px_mm
    cy = y_t - R + mm * px_mm  # el borde inferior de la moneda queda mm por debajo de la superficie
    capa = np.zeros((h, w, 3), np.uint8)
    mascara = np.zeros((h, w), np.uint8)
    cv2.circle(capa, (cx, int(cy)), int(R), (60, 165, 200), -1, cv2.LINE_AA)  # dorado (BGR)
    cv2.circle(capa, (cx, int(cy)), int(CENTRO_MM / 2 * px_mm), (185, 185, 180), -1, cv2.LINE_AA)  # plata
    cv2.circle(mascara, (cx, int(cy)), int(R), 255, -1, cv2.LINE_AA)
    # relieve de la moneda (anillos y un "1")
    cv2.circle(capa, (cx, int(cy)), int(R * 0.93), (40, 130, 170), 2, cv2.LINE_AA)
    cv2.putText(capa, "1", (cx - int(R * 0.25), int(cy + R * 0.3)), cv2.FONT_HERSHEY_SIMPLEX,
                R / 30, (140, 140, 140), max(2, int(R / 12)), cv2.LINE_AA)
    capa = capa.astype(np.float32) + rnd.normal(0, 6, capa.shape).astype(np.float32)
    mascara[y_t:, :] = 0  # la banda (en primer plano) tapa la parte metida en el surco
    m = (mascara.astype(np.float32) / 255)[..., None]
    img = img * (1 - m) + capa * m
    # canto de la banda en primer plano: algo más claro, con una línea de borde
    img[y_t:, :] = np.clip(img[y_t:, :] * 1.15 + 6, 0, 255)
    img[y_t - 1:y_t + 1, :] = 75
    del ancho_surco

    if degradacion == "desenfoque":
        img = cv2.GaussianBlur(img, (0, 0), 3.0)
    elif degradacion == "sombra":
        x = np.linspace(0, 1, w)[None, :, None]
        img = img * (0.35 + 0.65 * x)
    elif degradacion == "torcida":
        M = cv2.getRotationMatrix2D((cx, y_t), float(rnd.choice([-8, 8])), 1.0)
        img = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    elif degradacion.startswith("perspectiva"):
        # móvil por encima de la banda (~35°): el plano de la moneda se acorta en vertical
        f = 0.82
        M = np.float32([[1, 0, 0], [0, f, (1 - f) * y_t]])
        if degradacion.endswith("torcida"):
            R2 = cv2.getRotationMatrix2D((cx, y_t), 10.0, 1.0)
            M = (np.vstack([R2, [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]]))[:2].astype(np.float32)
        img = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    elif degradacion == "oscura":
        img = img * 0.35
    elif degradacion == "ruido":
        img = img + rnd.normal(0, 18, img.shape)
    elif degradacion == "reflejo":
        yy, xx = np.mgrid[0:h, 0:w]
        img = img + 120 * np.exp(-(((xx - cx - R) ** 2) + (yy - cy) ** 2) / (2 * (R * 0.5) ** 2))[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DIR))
    a = ap.parse_args(argv)
    d = Path(a.dir)
    d.mkdir(parents=True, exist_ok=True)
    filas = []
    for i, deg in enumerate(DEGRADACIONES):
        for j, mm in enumerate((1.8, 3.4, 5.6, 7.9)):
            nombre = f"m_{deg}_{mm:.1f}.jpg"
            cv2.imwrite(str(d / nombre), generar(mm, deg, semilla=i * 10 + j))
            filas.append({"foto": nombre, "degradacion": deg, "mm_real": mm})
    with open(d / "verdad.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, ["foto", "degradacion", "mm_real"])
        wr.writeheader()
        wr.writerows(filas)
    print(f"{len(filas)} fotos sintéticas en {d}")


if __name__ == "__main__":
    main()
