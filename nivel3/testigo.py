"""T-040 (D-024) — profundidad proporcional con el testigo de desgaste (TWI = 1,6 mm), sin accesorios.

    medir_foto(ruta | img) -> {"mm", "util_mm", "lineas": (y_sup, y_testigo, y_fondo), "confianza", "aviso"}
    comprobar(mm_testigo, mm_otro) -> aviso | None        # comprobación cruzada con moneda/plantilla

Foto del protocolo (PROTOCOLO § 1b): a ras de la goma, mirando a lo largo del surco, con el testigo en el
centro. En la columna del testigo se ven tres bordes horizontales, de arriba abajo:
  superficie de la banda (y_sup) · tope del testigo (y_t) · fondo del surco al pie del testigo (y_f).
Como el testigo mide 1,6 mm desde el fondo y los tres puntos están a la misma distancia de la cámara:
  profundidad = 1,6 × (y_f − y_sup) / (y_f − y_t)        dibujo útil = profundidad − 1,6
Si la goma está a ras del testigo (y_sup ≈ y_t) → 1,6 mm: ilegal.
Detección clásica: perfil del gradiente vertical en la franja central; si no encuentra tres bordes
coherentes y hay LLM, Gemini localiza las tres líneas (respaldo, `metodo="llm"`).
"""
from __future__ import annotations

import os
from pathlib import Path

import cv2
import numpy as np

TWI_MM = 1.6
MAX_MM = 11.0          # un neumático nuevo de turismo ronda 8-9 mm
DISCREPANCIA_MM = 1.0  # comprobación cruzada
# Photo-quality thresholds for the wear-indicator photo (T-006 re-scoped; provisional until real TWI photos).
ERROR_AVISO_MM = 0.4   # expected error (±1 px per edge) above which we ask to get closer
ERROR_MAX_MM = 1.2     # above this, no number: the indicator is too small in the photo
FUERZA_AVISO = 0.47    # relative edge strength (lineas()) below which the edges are called soft
FUERZA_MIN = 0.40      # below this the chosen lines are unreliable (synthetic: wrong lines score 0.37-0.38,
                       # good photos ≥ 0.48) → no number. Thin margin: recalibrate with real TWI photos.


def _cargar(entrada):
    img = cv2.imread(str(entrada)) if isinstance(entrada, (str, Path)) else entrada
    if img is None:
        return None
    e = 1600 / max(img.shape[:2])
    return cv2.resize(img, None, fx=e, fy=e, interpolation=cv2.INTER_AREA) if e < 1 else img


def _subpixel(a: np.ndarray, i: int) -> float:
    """Vértice de la parábola por los 3 puntos alrededor del pico (el testigo mide pocos px: cuenta)."""
    if 0 < i < len(a) - 1:
        y0, y1, y2 = a[i - 1], a[i], a[i + 1]
        den = y0 - 2 * y1 + y2
        if den != 0:
            return i + float(np.clip(0.5 * (y0 - y2) / den, -0.5, 0.5))
    return float(i)


def _picos(perfil: np.ndarray, n: int = 8, sep: int = 4) -> list[tuple[float, float]]:
    """Máximos locales de |perfil| (posición subpíxel, fuerza), separados al menos `sep` px."""
    a = np.abs(perfil)
    orden = np.argsort(-a)
    out: list[tuple[int, float]] = []
    for i in orden:
        if a[i] <= 0 or len(out) >= n:
            break
        if all(abs(int(i) - j) >= sep for j, _ in out):
            out.append((int(i), float(a[i])))
    return sorted((_subpixel(a, i), f) for i, f in out)


def lineas(img, franja: float = 0.15, centro: float = 0.5,
           fila_superficie: tuple[float, float] | None = None) -> tuple[tuple[float, float, float] | None, float]:
    """(y_sup, y_testigo, y_fondo) en px y su fuerza relativa (0-1), o (None, 0)."""
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    gris = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gris)
    g = cv2.GaussianBlur(gris, (0, 0), 1.5).astype(np.float32)
    h, w = g.shape
    x0, x1 = int(w * (centro - franja / 2)), int(w * (centro + franja / 2))
    gy = cv2.Sobel(g[:, x0:x1], cv2.CV_32F, 0, 1, ksize=3)
    # mediana por fila: un borde horizontal real cruza toda la franja; el ruido y la textura, no
    perfil = np.median(gy, axis=1)
    perfil[:3] = perfil[-3:] = 0
    picos = _picos(perfil, n=10, sep=max(3, h // 200))
    # un borde de verdad destaca sobre el "ruido" del perfil (mediana de |perfil|)
    suelo = 6.0 * float(np.median(np.abs(perfil))) + 1e-6
    picos = [(y, f) for y, f in picos if f > suelo]
    if len(picos) < 3:
        return None, 0.0
    banda = g[:, x0:x1].mean(axis=1)
    # lateral reference: columns beside the strip (left and right). In the real scene the groove interior is
    # boxed in by lighter tread blocks; full-width dark stripes (e.g. a rotated tread photo) have no such contrast.
    bw = max(x1 - x0, 4)
    lados = []
    for a, b in ((x0 - int(1.5 * bw), x0 - int(0.5 * bw)), (x1 + int(0.5 * bw), x1 + int(1.5 * bw))):
        a, b = max(0, a), min(w, b)
        if b - a >= 3:
            lados.append(g[:, a:b].mean(axis=1))
    fuerza_max = max(f for _, f in picos)
    mejor, mejor_p = None, 0.0
    for i in range(len(picos)):
        for j in range(i + 1, len(picos)):
            for k in range(j + 1, len(picos)):
                (ys, fs), (yt, ft), (yf, ff) = picos[i], picos[j], picos[k]
                t, total = yf - yt, yf - ys
                if t < 4:
                    continue
                prof = TWI_MM * total / t
                if not (TWI_MM * 1.05 <= prof <= MAX_MM):
                    continue
                # física de la escena: el interior del surco (sombra) es más oscuro que la cara del testigo
                hueco = banda[int(ys) + 1:int(yt)].mean() if int(yt) > int(ys) + 1 else 255
                cara = banda[int(yt) + 1:int(yf)].mean() if int(yf) > int(yt) + 1 else 0
                if cara - hueco < max(8.0, 0.15 * cara):  # contraste claro, no ruido
                    continue
                # the indicator sits INSIDE a groove: at the rows of the groove's interior, at least one side
                # (the tread block next to the groove) is clearly lighter than the interior
                a_, b_ = int(ys) + 1, int(yt)
                if b_ - a_ >= 2:
                    filas = banda[a_:b_]
                    # the groove interior is a uniform shadow: most of its rows are darker than the indicator face
                    # (alternating stripes are not)
                    if float(np.mean(filas < cara - max(6.0, 0.1 * cara))) < 0.7:
                        continue
                    # and it is boxed in by lighter tread blocks: per row, the lighter side minus the interior
                    # (median over rows, so a bright object on one side for a few rows does not count)
                    if lados:  # BOTH sides when available (a bright object on one side is not a tread block)
                        lado = np.min(np.vstack([l[a_:b_] for l in lados]), axis=0)
                        if float(np.median(lado - filas)) < max(10.0, 0.25 * hueco):
                            continue
                p = fs + ft + ff
                if fila_superficie is not None:  # resting mode: the surface edge must be near the expected rows
                    lo, hi = fila_superficie
                    if not (lo * h <= ys <= hi * h):
                        continue
                if p > mejor_p:
                    mejor, mejor_p = (ys, yt, yf), p
    if mejor is None:
        return None, 0.0
    return mejor, float(mejor_p / (3 * fuerza_max))


def _lineas_llm(ruta) -> tuple[tuple[int, int, int] | None, float]:
    """Respaldo: Gemini localiza las tres líneas (en milésimas de la altura de la foto)."""
    try:
        from core import llm
        if not llm.disponible() or os.environ.get("RODI_N3_SIN_LLM") == "1":
            return None, 0.0
        d = llm.pedir_json(
            "Foto de lado del surco de un neumático con el testigo de desgaste (TWI, 1,6 mm de alto) en el "
            "centro. Da la posición VERTICAL de tres líneas horizontales en la columna del testigo, en "
            "milésimas de la altura de la imagen (0 = arriba, 1000 = abajo): la superficie de la banda, el "
            "tope del testigo y el fondo del surco al pie del testigo. Responde SOLO JSON: "
            '{"superficie": n, "testigo": n, "fondo": n, "seguro": true|false}', imagenes=[str(ruta)])
        img = cv2.imread(str(ruta))
        h = img.shape[0] if img is not None else 1000
        ys = [int(float(d[k]) * h / 1000) for k in ("superficie", "testigo", "fondo")]
        if not (ys[0] < ys[1] < ys[2]):
            return None, 0.0
        return tuple(ys), 0.5 if d.get("seguro") else 0.3
    except Exception:  # noqa: BLE001
        return None, 0.0


def enderezar(img, max_deg: float = 20.0):
    """Gira la foto para que los bordes horizontales (superficie, testigo, fondo) queden horizontales: mediana
    del ángulo de los bordes fuertes casi horizontales. Devuelve (img_enderezada, ángulo_en_grados)."""
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    g = cv2.GaussianBlur(gris, (0, 0), 2).astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    fuerte = mag > np.percentile(mag, 97)
    ang = np.degrees(np.arctan2(gx[fuerte], gy[fuerte]))  # 0 = borde horizontal (gradiente vertical)
    ang = (ang + 90) % 180 - 90
    casi = np.abs(ang) < max_deg
    if casi.sum() < 50:
        return img, 0.0
    a = float(np.median(ang[casi]))
    if abs(a) < 0.3:
        return img, 0.0
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), -a, 1.0)
    return cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REPLICATE), a


def lineas_buscando(img, franja: float = 0.12, fila_superficie: tuple[float, float] | None = None):
    """Prueba franjas centradas entre el 25 % y el 75 % del ancho (el testigo no siempre queda centrado) y se
    queda con la de bordes más fuertes que cumpla la física de la escena."""
    mejor, mejor_f, mejor_c = None, 0.0, 0.5
    for c in np.arange(0.25, 0.751, 0.05):
        ls, f = lineas(img, franja=franja, centro=float(c), fila_superficie=fila_superficie)
        if ls is not None and f > mejor_f + 1e-9:
            mejor, mejor_f, mejor_c = ls, f, float(c)
    return mejor, mejor_f, mejor_c


# Resting mode (idea of Nil, approved by orq 19:44): the phone stands on its long edge ON the tread, camera at
# tread level looking along the groove at the indicator. The edge on the tread fixes the roll (no deskew needed)
# and the lens sits a few mm above the tread, so the tread-surface edge at the indicator appears just below the
# image centre: rows 45-80 % of the height (looser than "exact row" because it depends on the distance).
FILA_SUPERFICIE_APOYADO = (0.45, 0.80)
# The depth itself does NOT depend on where the phone has its camera (it is a ratio scaled by the 1.6 mm
# indicator). What depends on it is how high the lens sits above the tread: rest the phone on the edge CLOSEST
# to the camera (usually the top edge) so the lens is 1-2 cm above the rubber and sees the indicator's face.
INSTRUCCIONES_APOYADO = (
    "1. Apoya el móvil sobre la banda por el canto MÁS CERCANO a la cámara (normalmente el de arriba), con la "
    "cámara mirando a lo largo del surco hacia el testigo de desgaste.",
    "2. Deja el testigo a 3-6 cm de la cámara, en el centro de la pantalla; sin flash, con luz de lado si puedes.",
    "3. Haz la foto sin mover el móvil (si no enfoca, toca el testigo en la pantalla).",
)


def medir_foto(entrada, metodo: str = "auto", apoyado: bool = False) -> dict:
    """`apoyado=True`: photo taken with the phone resting on its edge on the tread (see INSTRUCCIONES_APOYADO):
    no deskew (the roll is fixed by the tread) and the surface edge is searched near the image centre."""
    img = _cargar(entrada)
    if img is None:
        return {"mm": None, "util_mm": None, "lineas": None, "confianza": 0.0, "aviso": "No se puede leer la foto."}
    try:  # exposure / blur first (nivel3/calidad.py): a black, burnt or very blurred photo is not measured
        from nivel3 import calidad
        grave, avisos_calidad = calidad.revisar(img)
    except Exception:  # noqa: BLE001
        grave, avisos_calidad = False, []
    if grave:
        return {"mm": None, "util_mm": None, "lineas": None, "confianza": 0.0,
                "aviso": " ".join(avisos_calidad) or "Repite la foto.", "avisos": avisos_calidad}
    if apoyado:
        giro = 0.0
        ls, conf, centro = (None, 0.0, 0.5) if metodo == "llm" else lineas_buscando(
            img, fila_superficie=FILA_SUPERFICIE_APOYADO)
        if metodo != "llm":  # the prior can be wrong for a given photo: keep the free search if clearly stronger
            img2, giro2 = enderezar(img)
            ls2, conf2, centro2 = lineas_buscando(img2)
            if ls2 is not None and (ls is None or conf2 > 1.3 * conf):
                ls, conf, centro, img, giro = ls2, conf2, centro2, img2, giro2
    else:
        img, giro = enderezar(img)
        ls, conf, centro = (None, 0.0, 0.5) if metodo == "llm" else lineas_buscando(img)
    usado = "clasico"
    if ls is None and metodo in ("auto", "llm") and isinstance(entrada, (str, Path)):
        ls, conf = _lineas_llm(entrada)
        usado = "llm"
    if ls is None:
        return {"mm": None, "util_mm": None, "lineas": None, "confianza": 0.0,
                "aviso": "No distingo el testigo de desgaste: foto de lado del surco, a ras y con el testigo nítido."}
    ys, yt, yf = ls
    mm = TWI_MM * (yf - ys) / (yf - yt)
    h_twi, h_total = yf - yt, yf - ys
    # Expected error from ±1 px on each edge: the indicator is small, so its height in px drives the precision.
    err = mm * float(np.hypot(1.0 / max(h_twi, 1e-6), 1.0 / max(h_total, 1e-6)))
    confianza = float(np.clip(0.4 + 0.5 * conf, 0, 0.9))
    avisos: list[str] = []
    if conf < FUERZA_MIN:
        return {"mm": None, "util_mm": None, "lineas": (float(ys), float(yt), float(yf)), "confianza": 0.0,
                "aviso": "No distingo bien el testigo: acércate a 3-6 cm, con luz de lado, y repite.",
                "metodo": usado, "img": img, "giro_deg": giro, "franja_centro": centro, "error_estimado_mm": err}
    if err > ERROR_MAX_MM:  # far too small to trust a number
        return {"mm": None, "util_mm": None, "lineas": (float(ys), float(yt), float(yf)), "confianza": 0.0,
                "aviso": "El testigo sale demasiado pequeño en la foto: acércate a 3-6 cm y repite.",
                "metodo": usado, "img": img, "giro_deg": giro, "franja_centro": centro, "error_estimado_mm": err}
    if err > ERROR_AVISO_MM:
        avisos.append("Acércate un poco más al testigo: la medida será más precisa.")
        confianza *= 0.7
    if min(abs(centro - 0.25), abs(centro - 0.75)) < 0.01:  # best strip at the edge of the search range
        avisos.append("Centra el testigo en la foto y repite si puedes.")
        confianza *= 0.85
    if conf < FUERZA_AVISO:
        avisos.append("Los bordes del testigo se ven poco nítidos: luz de lado y sin moverte.")
        confianza *= 0.8
    if mm <= TWI_MM * 1.15:
        avisos.insert(0, "La goma está casi a ras del testigo: 1,6 mm o menos (ilegal).")
    return {"mm": float(mm), "util_mm": float(max(0.0, mm - TWI_MM)), "lineas": (float(ys), float(yt), float(yf)),
            "confianza": round(confianza, 2), "aviso": " ".join(avisos) or None, "avisos": avisos, "metodo": usado,
            "img": img, "giro_deg": giro, "franja_centro": centro, "error_estimado_mm": round(err, 2)}


def comprobar(mm_testigo: float | None, mm_otro: float | None, otro: str = "la moneda") -> str | None:
    """Comprobación cruzada (D-024): aviso si el testigo y la moneda/plantilla discrepan > 1 mm."""
    if mm_testigo is None or mm_otro is None:
        return None
    d = abs(mm_testigo - mm_otro)
    if d > DISCREPANCIA_MM:
        c = lambda v: f"{v:.1f}".replace(".", ",")  # noqa: E731
        return (f"El testigo de desgaste ({c(mm_testigo)} mm) y {otro} ({c(mm_otro)} mm) no coinciden "
                f"({c(d)} mm): repite las fotos o compruébalo en el taller.")
    return None


# ---------------------------------------------------------------- banco sintético
def sintetica(mm: float, semilla: int = 0, px_mm: float | None = None, tam=(1200, 1600),
              ruido: float = 6.0, desenfoque: float = 1.0, apoyado: bool = False):
    """Vista a lo largo del surco a la altura del testigo: tacos claros a los lados, surco oscuro, cara del
    testigo (gris medio) de 1,6 mm sobre el fondo. Devuelve (img, verdad_mm)."""
    rnd = np.random.default_rng(semilla)
    H0, W0 = tam
    SS = 4  # supermuestreo: bordes en posiciones subpíxel reales (la verdad no se redondea a píxel)
    H, W = H0 * SS, W0 * SS
    s = (px_mm if px_mm is not None else rnd.uniform(18, 40)) * SS
    img = np.full((H, W), 25.0)                                  # fondo lejano oscuro
    y_sup = int(H * (rnd.uniform(0.5, 0.65) if apoyado else rnd.uniform(0.25, 0.4)))
    y_f = int(round(y_sup + mm * s))
    y_t = int(round(y_f - TWI_MM * s))
    cx = W / 2 + rnd.uniform(-0.03, 0.03) * W
    ancho = rnd.uniform(9, 13) * s                               # ancho del surco
    xl, xr = int(cx - ancho / 2), int(cx + ancho / 2)
    goma = rnd.uniform(70, 95)
    img[y_sup:, :xl] = goma                                      # tacos a los lados (sección)
    img[y_sup:, xr:] = goma
    img[y_sup:y_f, xl:xr] = rnd.uniform(15, 30)                  # interior del surco, en sombra
    img[y_t:y_f, xl:xr] = goma * rnd.uniform(0.75, 0.9)          # cara del testigo
    img[y_f:, :] = goma * rnd.uniform(0.95, 1.05)                # goma bajo el fondo
    img[:y_sup, :] = rnd.uniform(110, 170)                       # lo que se ve por encima de la banda
    img = cv2.resize(img, (W0, H0), interpolation=cv2.INTER_AREA)
    H, W = H0, W0
    img += cv2.GaussianBlur(rnd.normal(0, 10, (H, W)), (0, 0), 3)  # textura de la goma
    img = cv2.GaussianBlur(img, (0, 0), desenfoque) + rnd.normal(0, ruido, (H, W))
    img = np.clip(img, 0, 255).astype(np.uint8)
    return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), float(mm)


def _banco(n: int = 30):
    errs = []
    for i in range(n):
        mm = float(np.random.default_rng(500 + i).uniform(1.7, 8.5))
        img, v = sintetica(mm, semilla=i)
        r = medir_foto(img, metodo="clasico")
        e = None if r["mm"] is None else r["mm"] - v
        errs.append(e)
        print(f"{i:>3} real {v:4.1f} medido {('—' if e is None else f'{v + e:4.1f}')} "
              f"error {('—' if e is None else f'{e:+.2f}')} {r.get('aviso') or ''}")
    ok = [e for e in errs if e is not None]
    print(f"\nMAE {np.mean(np.abs(ok)):.3f} mm · sesgo {np.mean(ok):+.3f} · medidas {len(ok)}/{n}")


if __name__ == "__main__":
    import sys
    rutas = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not rutas:
        _banco()
    for ruta in rutas:  # py -m nivel3.testigo foto.jpg [--apoyado]
        r = medir_foto(ruta, apoyado="--apoyado" in sys.argv)
        mm = r.get("mm")
        print(f"{ruta}: " + (f"{mm:.1f} mm (dibujo útil {r['util_mm']:.1f} mm, {r.get('metodo')}, giro "
                             f"{r.get('giro_deg', 0):.1f}°)" if mm is not None else f"sin medida — {r.get('aviso')}"))
