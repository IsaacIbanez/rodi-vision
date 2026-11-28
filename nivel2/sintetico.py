"""Synthetic N2 test bench: generated sidewalls with their label.

    python -m nivel2.sintetico            # writes data/sintetico/nivel2/ (12 images)
    python -m nivel2.evaluar --dir data/sintetico/nivel2

Embossed text (light grey with a shadow) on dark rubber, curved along the tyre, with one degradation per image:
clean, noise, blur, glare, rotation, low contrast, perspective, combined. Not real photos: they show which read
(A/B/C) fails and why before having data, not the final %.
Public names (`generar_flanco`, `codigo_aleatorio`, `DEGRADACIONES`) and the degradation names (they end up in
file names and in the `notas` column) are kept (D-028 phase 1). The random-call order is unchanged, so the
images are byte-identical to the previous version.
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
FONTS = ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
DEGRADACIONES = ("limpia", "ruido", "desenfoque", "reflejo", "giro", "contraste_bajo",
                 "perspectiva", "combinada")


def _font(size: int):
    for f in FONTS:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def codigo_aleatorio(rnd: random.Random) -> tuple[str, str]:
    """(size+service text, DOT text)"""
    width = rnd.choice([175, 185, 195, 205, 215, 225, 235, 245, 255])
    aspect = rnd.choice([35, 40, 45, 50, 55, 60, 65, 70])
    rim = rnd.choice([14, 15, 16, 17, 18, 19])
    load = rnd.randint(82, 102)
    speed = rnd.choice("THVWY")
    zr = "ZR" if speed in "WY" and rnd.random() < 0.4 else "R"
    xl = " XL" if rnd.random() < 0.3 else ""
    plant = "".join(rnd.choice("ABCDEFHJKLMNPRTUVWXY0123456789") for _ in range(4))
    batch = "".join(rnd.choice("ABCDEFHJKLMNPRTUVWXY0123456789") for _ in range(4))
    date = f"{rnd.randint(1, 52):02d}{rnd.randint(18, 25):02d}"
    return f"{width}/{aspect} {zr}{rim} {load}{speed}{xl}", f"DOT {plant} {batch} {date}"


def _text_on_arc(img: Image.Image, text: str, c: tuple[int, int], radius: float,
                 centre_angle: float, size: int, grey: int, rnd: random.Random) -> None:
    """Embossed letters along an arc; the top of each letter faces outwards."""
    font = _font(size)
    widths = [font.getlength(ch) + size * 0.08 for ch in text]
    total = sum(widths)
    ang = centre_angle - math.degrees(total / radius) / 2
    for ch, w in zip(text, widths):
        a = ang + math.degrees(w / 2 / radius)
        ang += math.degrees(w / radius)
        if ch == " ":
            continue
        side = size * 2
        layer = Image.new("LA", (side, side), (0, 0))
        d = ImageDraw.Draw(layer)
        o = side // 2 - size // 2
        d.text((o + 2, o + 2), ch, font=font, fill=(5, 200))       # shadow
        d.text((o, o), ch, font=font, fill=(grey + rnd.randint(-8, 8), 255))  # emboss
        layer = layer.rotate(-(a + 90), resample=Image.BICUBIC)
        x = c[0] + radius * math.cos(math.radians(a)) - side / 2
        y = c[1] + radius * math.sin(math.radians(a)) - side / 2
        img.paste(layer.convert("RGBA").convert("RGB"), (int(x), int(y)), layer.split()[1])


def generar_flanco(medida: str, dot: str, degradacion: str, semilla: int) -> np.ndarray:
    """One synthetic sidewall (BGR) with the given size text, DOT text and degradation."""
    rnd = random.Random(semilla)
    W, H = 1400, 1100
    background = rnd.randint(150, 210)
    img = Image.new("RGB", (W, H), (background, background, background - 10))
    d = ImageDraw.Draw(img)
    c = (W // 2 + rnd.randint(-60, 60), H // 2 + rnd.randint(-40, 40))
    R = rnd.randint(470, 520)
    rubber = rnd.randint(28, 45)
    d.ellipse([c[0] - R, c[1] - R, c[0] + R, c[1] + R], fill=(rubber, rubber, rubber))
    rl = int(R * 0.58)
    d.ellipse([c[0] - rl, c[1] - rl, c[0] + rl, c[1] + rl], fill=(150, 150, 155))  # rim
    d.ellipse([c[0] - rl + 30, c[1] - rl + 30, c[0] + rl - 30, c[1] + rl - 30], fill=(110, 110, 115))
    letters = rubber + rnd.randint(35, 60)
    _text_on_arc(img, medida, c, R * 0.82, -90 + rnd.uniform(-20, 20), 58, letters, rnd)
    _text_on_arc(img, dot, c, R * 0.84, rnd.uniform(-10, 40), 40, letters, rnd)
    _text_on_arc(img, "TUBELESS", c, R * 0.84, 180 + rnd.uniform(-20, 20), 36, letters, rnd)
    a = np.array(img)[:, :, ::-1].copy()

    if degradacion in ("ruido", "combinada"):
        a = np.clip(a + np.random.default_rng(semilla).normal(0, 14, a.shape), 0, 255).astype(np.uint8)
    if degradacion in ("desenfoque", "combinada"):
        a = cv2.GaussianBlur(a, (0, 0), 2.2 if degradacion == "desenfoque" else 1.4)
    if degradacion in ("reflejo", "combinada"):
        glare = np.zeros(a.shape[:2], np.float32)
        cv2.ellipse(glare, (c[0] + rnd.randint(-200, 200), c[1] - int(R * 0.75)),
                    (260, 90), rnd.randint(-30, 30), 0, 360, 1.0, -1)
        glare = cv2.GaussianBlur(glare, (0, 0), 45)[..., None]
        a = np.clip(a + glare * 170, 0, 255).astype(np.uint8)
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
    out_dir = Path(a.dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(2026)
    rows = []
    for i in range(a.n):
        size, dot = codigo_aleatorio(rnd)
        deg = DEGRADACIONES[i % len(DEGRADACIONES)]
        img = generar_flanco(size, dot, deg, semilla=i)
        name = f"sint_{i:02d}_{deg}.jpg"
        cv2.imwrite(str(out_dir / name), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        rows.append({"archivo": name, "codigo": f"{size} {dot}", "notas": deg})
    with open(out_dir / "etiquetas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["archivo", "codigo", "notas"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} synthetic sidewalls in {out_dir}")


if __name__ == "__main__":
    main()
