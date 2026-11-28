"""Banco de pruebas sintético del N2: flancos generados con su etiqueta.

    python -m nivel2.sintetico            # genera data/sintetico/nivel2/ (12 imágenes)
    python -m nivel2.evaluar --dir data/sintetico/nivel2

Texto en relieve (gris claro con sombra) sobre goma oscura, curvado siguiendo el neumático,
con una degradación por imagen: limpia, ruido, desenfoque, reflejo, giro, poco contraste,
perspectiva, combinada. No son fotos reales: sirven para ver qué variante (A/B/C) falla y por
qué antes de tener datos, no para dar el % final.
"""
from __future__ import annotations

import argparse
import csv
import math
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DIR = Path("data/sintetico/nivel2")
FUENTES = ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
DEGRADACIONES = ("limpia", "ruido", "desenfoque", "reflejo", "giro", "contraste_bajo",
                 "perspectiva", "combinada")


def _fuente(tam: int):
    for f in FUENTES:
        try:
            return ImageFont.truetype(f, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def codigo_aleatorio(rnd: random.Random) -> tuple[str, str]:
    """(texto medida+servicio, texto DOT)"""
    ancho = rnd.choice([175, 185, 195, 205, 215, 225, 235, 245, 255])
    perfil = rnd.choice([35, 40, 45, 50, 55, 60, 65, 70])
    llanta = rnd.choice([14, 15, 16, 17, 18, 19])
    ic = rnd.randint(82, 102)
    vel = rnd.choice("THVWY")
    zr = "ZR" if vel in "WY" and rnd.random() < 0.4 else "R"
    xl = " XL" if rnd.random() < 0.3 else ""
    planta = "".join(rnd.choice("ABCDEFHJKLMNPRTUVWXY0123456789") for _ in range(4))
    lote = "".join(rnd.choice("ABCDEFHJKLMNPRTUVWXY0123456789") for _ in range(4))
    fecha = f"{rnd.randint(1, 52):02d}{rnd.randint(18, 25):02d}"
    return f"{ancho}/{perfil} {zr}{llanta} {ic}{vel}{xl}", f"DOT {planta} {lote} {fecha}"


def _texto_en_arco(img: Image.Image, texto: str, c: tuple[int, int], radio: float,
                   ang_centro: float, tam: int, gris: int, rnd: random.Random) -> None:
    """Letras en relieve siguiendo un arco; la parte de arriba de cada letra mira hacia fuera."""
    fuente = _fuente(tam)
    anchos = [fuente.getlength(ch) + tam * 0.08 for ch in texto]
    total = sum(anchos)
    ang = ang_centro - math.degrees(total / radio) / 2
    for ch, w in zip(texto, anchos):
        a = ang + math.degrees(w / 2 / radio)
        ang += math.degrees(w / radio)
        if ch == " ":
            continue
        lado = tam * 2
        capa = Image.new("LA", (lado, lado), (0, 0))
        d = ImageDraw.Draw(capa)
        o = lado // 2 - tam // 2
        d.text((o + 2, o + 2), ch, font=fuente, fill=(5, 200))       # sombra
        d.text((o, o), ch, font=fuente, fill=(gris + rnd.randint(-8, 8), 255))  # relieve
        capa = capa.rotate(-(a + 90), resample=Image.BICUBIC)
        x = c[0] + radio * math.cos(math.radians(a)) - lado / 2
        y = c[1] + radio * math.sin(math.radians(a)) - lado / 2
        img.paste(capa.convert("RGBA").convert("RGB"), (int(x), int(y)), capa.split()[1])


def generar_flanco(medida: str, dot: str, degradacion: str, semilla: int) -> np.ndarray:
    rnd = random.Random(semilla)
    W, H = 1400, 1100
    fondo = rnd.randint(150, 210)
    img = Image.new("RGB", (W, H), (fondo, fondo, fondo - 10))
    d = ImageDraw.Draw(img)
    c = (W // 2 + rnd.randint(-60, 60), H // 2 + rnd.randint(-40, 40))
    R = rnd.randint(470, 520)
    goma = rnd.randint(28, 45)
    d.ellipse([c[0] - R, c[1] - R, c[0] + R, c[1] + R], fill=(goma, goma, goma))
    rl = int(R * 0.58)
    d.ellipse([c[0] - rl, c[1] - rl, c[0] + rl, c[1] + rl], fill=(150, 150, 155))  # llanta
    d.ellipse([c[0] - rl + 30, c[1] - rl + 30, c[0] + rl - 30, c[1] + rl - 30], fill=(110, 110, 115))
    letras = goma + rnd.randint(35, 60)
    _texto_en_arco(img, medida, c, R * 0.82, -90 + rnd.uniform(-20, 20), 58, letras, rnd)
    _texto_en_arco(img, dot, c, R * 0.84, rnd.uniform(-10, 40), 40, letras, rnd)
    _texto_en_arco(img, "TUBELESS", c, R * 0.84, 180 + rnd.uniform(-20, 20), 36, letras, rnd)
    a = np.array(img)[:, :, ::-1].copy()

    if degradacion in ("ruido", "combinada"):
        a = np.clip(a + np.random.default_rng(semilla).normal(0, 14, a.shape), 0, 255).astype(np.uint8)
    if degradacion in ("desenfoque", "combinada"):
        a = cv2.GaussianBlur(a, (0, 0), 2.2 if degradacion == "desenfoque" else 1.4)
    if degradacion in ("reflejo", "combinada"):
        capa = np.zeros(a.shape[:2], np.float32)
        cv2.ellipse(capa, (c[0] + rnd.randint(-200, 200), c[1] - int(R * 0.75)),
                    (260, 90), rnd.randint(-30, 30), 0, 360, 1.0, -1)
        capa = cv2.GaussianBlur(capa, (0, 0), 45)[..., None]
        a = np.clip(a + capa * 170, 0, 255).astype(np.uint8)
    if degradacion == "contraste_bajo":
        a = cv2.convertScaleAbs(a, alpha=0.45, beta=60)
    if degradacion in ("giro", "combinada"):
        M = cv2.getRotationMatrix2D((W / 2, H / 2), rnd.choice([-1, 1]) * rnd.uniform(25, 60), 1)
        a = cv2.warpAffine(a, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
    if degradacion == "perspectiva":
        o = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
        dx, dy = W * 0.18, H * 0.06
        p = np.float32([[dx, dy], [W - dx, 0], [W, H], [0, H - dy]])
        a = cv2.warpPerspective(a, cv2.getPerspectiveTransform(o, p), (W, H),
                                borderMode=cv2.BORDER_REPLICATE)
    return a


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=12)
    ap.add_argument("--dir", default=str(DIR))
    a = ap.parse_args()
    destino = Path(a.dir)
    destino.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(2026)
    filas = []
    for i in range(a.n):
        medida, dot = codigo_aleatorio(rnd)
        deg = DEGRADACIONES[i % len(DEGRADACIONES)]
        img = generar_flanco(medida, dot, deg, semilla=i)
        nombre = f"sint_{i:02d}_{deg}.jpg"
        cv2.imwrite(str(destino / nombre), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        filas.append({"archivo": nombre, "codigo": f"{medida} {dot}", "notas": deg})
    with open(destino / "etiquetas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["archivo", "codigo", "notas"])
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} flancos sintéticos en {destino}")


if __name__ == "__main__":
    main()
