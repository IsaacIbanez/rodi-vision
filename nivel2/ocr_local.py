"""Plan B del N2 sin APIs externas (D-010): OCR en CPU en el propio portátil.

    leer(ruta) -> {"texto": str, "confianza": 0-1, "avisos": [str]}   (nunca lanza)

Autor: n3 (carpeta de n12, acordado por mensaje). `leer_flanco(..., proveedor="local")` lo
llama sobre el recorte (A), el realce CLAHE (B) y el desenrollado polar (C) y vota.

Motor: el primero instalado de RapidOCR (`pip install rapidocr_onnxruntime`, recomendado:
PaddleOCR en onnxruntime, sin torch), EasyOCR o Tesseract (pytesseract + binario).
Fuerza uno con RODI_OCR=rapid|easy|tesseract.

El texto del flanco es goma negra en relieve sobre goma negra: además de la imagen tal cual,
se prueban variantes que convierten el relieve en contraste (CLAHE y "luz rasante sintética":
gradiente direccional, como la sombra que deja una linterna de lado) y la imagen girada 180°
(la mitad inferior del flanco sale boca abajo). Se queda la lectura que más campos del N1
reconoce; a igualdad, la de mayor confianza del OCR.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

_MOTOR = None  # (nombre, función(img_bgr) -> [(texto, conf, (x, y))])
LADO_MAX = 1600


def _cv():
    import cv2
    import numpy as np
    return cv2, np


# ---------------------------------------------------------------- motores OCR
VERSION_RAPID = None  # "rapidocr 3.x" o "rapidocr_onnxruntime 1.x" (informativo)


def _caja(caja, txt, conf):
    xs, ys = [float(p[0]) for p in caja], [float(p[1]) for p in caja]
    return (str(txt), float(conf), (min(xs), min(ys), max(ys) - min(ys)))


def _motor_rapid():
    """RapidOCR con cualquiera de sus dos paquetes (mismos modelos PaddleOCR, distinta API):
    - `rapidocr` ≥ 3 (Python 3.13+): eng(img) -> objeto con .boxes / .txts / .scores (None si nada)
    - `rapidocr_onnxruntime` 1.x (Python ≤ 3.12): eng(img) -> ([[caja, texto, conf], ...], tiempos)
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
    pytesseract.get_tesseract_version()  # falla si no está el binario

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
    """(nombre, fn) del primer motor disponible, o (None, None)."""
    global _MOTOR
    if _MOTOR is None:
        pedido = os.environ.get("RODI_OCR", "").strip().lower()
        orden = [pedido] if pedido in _MOTORES else list(_MOTORES)
        _MOTOR = (None, None)
        for n in orden:
            try:
                _MOTOR = (n, _MOTORES[n]())
                break
            except Exception:  # noqa: BLE001 — no instalado o sin binario
                continue
    return _MOTOR


# ---------------------------------------------------------------- imagen
def _cargar(ruta):
    cv2, np = _cv()
    img = cv2.imdecode(np.fromfile(str(ruta), np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None
    try:  # fotos de móvil: respeta la orientación EXIF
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
    """Relieve → contraste: derivada direccional (luz de lado) normalizada a 0-255."""
    cv2, np = _cv()
    g = cv2.GaussianBlur(gris, (3, 3), 0).astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    a = np.deg2rad(angulo_deg)
    d = gx * np.cos(a) + gy * np.sin(a)
    lim = np.percentile(np.abs(d), 99) + 1e-6
    return np.clip(128 + 127 * d / lim, 0, 255).astype(np.uint8)


def variantes(img):
    """[(nombre, img_bgr)] en orden de prioridad (la primera gana empates)."""
    cv2, _ = _cv()
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gris)
    vs = [("tal_cual", img), ("clahe", cv2.cvtColor(clahe, cv2.COLOR_GRAY2BGR)),
          ("rasante", cv2.cvtColor(rasante(gris), cv2.COLOR_GRAY2BGR))]
    vs += [(f"{n}_180", cv2.rotate(v, cv2.ROTATE_180)) for n, v in vs[:2]]
    return vs


# ---------------------------------------------------------------- lectura
def _a_texto(cajas) -> str:
    """Ordena por líneas (y) y dentro de cada línea por x."""
    if not cajas:
        return ""
    alto = sorted(c[2][2] for c in cajas)[len(cajas) // 2] or 10
    filas = sorted(cajas, key=lambda c: (round(c[2][1] / (alto * 0.8)), c[2][0]))
    return re.sub(r"\s+", " ", " ".join(t for t, _, _ in filas)).strip()


_REGLAS = [
    (r"(?:D0T|DO7|D07|P0T|POT|0OT|DQT|D0O)(?=\s?[A-Z]{0,3}[0-9])", "DOT"),  # DOT mal leído (XPOT6DTA)
    (r"\bX(?=DOT)", "XL "),  # XDOT -> XL DOT (la L del XL se pierde pegada al DOT)
    (r"(?<=[A-Z])(?=DOT)", " "),  # ...XDOT -> ... DOT
    (r"DOT(?=[0-9A-Z])", "DOT "),  # DOT7RET -> DOT 7RET
    (r"\b(Z?R)(1[0-9]|2[0-4])(\d{2,3}(?:/\d{2,3})?)\s?([A-Z])", r"\1\2 \3\4"),  # R1692W -> R16 92W
    (r"\b(\d{2,3}(?:/\d{2,3})?[A-Z])(XL|RF)\b", r"\1 \2"),  # 92WXL -> 92W XL
    (r"\b(\d{3})\s*/\s*(\d{2})\s*(Z?R)\s*(\d{2})", r"\1/\2 \3\4"),  # 205 / 55R 16 -> 205/55 R16
]


# Confianza del OCR × cuántos grupos del N1 salen (medida, servicio, DOT): sin medida ni DOT la
# lectura casi no vale, y `motor="auto"` del N2 debe pasar enseguida al modelo barato (D-014).
_FACTOR_CAMPOS = {0: 0.15, 1: 0.5, 2: 0.75, 3: 1.0}


def normalizar(texto: str) -> str:
    """Separa lo que el OCR pega (sin espacios entre letras de goma)."""
    t = texto.upper()
    for patron, sust in _REGLAS:
        t = re.sub(patron, sust, t)
    return re.sub(r"\s+", " ", t).strip()


def _campos(texto: str) -> int:
    """Cuántos grupos del N1 salen del texto (medida, servicio, dot)."""
    try:
        from nivel1.api import interpretar
        p = interpretar(texto)
    except Exception:  # noqa: BLE001
        return 0
    return (p.get("ancho_mm") is not None and p.get("llanta_pulgadas") is not None) \
        + (p.get("indice_carga") is not None) + (p.get("dot") is not None)


def tiras_polares(img, max_ancho: int = 1600):
    """Si se ve el neumático entero: corona exterior desenrollada (texto en horizontal, borde
    exterior arriba) y troceada por los HUECOS sin texto, para no partir el DOT ni la medida.
    Devuelve [] si no se encuentra el círculo."""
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
    # energía de "texto" por columna; el mínimo (hueco) es donde se corta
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
    """Mejor lectura de una imagen entre sus variantes: (texto, conf, variante)."""
    mejor = ("", 0.0, None)
    for var, im in intentos(img):
        cajas = fn(im)
        texto = _a_texto(cajas)
        conf = sum(c for _, c, _ in cajas) / len(cajas) if cajas else 0.0
        if (len(texto) * conf) > (len(mejor[0]) * mejor[1]):
            mejor = (texto, conf, var)
    return mejor


def _girada(img, nombre):
    """RapidOCR corrige solo el giro de 180° (clasificador de ángulo); los otros motores no."""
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


def leer(ruta_imagen) -> dict:
    nombre, fn = motor()
    if fn is None:
        return {"texto": "", "confianza": 0.0,
                "avisos": ["OCR local no instalado: pip install rapidocr_onnxruntime"]}
    try:
        img = _cargar(Path(ruta_imagen))
        if img is None:
            return {"texto": "", "confianza": 0.0, "avisos": ["No se puede abrir la imagen."]}
        tiras = tiras_polares(img)
        mejor = None  # (campos, conf, texto, variante)
        # 1) tiras desenrolladas (si hay neumático entero), 2) la imagen tal cual; primero sin
        #    realce y, si no salen los 3 grupos, con CLAHE / luz rasante.
        # La luz rasante es la que mejor lee en el banco sintético; la imagen sin desenrollar
        # (texto curvo) casi nunca aporta si hay tiras, así que va al final.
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
            if clave[0] >= 3:  # medida + servicio + DOT: no hace falta seguir
                break
        campos, conf, texto, var = mejor
        avisos = [] if texto else ["El OCR local no ha encontrado texto: repite la foto con luz de lado."]
        if texto and campos == 0:
            avisos.append("El OCR local no reconoce medida ni DOT en el texto leído.")
        return {"texto": texto, "confianza": round(conf * _FACTOR_CAMPOS[campos], 2), "avisos": avisos,
                "motor": nombre, "version_ocr": VERSION_RAPID if nombre == "rapid" else None, "variante": var}
    except Exception as e:  # noqa: BLE001 — el contrato prohíbe propagar
        return {"texto": "", "confianza": 0.0, "avisos": [f"OCR local falló ({type(e).__name__})."]}
