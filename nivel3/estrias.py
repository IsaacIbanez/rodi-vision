"""T-045 (D-026) — las 3 estrías desde UNA foto por rueda: 3 monedas de 1 € escalonadas.

    medir_foto(ruta | img) -> {"profundidad_mm": {interior, centro, exterior}, "monedas": [...], "avisos": [...]}
    medir(rutas) -> como moneda.medir (para api): usa la primera foto con monedas

Foto (propuesta n3 → PROTOCOLO): una moneda de pie en cada estría, ESCALONADAS a lo largo de la rueda para que
no se tapen; móvil en el HOMBRO EXTERIOR de la rueda, a ras de la banda, mirando a lo ancho (las caras de las
monedas de frente), a ~20-25 cm, sin flash ni dedos.
Cada moneda se mide sola con `nivel3.moneda` (anillo dorado + RANSAC/elipse): es su propia escala, así que da
igual que estén a distinta distancia. Asignación: la más grande en la foto es la más cercana = EXTERIOR, la
mediana = CENTRO, la más pequeña = INTERIOR. Con 2 monedas: exterior e interior si la diferencia de tamaño es
grande, si no exterior y centro (aviso). Estría sin moneda → None + "repite la foto".
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from nivel3 import moneda

ZONAS = ("interior", "centro", "exterior")


def _candidatos(img, maximo: int = 3) -> list[tuple[int, int, int, int]]:
    """Cajas (x, y, w, h) de las monedas: componentes del anillo dorado, redondos, de mayor a menor."""
    h, w = img.shape[:2]
    mascaras = moneda._mascaras(img)
    if not mascaras:
        return []
    m = mascaras[0]  # anillo dorado rellenado (convexo)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cajas = []
    for c in cs:
        a = cv2.contourArea(c)
        if a < 0.0008 * h * w or a > 0.4 * h * w:
            continue
        x, y, bw, bh = cv2.boundingRect(c)
        if not (0.6 < bw / max(bh, 1) < 3.0):
            continue
        (_, _), r = cv2.minEnclosingCircle(c)
        if a / (np.pi * r * r + 1e-6) < 0.35:
            continue
        cajas.append((a, (x, y, bw, bh)))
    cajas.sort(key=lambda t: -t[0])
    return [c for _, c in cajas[:maximo]]


PLATA_MIN = 0.25  # fracción del centro de la moneda que debe ser plateada (poco saturada y clara)


def _plata(img, g) -> float:
    """Fracción plateada del centro visible de la moneda (radio 0,55 R, por encima de la banda)."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    dentro = (xx - g["cx"]) ** 2 + (yy - g["cy"]) ** 2 < (0.55 * g["R"]) ** 2
    (lx0, ly0), (lx1, ly1) = g["linea"]
    if abs(lx1 - lx0) > 1e-6:  # solo lo que queda por encima de la superficie de la banda
        y_linea = ly0 + (xx - lx0) * (ly1 - ly0) / (lx1 - lx0)
        dentro &= yy < y_linea
    if dentro.sum() < 20:
        return 0.0
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    s, v = hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    v_ref = np.percentile(v[dentro], 90)
    plata = (s < 60) & (v > 0.55 * max(v_ref, 1)) & (v > 70)
    return float(plata[dentro].mean())


def _medir_caja(img, caja):
    x, y, bw, bh = caja
    m = int(0.6 * max(bw, bh))
    x0, y0 = max(0, x - m), max(0, y - m)
    x1, y1 = min(img.shape[1], x + bw + m), min(img.shape[0], y + bh + m)
    recorte = img[y0:y1, x0:x1]
    g = moneda.detectar(recorte)
    if g is not None and _plata(recorte, g) < PLATA_MIN:
        g = None  # sin el centro plateado del 1 € no es una moneda (mano, manga, reflejo…)
    if g is not None and not (0.4 * bw <= g["R"] <= 0.6 * bw):
        g = None  # metida en el surco se ve más de media moneda: su ancho ≈ 2R (si no, el ajuste es de otra cosa)
    mm, conf, avisos = moneda.evaluar_geometria(g)
    if g is not None:  # geometría en coordenadas de la foto entera (para la anotada)
        g = dict(g)
        g["cx"] += x0
        g["cy"] += y0
        g["linea"] = tuple((px + x0, py + y0) for px, py in g["linea"])
        if "cota" in g:
            g["cota"] = tuple((px + x0, py + y0) for px, py in g["cota"])
        if "elipse" in g:
            (ex, ey), ejes, ang = g["elipse"]
            g["elipse"] = ((ex + x0, ey + y0), ejes, ang)
    return {"caja": caja, "geo": g, "mm": mm, "conf": conf, "avisos": avisos,
            "R": float(g["R"]) if g else max(bw, bh) / 2, "x": x + bw / 2}


def medir_foto(entrada) -> dict:
    img = moneda.cargar(str(entrada)) if isinstance(entrada, (str, Path)) else entrada
    if img is None:
        return {"profundidad_mm": {z: None for z in ZONAS}, "monedas": [], "confianza": 0.0,
                "avisos": ["No se puede leer la foto."], "img": None}
    monedas = [_medir_caja(img, c) for c in _candidatos(img)]
    monedas = [m for m in monedas if m["geo"] is not None]
    if len(monedas) >= 2:  # coherencia entre monedas: tamaños parecidos y a una altura similar
        r_max = max(m["R"] for m in monedas)
        ref = max(monedas, key=lambda m: m["R"])
        monedas = [m for m in monedas if m["R"] >= 0.45 * r_max
                   and abs(m["geo"]["cy"] - ref["geo"]["cy"]) < 3 * r_max]
    avisos: list[str] = []
    prof = {z: None for z in ZONAS}
    orden = sorted(monedas, key=lambda m: -m["R"])  # más grande = más cerca = exterior
    if len(orden) == 3:
        asignadas = list(zip(("exterior", "centro", "interior"), orden))
    elif len(orden) == 2:
        grande, peq = orden
        zona_peq = "interior" if peq["R"] / grande["R"] < 0.8 else "centro"
        asignadas = [("exterior", grande), (zona_peq, peq)]
        avisos.append("Solo veo 2 monedas: pon una en cada estría (3) y repite la foto.")
    elif len(orden) == 1:
        asignadas = [("exterior", orden[0])]
        avisos.append("Solo veo 1 moneda: pon una en cada estría (3), escalonadas, y repite la foto.")
    else:
        asignadas = []
        avisos.append(moneda.AVISO_SIN_MONEDA)
    for z, m in asignadas:
        m["zona"] = z
        prof[z] = m["mm"]
        for a in m["avisos"]:
            texto = f"Estría {z}: {a[0].lower()}{a[1:]}"
            if texto not in avisos:
                avisos.append(texto)
    for z in ZONAS:
        if prof[z] is None and asignadas:
            avisos.append(f"Estría {z} sin medida: repite la foto.")
    confs = [m["conf"] for _, m in asignadas if m["mm"] is not None]
    return {"profundidad_mm": prof, "monedas": [m for _, m in asignadas], "confianza": min(confs) if confs else 0.0,
            "avisos": avisos, "img": img}


def medir(rutas: list[str]) -> dict:
    """Para api.medir: 1 foto por rueda (D-026). Si llegan varias, se queda con la que más monedas mide."""
    mejores = [medir_foto(r) for r in rutas[:3]]
    r = max(mejores, key=lambda d: sum(v is not None for v in d["profundidad_mm"].values()))
    return {"profundidad_mm": r["profundidad_mm"], "confianza": r["confianza"], "avisos": r["avisos"],
            "_foto": r}


# ---------------------------------------------------------------- banco sintético
def sintetica(mms=(6.0, 4.5, 3.0), semilla: int = 0, tam=(1500, 2000)):
    """3 monedas de pie en 3 estrías, vistas desde el hombro exterior: la exterior más cerca (más grande),
    escalonadas en horizontal. mms = (interior, centro, exterior). Devuelve (img, verdad)."""
    rnd = np.random.default_rng(semilla)
    H, W = tam
    img = np.full((H, W, 3), 48, np.float32)
    img += cv2.GaussianBlur(rnd.normal(0, 14, (H, W, 1)).astype(np.float32), (0, 0), 3)[..., None]
    base_px_mm = rnd.uniform(9, 12)
    escalas = {"exterior": base_px_mm, "centro": base_px_mm * rnd.uniform(0.78, 0.85),
               "interior": base_px_mm * rnd.uniform(0.6, 0.68)}
    xs = {"exterior": rnd.uniform(0.70, 0.78) * W, "centro": rnd.uniform(0.45, 0.53) * W,
          "interior": rnd.uniform(0.20, 0.28) * W}
    y_banda = rnd.uniform(0.55, 0.65) * H
    for z, mm in zip(ZONAS, mms):
        s = escalas[z]
        R = moneda.DIAMETRO_MM / 2 * s
        # la superficie de cada estría sube un poco con la distancia (perspectiva)
        y_t = int(y_banda - (base_px_mm - s) * 6)
        cx, cy = int(xs[z]), int(y_t - R + mm * s)
        capa = np.zeros((H, W, 3), np.uint8)
        cv2.circle(capa, (cx, cy), int(R), (60, 165, 200), -1, cv2.LINE_AA)
        cv2.circle(capa, (cx, cy), int(16.25 / 2 * s), (185, 185, 180), -1, cv2.LINE_AA)
        mascara = np.zeros((H, W), np.uint8)
        cv2.circle(mascara, (cx, cy), int(R), 255, -1, cv2.LINE_AA)
        mascara[y_t:, :] = 0
        img[y_t - 2:y_t, int(cx - 2 * R):int(cx + 2 * R)] = 75
        mf = (mascara.astype(np.float32) / 255)[..., None]
        img = img * (1 - mf) + (capa.astype(np.float32) + rnd.normal(0, 5, capa.shape)) * mf
    img[int(y_banda):, :] = np.clip(img[int(y_banda):, :] * 1.15 + 6, 0, 255)
    return np.clip(img, 0, 255).astype(np.uint8), dict(zip(ZONAS, mms))


def _banco(n: int = 20):
    errs = []
    fallos = 0
    for i in range(n):
        rnd = np.random.default_rng(700 + i)
        mms = tuple(float(v) for v in rnd.uniform(1.8, 8.0, 3))
        img, verdad = sintetica(mms, semilla=i)
        r = medir_foto(img)
        p = r["profundidad_mm"]
        fila = []
        for z in ZONAS:
            if p[z] is None:
                fallos += 1
                fila.append(f"{z[:3]} —")
            else:
                errs.append(p[z] - verdad[z])
                fila.append(f"{z[:3]} {p[z]:.1f}/{verdad[z]:.1f}")
        print(f"{i:>3}  " + "  ".join(fila))
    print(f"\nMAE {np.mean(np.abs(errs)):.3f} mm · estrías medidas {len(errs)}/{3 * n} · sin medida {fallos}")


if __name__ == "__main__":
    _banco()
