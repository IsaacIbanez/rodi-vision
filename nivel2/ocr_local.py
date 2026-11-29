"""N2 engine without external APIs (D-010/D-032): OCR on the laptop's CPU.

    leer(ruta) -> {"texto": str, "confianza": 0-1, "avisos": [str]}   (never raises)

Author: n3 (in n12's folder, agreed by message). `leer_flanco(..., motor="local"|"auto")` calls it once on the
tyre crop; it tries its own variants inside.

Engine: the first installed of RapidOCR (`pip install "rapidocr>=3"`, recommended: PaddleOCR models on
onnxruntime, no torch), EasyOCR or Tesseract (pytesseract + binary). Force one with RODI_OCR=rapid|easy|tesseract.

Sidewall text is black embossed rubber on black rubber: besides the image as is, variants that turn the relief
into contrast are tried (CLAHE and "synthetic raking light": a directional gradient, like the shadow a side torch
leaves) plus the image rotated 180° (the lower half of the sidewall is upside down). The read with most N1 fields
wins; on a tie, the one with the highest OCR confidence. User-facing warnings stay in Spanish (D-028).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

_MOTOR = None  # (name, function(img_bgr) -> [(text, conf, (x, y))])
LADO_MAX = 1600  # T-181: tried 3200 on the full-res crop: the local leg got WORSE (52 → 48/80); the model gets full res


def _cv():
    import cv2
    import numpy as np
    return cv2, np


# ---------------------------------------------------------------- OCR engines
VERSION_RAPID = None  # "rapidocr 3.x" or "rapidocr_onnxruntime 1.x" (informative)


def _caja(caja, txt, conf):
    xs, ys = [float(p[0]) for p in caja], [float(p[1]) for p in caja]
    return (str(txt), float(conf), (min(xs), min(ys), max(ys) - min(ys)))


def _motor_rapid():
    """RapidOCR from either of its two packages (same PaddleOCR models, different API):
    - `rapidocr` ≥ 3 (Python 3.13+): eng(img) -> object with .boxes / .txts / .scores (None if nothing)
    - `rapidocr_onnxruntime` 1.x (Python ≤ 3.12): eng(img) -> ([[box, text, conf], ...], timings)
    """
    global VERSION_RAPID
    try:
        from rapidocr import RapidOCR  # 3.x
        eng = RapidOCR()
        VERSION_RAPID = "rapidocr " + _version("rapidocr")

        def f(img):
            r = eng(img)
            if r is None or getattr(r, "boxes", None) is None or getattr(r, "txts", None) is None:
                return []
            return [_caja(c, t, s) for c, t, s in zip(r.boxes, r.txts, r.scores)]
        return f
    except ImportError:
        pass
    from rapidocr_onnxruntime import RapidOCR  # 1.x
    eng = RapidOCR()
    VERSION_RAPID = "rapidocr_onnxruntime " + _version("rapidocr_onnxruntime")

    def f(img):
        res, _ = eng(img)
        return [_caja(c, t, s) for c, t, s in (res or [])]
    return f


def _version(paquete: str) -> str:
    try:
        from importlib.metadata import version
        return version(paquete)
    except Exception:  # noqa: BLE001
        return "?"


def _motor_easy():
    import easyocr
    eng = easyocr.Reader(["en"], gpu=False, verbose=False)

    def f(img):
        out = []
        for caja, txt, conf in eng.readtext(img):
            xs, ys = [p[0] for p in caja], [p[1] for p in caja]
            out.append((txt, float(conf), (min(xs), min(ys), max(ys) - min(ys))))
        return out
    return f


def _motor_tesseract():
    import pytesseract
    pytesseract.get_tesseract_version()  # fails if the binary is missing

    def f(img):
        d = pytesseract.image_to_data(img, config="--psm 11", output_type=pytesseract.Output.DICT)
        out = []
        for txt, conf, x, y, h in zip(d["text"], d["conf"], d["left"], d["top"], d["height"]):
            if txt.strip() and float(conf) >= 0:
                out.append((txt, float(conf) / 100, (x, y, h)))
        return out
    return f


_MOTORES = {"rapid": _motor_rapid, "easy": _motor_easy, "tesseract": _motor_tesseract}


def motor():
    """(name, fn) of the first available engine, or (None, None)."""
    global _MOTOR
    if _MOTOR is None:
        pedido = os.environ.get("RODI_OCR", "").strip().lower()
        orden = [pedido] if pedido in _MOTORES else list(_MOTORES)
        _MOTOR = (None, None)
        for n in orden:
            try:
                _MOTOR = (n, _MOTORES[n]())
                break
            except Exception:  # noqa: BLE001 — not installed or no binary
                continue
    return _MOTOR


# ---------------------------------------------------------------- image
def _cargar(ruta):
    cv2, np = _cv()
    img = cv2.imdecode(np.fromfile(str(ruta), np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None
    try:  # phone photos: honour the EXIF orientation
        from PIL import Image
        with Image.open(ruta) as im:
            o = im.getexif().get(0x0112, 1)
        giro = {3: cv2.ROTATE_180, 6: cv2.ROTATE_90_CLOCKWISE, 8: cv2.ROTATE_90_COUNTERCLOCKWISE}
        if o in giro:
            img = cv2.rotate(img, giro[o])
    except Exception:  # noqa: BLE001
        pass
    h, w = img.shape[:2]
    e = LADO_MAX / max(h, w)
    if e < 1:
        img = cv2.resize(img, (int(w * e), int(h * e)), interpolation=cv2.INTER_AREA)
    return img


def rasante(gris, angulo_deg: float = 135.0):
    """Relief → contrast: directional derivative (side light) normalised to 0-255."""
    cv2, np = _cv()
    g = cv2.GaussianBlur(gris, (3, 3), 0).astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    a = np.deg2rad(angulo_deg)
    d = gx * np.cos(a) + gy * np.sin(a)
    lim = np.percentile(np.abs(d), 99) + 1e-6
    return np.clip(128 + 127 * d / lim, 0, 255).astype(np.uint8)


def variantes(img):
    """[(name, img_bgr)] in priority order (the first one wins ties)."""
    cv2, _ = _cv()
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gris)
    vs = [("tal_cual", img), ("clahe", cv2.cvtColor(clahe, cv2.COLOR_GRAY2BGR)),
          ("rasante", cv2.cvtColor(rasante(gris), cv2.COLOR_GRAY2BGR))]
    vs += [(f"{n}_180", cv2.rotate(v, cv2.ROTATE_180)) for n, v in vs[:2]]
    return vs


# ---------------------------------------------------------------- reading
def _a_texto(cajas) -> str:
    """Sort by lines (y) and, within each line, by x."""
    if not cajas:
        return ""
    alto = sorted(c[2][2] for c in cajas)[len(cajas) // 2] or 10
    filas = sorted(cajas, key=lambda c: (round(c[2][1] / (alto * 0.8)), c[2][0]))
    return re.sub(r"\s+", " ", " ".join(t for t, _, _ in filas)).strip()


_REGLAS = [
    (r"(?:D0T|DO7|D07|P0T|POT|0OT|DQT|D0O)(?=\s?[A-Z]{0,3}[0-9])", "DOT"),  # misread DOT (XPOT6DTA)
    (r"\bX(?=DOT)", "XL "),  # XDOT -> XL DOT (the L of XL gets lost stuck to DOT)
    (r"(?<=[A-Z])(?=DOT)", " "),  # ...XDOT -> ... DOT
    (r"DOT(?=[0-9A-Z])", "DOT "),  # DOT7RET -> DOT 7RET
    (r"\b(Z?R)(1[0-9]|2[0-4])(\d{2,3}(?:/\d{2,3})?)\s?([A-Z])", r"\1\2 \3\4"),  # R1692W -> R16 92W
    (r"\b(\d{2,3}(?:/\d{2,3})?[A-Z])(XL|RF)\b", r"\1 \2"),  # 92WXL -> 92W XL
    (r"\b(\d{3})\s*/\s*(\d{2})\s*(Z?R)\s*(\d{2})", r"\1/\2 \3\4"),  # 205 / 55R 16 -> 205/55 R16
]


# OCR confidence × how many N1 groups come out (size, service, DOT): without size or DOT the read is nearly
# worthless, and N2 `motor="auto"` must quickly fall back to the cheap model (D-014).
_FACTOR_CAMPOS = {0: 0.15, 1: 0.5, 2: 0.75, 3: 1.0}


def normalizar(texto: str) -> str:
    """Splits what the OCR glues together (no spaces between rubber letters)."""
    t = texto.upper()
    for patron, sust in _REGLAS:
        t = re.sub(patron, sust, t)
    return re.sub(r"\s+", " ", t).strip()


def _campos(texto: str) -> int:
    """How many N1 groups come out of the text (size, service, dot)."""
    try:
        from nivel1.api import interpretar
        from nivel2.postproceso import corregir   # T-132: score each plan as it will be parsed (fixed text)
        p = interpretar(corregir(texto))
    except Exception:  # noqa: BLE001
        return 0
    return (p.get("ancho_mm") is not None and p.get("llanta_pulgadas") is not None) \
        + (p.get("indice_carga") is not None) + (p.get("dot") is not None)


def _tiene_medida(texto: str) -> bool:
    try:
        from nivel1.api import interpretar
        from nivel2.postproceso import corregir
        p = interpretar(corregir(texto or ""))
    except Exception:  # noqa: BLE001
        return False
    return p.get("ancho_mm") is not None and p.get("llanta_pulgadas") is not None


TESELA_PX, PASO_PX = 900, 650   # tiles of the ×2 image, ~28 % overlap so no code is cut in every tile


def _pasada_teselas(fn, img) -> tuple[str, float]:
    """T-155 second pass for small text: image ×2 (Lanczos) + CLAHE + unsharp, OCR per overlapping tile.
    Measured on Didac's whole-wheel photos (code 19-31 px high): 3 of 6 recover a correct size, +4-6 s, and no
    wrong size on the other 3. Polar unwrapping + upscaling was tried and read a WRONG size once: not used."""
    cv2, _ = _cv()
    h0, w0 = img.shape[:2]
    if max(h0, w0) > 1600:  # bounded cost and RAM (≤ 3200 px after ×2, ~15 tiles), the scale it was measured on
        e = 1600 / max(h0, w0)
        img = cv2.resize(img, (int(w0 * e), int(h0 * e)), interpolation=cv2.INTER_AREA)
    big = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
    g = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(cv2.cvtColor(big, cv2.COLOR_BGR2GRAY))
    g = cv2.addWeighted(g, 1.6, cv2.GaussianBlur(g, (0, 0), 2), -0.6, 0)
    big = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)
    h, w = big.shape[:2]
    textos, confs = [], []
    # The grid starts half a step in: on the wheel crop that leer_flanco passes, the code then falls inside a tile
    # more often (12/13/14 recovered vs 13 only with the grid at 0; measured, T-155).
    for y in range(PASO_PX // 2, max(1, h - TESELA_PX // 4), PASO_PX):
        for x in range(PASO_PX // 2, max(1, w - TESELA_PX // 4), PASO_PX):
            cajas = fn(big[y:y + TESELA_PX, x:x + TESELA_PX])
            if cajas:
                textos.append(_a_texto(cajas))
                confs.append(sum(c for _, c, _ in cajas) / len(cajas))
    return normalizar(" ".join(textos)), (sum(confs) / len(confs) if confs else 0.0)


def tiras_polares(img, max_ancho: int = 1600):
    """If the whole tyre is visible: outer ring unwrapped (horizontal text, outer edge on top) and cut at the
    GAPS without text, so the DOT and the size are never split. Returns [] if the circle is not found."""
    cv2, np = _cv()
    try:
        from nivel2.preproceso import circulo
        c = circulo(img)
    except Exception:  # noqa: BLE001
        c = None
    if not c:
        return []
    cx, cy, r = c
    ancho = int(min(2 * np.pi * r * 0.85, 6000))
    polar = cv2.warpPolar(img, (int(r), ancho), (cx, cy), r, cv2.WARP_POLAR_LINEAR)
    corona = cv2.rotate(polar[:, int(r * 0.6):], cv2.ROTATE_90_COUNTERCLOCKWISE)
    corona = cv2.resize(corona, (ancho, max(40, int(r * 0.4))))
    gris = cv2.cvtColor(corona, cv2.COLOR_BGR2GRAY)
    # "text" energy per column; the minimum (gap) is where it is cut
    e = np.abs(cv2.Sobel(gris.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)).mean(axis=0)
    k = max(5, ancho // 60)
    e = np.convolve(np.r_[e[-k:], e, e[:k]], np.ones(k) / k, mode="same")[k:-k]
    inicio = int(np.argmin(e))
    corona, e = np.roll(corona, -inicio, axis=1), np.roll(e, -inicio)
    n = max(1, int(np.ceil(ancho / max_ancho)))
    cortes = [0]
    for i in range(1, n):
        ideal, v = i * ancho // n, ancho // (3 * n)
        cortes.append(ideal - v + int(np.argmin(e[ideal - v: ideal + v])))
    cortes.append(ancho)
    return [corona[:, a:b] for a, b in zip(cortes, cortes[1:]) if b - a > 20]


def _leer_img(fn, img, intentos):
    """Best read of an image among its variants: (text, conf, variant)."""
    mejor = ("", 0.0, None)
    for var, im in intentos(img):
        cajas = fn(im)
        texto = _a_texto(cajas)
        conf = sum(c for _, c, _ in cajas) / len(cajas) if cajas else 0.0
        if (len(texto) * conf) > (len(mejor[0]) * mejor[1]):
            mejor = (texto, conf, var)
    return mejor


def _girada(img, nombre):
    """RapidOCR fixes the 180° rotation itself (angle classifier); the other engines do not."""
    if motor()[0] == "rapid":
        return []
    cv2, _ = _cv()
    return [(nombre + "_180", cv2.rotate(img, cv2.ROTATE_180))]


def _tal_cual(img):
    return [("tal_cual", img)] + _girada(img, "tal_cual")


def _rasante(img):
    cv2, _ = _cv()
    r = cv2.cvtColor(rasante(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)), cv2.COLOR_GRAY2BGR)
    return [("rasante", r)] + _girada(r, "rasante")


def _clahe(img):
    return [v for v in variantes(img) if v[0].startswith("clahe")][: 1 if motor()[0] == "rapid" else 2]


def leer(ruta_imagen, teselas: bool = True) -> dict:
    nombre, fn = motor()
    if fn is None:
        return {"texto": "", "confianza": 0.0,
                "avisos": ["OCR local no instalado: pip install rapidocr_onnxruntime"]}
    try:
        img = _cargar(Path(ruta_imagen))
        if img is None:
            return {"texto": "", "confianza": 0.0, "avisos": ["No se puede abrir la imagen."]}
        tiras = tiras_polares(img)
        mejor = None  # (fields, conf, text, variant)
        # 1) unwrapped strips (if the whole tyre is visible), 2) the image as is; first without enhancement and,
        #    if the 3 groups do not come out, with CLAHE / raking light.
        # Raking light reads best on the synthetic bench; the non-unwrapped image (curved text) rarely helps
        # when there are strips, so it goes last.
        base = [("polar", tiras)] if tiras else []
        planes = [(f"{n}+rasante", ims, _rasante) for n, ims in base] \
            + [(n, ims, _tal_cual) for n, ims in base] \
            + [(f"{n}+clahe", ims, _clahe) for n, ims in base] \
            + [("imagen", [img], _tal_cual), ("imagen+rasante", [img], _rasante)]
        for plan, imgs, intentos in planes:
            lect = [_leer_img(fn, im, intentos) for im in imgs]
            texto = normalizar(" ".join(t for t, _, _ in lect if t))
            confs = [c for t, c, _ in lect if t]
            conf = sum(confs) / len(confs) if confs else 0.0
            clave = (_campos(texto), conf, texto, plan)
            if mejor is None or clave[:2] > mejor[:2]:
                mejor = clave
            if clave[0] >= 3:  # size + service + DOT: no need to go on
                break
        if teselas and not _tiene_medida(mejor[2]):
            # T-155: no size in any plan → small text (whole wheel ~1 m away): one more pass on the image upscaled
            # ×2 in overlapping tiles. Only kept if it reads MORE groups; the N1 rules still validate the size.
            t2, c2 = _pasada_teselas(fn, img)
            clave = (_campos(t2), c2, t2, "teselas_x2")
            if t2 and clave[:2] > mejor[:2]:
                mejor = clave
        campos, conf, texto, var = mejor
        avisos = [] if texto else ["El OCR local no ha encontrado texto: repite la foto con luz de lado."]
        if texto and campos == 0:
            avisos.append("El OCR local no reconoce medida ni DOT en el texto leído.")
        return {"texto": texto, "confianza": round(conf * _FACTOR_CAMPOS[campos], 2), "avisos": avisos,
                "motor": nombre, "version_ocr": VERSION_RAPID if nombre == "rapid" else None, "variante": var}
    except Exception as e:  # noqa: BLE001 — the contract forbids raising
        return {"texto": "", "confianza": 0.0, "avisos": [f"OCR local falló ({type(e).__name__})."]}
