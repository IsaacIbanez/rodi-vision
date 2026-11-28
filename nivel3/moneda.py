"""Candidato A (método principal, D-013/D-016) — moneda de 1 € de pie en el surco.

Geometría: la moneda (Ø 23,25 mm) entra hasta el fondo del surco; lo que la banda tapa es la
profundidad. Con la foto de frente (cara de la moneda hacia la cámara):
  1. segmenta la moneda (blob claro/metálico sobre goma oscura),
  2. ajusta un círculo robusto al borde visible → centro y radio R px (escala = 23,25 mm / 2R),
  3. los puntos del contorno claramente DENTRO del círculo son el corte recto de la banda:
     se ajusta una recta (vale aunque la foto esté torcida),
  4. profundidad = R + distancia (con signo) del centro a esa recta, en mm.
Una foto = una zona. Sin moneda → None + aviso claro para el recepcionista.
~25 ms por foto en CPU.
"""
from __future__ import annotations

import cv2
import numpy as np

DIAMETRO_MM = 23.25
LADO_TRABAJO = 1200
AVISO_SIN_MONEDA = "No veo la moneda: métela de pie en el surco, de cara al móvil, y repite la foto."


def _mascaras(img):
    """Máscaras candidatas de la moneda, de más a menos fiable.

    1) Anillo DORADO: la goma es gris (saturación ~0) y el latón del 1 € es amarillo-anaranjado;
       se rellena por dentro (centro plateado). Aguanta sombras y bandas claras.
    2) Brillo (Otsu sobre V ecualizado): por si la luz de la sala apaga el color.
    """
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hue, s, v = hsv[..., 0].astype(np.int16), hsv[..., 1], hsv[..., 2]
    k5, k9 = np.ones((5, 5), np.uint8), np.ones((9, 9), np.uint8)
    out = []
    oro = ((hue >= 8) & (hue <= 38) & (v > 40)).astype(np.uint8) * s
    oro = cv2.GaussianBlur(oro, (5, 5), 0)
    if oro.max() > 60:
        _, m = cv2.threshold(oro, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k5)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k9)
        # Rellena el centro plateado. Con la moneda muy metida el anillo queda abierto (una "C"),
        # pero lo visible (círculo cortado por una recta) es convexo → envolvente convexa.
        relleno = np.zeros_like(m)
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for c in cs:
            if cv2.contourArea(c) > 50:
                cv2.fillConvexPoly(relleno, cv2.convexHull(c), 255)
        out.append(relleno)
    vv = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)).apply(v)
    _, m = cv2.threshold(cv2.GaussianBlur(vv, (7, 7), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k5)
    out.append(cv2.morphologyEx(m, cv2.MORPH_CLOSE, k9))
    return out


def _blob_moneda(img):
    for m in _mascaras(img):
        c = _mejor_contorno(m, img.shape[:2])
        if c is not None:
            return c
    return None


def _mejor_contorno(m, forma):
    h, w = forma
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    mejor, mejor_p = None, 0.0
    for c in cs:
        a = cv2.contourArea(c)
        if a < 0.0015 * h * w or a > 0.6 * h * w:
            continue
        x, y, bw, bh = cv2.boundingRect(c)
        if not (0.6 < bw / max(bh, 1) < 3.0):
            continue
        # redondez del trozo visible: área / área del círculo que lo envuelve
        (_, _), r = cv2.minEnclosingCircle(c)
        llenado = a / (np.pi * r * r + 1e-6)
        if llenado < 0.35:
            continue
        # puntúa: grande, redondo y cerca del centro (el protocolo pide la moneda centrada)
        cx, cy = x + bw / 2, y + bh / 2
        d = np.hypot((cx - w / 2) / w, (cy - h / 2) / h)
        p = a * llenado * (1.0 - d)
        if p > mejor_p:
            mejor, mejor_p = c, p
    return mejor


def _circulo(pts):
    x, y = pts[:, 0].astype(float), pts[:, 1].astype(float)
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    b = x ** 2 + y ** 2
    (cx, cy, c), *_ = np.linalg.lstsq(A, b, rcond=None)
    return cx, cy, float(np.sqrt(max(c + cx ** 2 + cy ** 2, 1e-6)))


def _circulo_robusto(pts, iteraciones=300, semilla=0):
    """RANSAC de 3 puntos + refinado: ignora el corte recto de la banda y los reflejos."""
    rnd = np.random.default_rng(semilla)
    ancho = np.ptp(pts[:, 0])
    rmin, rmax = 0.35 * ancho, 0.8 * ancho  # el ancho visible ≈ diámetro (salvo moneda muy tapada)
    mejor, mejor_n = None, 0
    n = len(pts)
    for _ in range(iteraciones):
        a, b, c = pts[rnd.choice(n, 3, replace=False)]
        try:
            cx, cy, R = _circulo(np.array([a, b, c]))
        except np.linalg.LinAlgError:
            continue
        if not (rmin < R < rmax):
            continue
        tol = max(1.5, 0.012 * R)
        k = int((np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - R) < tol).sum())
        if k > mejor_n:
            mejor, mejor_n = (cx, cy, R), k
    if mejor is None:
        cx, cy, R = _circulo(pts)
        return cx, cy, R, pts
    cx, cy, R = mejor
    for _ in range(2):
        ok = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - R) < max(1.5, 0.015 * R)
        if ok.sum() < 20:
            break
        cx, cy, R = _circulo(pts[ok])
    usa = pts[np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - R) < max(1.5, 0.015 * R)]
    return cx, cy, R, usa


def _recta(pts):
    """Recta por PCA: (punto, dirección unitaria)."""
    p0 = pts.mean(axis=0)
    _, _, vt = np.linalg.svd(pts - p0)
    d = vt[0]
    return p0, d / np.linalg.norm(d)


def detectar(img) -> dict | None:
    """Geometría de la moneda en `img` (BGR, ya reescalada) o None.

    {"cx","cy","R","linea": ((x0,y0),(x1,y1)), "tapado_px", "mm", "residuo", "inclinacion_deg"}
    """
    c = _blob_moneda(img)
    if c is None:
        return None
    pts = c.reshape(-1, 2).astype(float)
    if len(pts) < 40:
        return None
    cx, cy, R, borde = _circulo_robusto(pts)
    elipse = _elipse_robusta(pts)
    # Elipse (foto desde arriba/lado: la cara de la moneda se ve acortada) si es claramente
    # mejor que el círculo; si no, círculo (más estable).
    if elipse is not None and elipse["b"] / elipse["a"] < 0.95 and elipse["n"] > 1.1 * len(borde):
        (ex, ey), a, b, ang = elipse["c"], elipse["a"], elipse["b"], elipse["ang"]
    else:
        (ex, ey), a, b, ang = (cx, cy), R, R, 0.0
    # T: imagen → plano de la cara de la moneda (círculo de radio a, centro en el origen)
    co, si = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    Rot = np.array([[co, si], [-si, co]])          # gira -ang
    S = np.diag([1.0, a / b])                       # estira el eje corto hasta el largo
    L = S @ Rot
    Linv = np.linalg.inv(L)
    centro = np.array([ex, ey])
    q = (pts - centro) @ L.T
    r = np.hypot(q[:, 0], q[:, 1])
    cuerda = q[r < a * 0.94]
    if len(cuerda) < 10:
        return None  # moneda entera a la vista: no está metida en el surco
    p0, d = _recta(cuerda)
    n = np.array([-d[1], d[0]])
    abajo = L @ np.array([0.0, 1.0])
    if np.dot(n, abajo) < 0:
        n = -n  # normal hacia la banda (hacia abajo en la foto)
    tapado = float(a + np.dot(-p0, n))  # radio + distancia del centro a la superficie (con signo)
    en_imagen = lambda v: tuple((np.asarray(v) @ Linv.T + centro).tolist())  # noqa: E731
    fondo = n * a
    lado = d * a * 1.15
    if np.dot(Linv @ d, [1.0, 0.0]) < 0:
        lado = -lado  # cota a la derecha de la moneda
    res = float(np.abs(r[np.abs(r - a) < 0.015 * a] - a).mean() / a) if (np.abs(r - a) < 0.015 * a).any() else 1.0
    di = Linv @ d
    return {
        "cx": float(ex), "cy": float(ey), "R": float(a),
        "elipse": ((float(ex), float(ey)), (float(2 * a), float(2 * b)), float(ang)),
        "linea": (en_imagen(p0 - d * a * 1.3), en_imagen(p0 + d * a * 1.3)),
        "cota": (en_imagen(fondo + lado), en_imagen(fondo - n * tapado + lado)),
        "tapado_px": tapado, "mm": float(tapado * DIAMETRO_MM / (2 * a)),
        "residuo": res, "inclinacion_deg": float(np.degrees(np.arctan2(di[1], di[0]))),
        "cobertura": float((np.abs(r - a) < 0.015 * a).mean()),
        "acortamiento": float(b / a),
    }


def _normaliza_elipse(pts, c, a, b, ang):
    co, si = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    u = (pts[:, 0] - c[0]) * co + (pts[:, 1] - c[1]) * si
    v = -(pts[:, 0] - c[0]) * si + (pts[:, 1] - c[1]) * co
    return np.hypot(u / a, v / b)


def _elipse_robusta(pts, iteraciones=300, semilla=1):
    """RANSAC de 5 puntos con cv2.fitEllipse; None si no hay una elipse plausible."""
    rnd = np.random.default_rng(semilla)
    ancho = np.ptp(pts[:, 0])
    n = len(pts)
    p32 = pts.astype(np.float32)
    mejor, mejor_n = None, 0
    for _ in range(iteraciones):
        muestra = p32[rnd.choice(n, 5, replace=False)]
        try:
            (ex, ey), (w, h), ang = cv2.fitEllipse(muestra)
        except cv2.error:
            continue
        a, b = max(w, h) / 2, min(w, h) / 2
        if not (0.35 * ancho < a < 0.8 * ancho) or b < 0.5 * a:
            continue
        if h > w:
            ang += 90.0  # que `a` vaya siempre sobre el eje u
        k = int((np.abs(_normaliza_elipse(pts, (ex, ey), a, b, ang) - 1) < 0.012).sum())
        if k > mejor_n:
            mejor, mejor_n = ((ex, ey), a, b, ang), k
    if mejor is None:
        return None
    for _ in range(2):
        ok = np.abs(_normaliza_elipse(pts, *mejor) - 1) < 0.015
        if ok.sum() < 20:
            break
        (ex, ey), (w, h), ang = cv2.fitEllipse(p32[ok])
        a, b = max(w, h) / 2, min(w, h) / 2
        if h > w:
            ang += 90.0
        mejor = ((ex, ey), a, b, ang)
    k = int((np.abs(_normaliza_elipse(pts, *mejor) - 1) < 0.015).sum())
    return {"c": mejor[0], "a": mejor[1], "b": mejor[2], "ang": mejor[3], "n": k}


def cargar(ruta: str):
    img = cv2.imread(ruta)
    if img is None:
        return None
    escala = LADO_TRABAJO / max(img.shape[:2])
    if escala < 1:
        img = cv2.resize(img, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
    return img


def evaluar_geometria(g: dict | None) -> tuple[float | None, float, list[str]]:
    if g is None:
        return None, 0.0, [AVISO_SIN_MONEDA]
    mm, res = g["mm"], g["residuo"]
    if not (0.0 <= mm <= 12.0):
        return None, 0.0, ["La moneda no parece estar dentro del surco: métela hasta el fondo y repite."]
    avisos = []
    conf = float(np.clip(1.0 - res * 20, 0.1, 0.9))
    if g["R"] < 45:
        avisos.append("Moneda pequeña en la foto: acércate un palmo (~15 cm).")
        conf *= 0.7
    if res > 0.03:
        avisos.append("Borde de la moneda poco nítido: la medida puede fallar.")
    if abs(abs(g["inclinacion_deg"]) % 180 - 0) > 20 and abs(abs(g["inclinacion_deg"]) - 180) > 20:
        avisos.append("Foto muy torcida: pon el móvil recto.")
        conf *= 0.8
    return mm, conf, avisos


def medir_foto(ruta: str) -> tuple[float | None, float, list[str]]:
    img = cargar(ruta)
    if img is None:
        return None, 0.0, ["No se puede leer la imagen."]
    return evaluar_geometria(detectar(img))


ZONAS = ("interior", "centro", "exterior")


def por_zonas(vals: list) -> dict:
    """D-023: 3 fotos → interior, centro, exterior (en ese orden); 1 foto → toda la banda (la misma medida
    en las 3); 2 fotos → interior y centro (exterior sin foto). Una estría sin medida queda en None."""
    if len(vals) == 1:
        return {z: vals[0] for z in ZONAS}
    return {z: (vals[i] if i < len(vals) else None) for i, z in enumerate(ZONAS)}


def medir(rutas: list[str]) -> dict:
    """Una foto por estría (interior, centro, exterior) o una de toda la banda. Ver `por_zonas`."""
    fotos = []
    for r in rutas[:3]:
        img = cargar(r)
        g = detectar(img) if img is not None else None
        mm, conf, av = evaluar_geometria(g) if img is not None else (None, 0.0, ["No se puede leer la imagen."])
        fotos.append({"ruta": r, "img": img, "geo": g, "mm": mm, "conf": conf, "avisos": av})
    avisos = []
    for f in fotos:
        avisos += [a for a in f["avisos"] if a not in avisos]
    confs = [f["conf"] for f in fotos if f["mm"] is not None]
    return {"profundidad_mm": por_zonas([f["mm"] for f in fotos]), "confianza": min(confs) if confs else 0.0,
            "avisos": avisos, "_fotos": fotos}
