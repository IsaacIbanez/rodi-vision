"""T-026 — profundidad con la plantilla (T-025): 2 ArUco en el plano de la banda + moneda de pie en la ranura.

    medir_foto(ruta | img) -> dict | None     # None si no se ven los 2 ArUco (→ modo moneda sola)
    medir(rutas) -> {"profundidad_mm", "confianza", "avisos", "_fotos"}

Geometría (nivel3/plantilla/plantilla.json): origen = centro de la ranura, x hacia el ArUco 1, y en el
papel, z hacia arriba (fuera de la banda). La tarjeta apoyada = plano z=0 = superficie de la banda.
1. Los 8 vértices de los 2 ArUco dan la homografía tarjeta→imagen; de ella sale la focal (Zhang, una
   vista, punto principal en el centro) y la pose de la cámara (solvePnP).
2. La moneda entra de pie por la ranura hasta el fondo del surco: su punto más alto está en la vertical
   del centro de la ranura, (0, 0, h). Se busca en la foto el píxel de la moneda más alto a lo largo de la
   proyección de esa vertical y se despeja h.
3. profundidad = 23,25 − h − grosor de la tarjeta (RODI_N3_GROSOR_MM, 0 si va en papel).
Mediana de las fotos de cada zona si hay varias.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
DIAMETRO = 23.25
R_MONEDA = DIAMETRO / 2
R_PLATA = 16.25 / 2
H_MAX = 30.0  # mm: altura máxima plausible del borde superior de la moneda sobre la tarjeta
PX_MM_MIN = 5.0  # px por mm de la vertical: por debajo, la altura de la moneda apenas se ve
LADO_TRABAJO = 3000  # px: el móvil a un palmo da ~10 px/mm; reducir más pierde precisión


def geometria() -> dict:
    with open(AQUI / "plantilla" / "plantilla.json", encoding="utf-8") as f:
        g = json.load(f)
    return {"dic": getattr(cv2.aruco, g["diccionario"]), "lado": float(g["lado_aruco_mm"]),
            "centros": {int(k): tuple(v["centro"]) for k, v in g["arucos"].items()},
            "ranura": (float(g["ranura"]["largo_mm"]), float(g["ranura"]["ancho_mm"]))}


def _esquinas_mm(centro, lado):
    """Esquinas del ArUco en mm, en el orden de OpenCV (sup-izq, sup-der, inf-der, inf-izq) con y hacia
    arriba en el papel."""
    cx, cy = centro
    m = lado / 2
    return np.array([[cx - m, cy + m], [cx + m, cy + m], [cx + m, cy - m], [cx - m, cy - m]], np.float64)


def detectar_arucos(img, g=None):
    g = g or geometria()
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX  # esquinas a subpíxel: la pose manda en el error
    params.cornerRefinementWinSize = 7
    params.cornerRefinementMaxIterations = 60
    params.cornerRefinementMinAccuracy = 0.01
    det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(g["dic"]), params)
    gris = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    esquinas, ids, _ = det.detectMarkers(gris)
    if ids is None:
        return {}
    out = {}
    for c, i in zip(esquinas, ids.ravel()):
        if int(i) in g["centros"]:
            out[int(i)] = c.reshape(4, 2).astype(np.float64)
    return out


def _focal_desde_homografia(H, cx, cy):
    """Zhang con una vista: r1·r2 = 0 y |r1| = |r2| con K = [[f,0,cx],[0,f,cy],[0,0,1]]."""
    T = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], float)
    h = T @ H
    h1, h2 = h[:, 0], h[:, 1]
    cand = []
    den1 = h1[2] * h2[2]
    if abs(den1) > 1e-12:
        cand.append(-(h1[0] * h2[0] + h1[1] * h2[1]) / den1)
    den2 = h1[2] ** 2 - h2[2] ** 2
    if abs(den2) > 1e-12:
        cand.append(-(h1[0] ** 2 + h1[1] ** 2 - h2[0] ** 2 - h2[1] ** 2) / den2)
    fs = [np.sqrt(c) for c in cand if c > 0]
    return float(np.median(fs)) if fs else None


def pose(arucos: dict, forma, g=None):
    """(K, rvec, tvec, error_px) o None. Necesita los 2 ArUco (8 puntos coplanares)."""
    g = g or geometria()
    if len(arucos) < 2:
        return None
    obj, img = [], []
    for i, esq in arucos.items():
        obj.append(_esquinas_mm(g["centros"][i], g["lado"]))
        img.append(esq)
    obj, img = np.vstack(obj), np.vstack(img)
    h, w = forma[:2]
    cx, cy = w / 2, h / 2
    H, _ = cv2.findHomography(obj, img)
    f = _focal_desde_homografia(H, cx, cy) if H is not None else None
    if f is None or not (0.3 * max(w, h) < f < 6 * max(w, h)):
        f = 1.0 * max(w, h)  # vista casi frontal: la focal no se puede despejar; valor típico de móvil
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]], float)
    obj3 = np.c_[obj, np.zeros(len(obj))]
    ok, rvec, tvec = cv2.solvePnP(obj3, img, K, None, flags=cv2.SOLVEPNP_IPPE)
    if not ok:
        return None
    proy, _ = cv2.projectPoints(obj3, rvec, tvec, K, None)
    err = float(np.abs(proy.reshape(-1, 2) - img).mean())
    return K, rvec, tvec, err


def _proy(K, rvec, tvec, pts):
    p, _ = cv2.projectPoints(np.asarray(pts, float).reshape(-1, 3), rvec, tvec, K, None)
    return p.reshape(-1, 2)


def silueta_3d(h_tope: float, dy: float = 0.0, z0: float = 0.0, grosor: float = 2.33, n: int = 720):
    """Puntos 3D del contorno de la moneda de pie en la ranura (dos caras) que quedan por encima del
    plano z0, con los puntos exactos donde el canto corta el plano (sin escalones de muestreo)."""
    zc = h_tope - R_MONEDA
    th_ = np.linspace(0, 2 * np.pi, n, endpoint=False)
    yz = np.c_[dy + R_MONEDA * np.cos(th_), zc + R_MONEDA * np.sin(th_)]
    yz = yz[yz[:, 1] > z0]
    d = z0 - zc
    if abs(d) < R_MONEDA:  # cuerda en el plano de la tarjeta
        c = np.sqrt(R_MONEDA ** 2 - d ** 2)
        yz = np.vstack([yz, [[dy - c, z0], [dy + c, z0]]])
    if len(yz) == 0:
        return np.zeros((0, 3))
    return np.vstack([np.c_[np.full(len(yz), dx), yz] for dx in (-grosor / 2, grosor / 2)])


def _mascara_moneda(img):
    """Metal de la moneda: dorado (H 8-38, saturado) o plata (claro y poco saturado)."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hue, s, v = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    oro = (hue >= 8) & (hue <= 38) & (s > 60) & (v > 70)
    plata = (s < 50) & (v > 120)
    return (oro | plata).astype(np.uint8) * 255, oro


def medir_foto(entrada, grosor_mm: float | None = None) -> dict | None:
    """Geometría y mm de una foto con la plantilla, o None si no se ven los 2 ArUco."""
    img = cv2.imread(str(entrada)) if isinstance(entrada, (str, Path)) else entrada
    if img is None:
        return None
    escala = LADO_TRABAJO / max(img.shape[:2])
    if escala < 1:
        img = cv2.resize(img, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
    g = geometria()
    arucos = detectar_arucos(img, g)
    p = pose(arucos, img.shape, g)
    if p is None:
        return None
    K, rvec, tvec, err = p
    grosor = float(os.environ.get("RODI_N3_GROSOR_MM", "0")) if grosor_mm is None else grosor_mm
    base = {"img": img, "K": K, "rvec": rvec, "tvec": tvec, "error_px": err, "arucos": arucos}
    # vertical de la ranura en la imagen y escala px/mm a lo largo de ella
    zs = np.linspace(0, H_MAX, 61)
    vert = _proy(K, rvec, tvec, np.c_[np.zeros_like(zs), np.zeros_like(zs), zs])
    px_mm = np.linalg.norm(vert[-1] - vert[0]) / H_MAX
    if px_mm < 2:
        return {**base, "mm": None, "aviso": "Plantilla muy lejos: acércate a un palmo."}
    u = (vert[-1] - vert[0]) / np.linalg.norm(vert[-1] - vert[0])  # "arriba" de la moneda en la foto
    n = np.array([-u[1], u[0]])
    _, oro = _mascara_moneda(img)  # el borde de arriba de la moneda es el anillo dorado (la plata se
    ys, xs = np.nonzero(oro)       # confunde con el blanco de la tarjeta)
    if len(xs) == 0:
        return {**base, "mm": None, "aviso": "No veo la moneda en la ranura."}
    # zona donde puede estar la moneda: la caja 3D (grosor + holgura) × (diámetro + holgura) × (0..H_MAX)
    # proyectada en la foto (vale también con la cámara muy desde arriba o desde un lado)
    caja = np.array([[x, y, z] for x in (-3, 3) for y in (-R_MONEDA - 3, R_MONEDA + 3) for z in (-1, H_MAX)], float)
    zona = np.zeros(img.shape[:2], np.uint8)
    cv2.fillConvexPoly(zona, cv2.convexHull(np.round(_proy(K, rvec, tvec, caja)).astype(np.int32)), 1)
    dentro = zona[ys, xs] > 0
    if dentro.sum() < 30:
        return {**base, "mm": None, "aviso": "No veo la moneda en la ranura."}
    # Ajuste por modelo: la silueta proyectada de la moneda (disco de 23,25 mm y 2,33 mm de grosor, en
    # el plano de la ranura, solo lo que sobresale de la tarjeta) para cada altura h; gana la que más se
    # parece a la mancha dorada (rellenada: lo visible de la moneda es convexo).
    xs_d, ys_d = xs[dentro], ys[dentro]
    x0, y0 = xs_d.min() - 10, ys_d.min() - 10
    x1, y1 = xs_d.max() + 10, ys_d.max() + 10
    obs = np.zeros((y1 - y0 + 1, x1 - x0 + 1), np.uint8)
    obs[ys_d - y0, xs_d - x0] = 1
    cs, _ = cv2.findContours(obs, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if cs:
        cv2.fillConvexPoly(obs, cv2.convexHull(np.vstack(cs)), 1)
    def iou(h_tope, dy=0.0):
        pts = silueta_3d(h_tope, dy, n=360)
        if len(pts) < 3:
            return 0.0
        q2 = np.round(_proy(K, rvec, tvec, pts) - [x0, y0]).astype(np.int32)
        sil = np.zeros_like(obs)
        cv2.fillConvexPoly(sil, cv2.convexHull(q2), 1)
        inter = np.logical_and(sil, obs).sum()
        return inter / max(np.logical_or(sil, obs).sum(), 1)

    hs = np.arange(DIAMETRO - 13.0, DIAMETRO + 0.01, 0.25)  # profundidad 0-13 mm
    puntos = [(iou(h_), h_, 0.0) for h_ in hs]
    _, h, dy = max(puntos)
    for paso in (0.05, 0.01):  # afina h y el desplazamiento de la moneda en la ranura (± 1,4 mm)
        cand = [(iou(h + i * paso, dy + j * paso * 4), h + i * paso, dy + j * paso * 4)
                for i in range(-5, 6) for j in (-1, 0, 1)]
        ajuste, h, dy = max(cand)
    p_tope = _proy(K, rvec, tvec, [[0, dy, h]])[0]
    mm = DIAMETRO - h - grosor
    aviso = None
    if px_mm < PX_MM_MIN:
        aviso = "Foto muy desde arriba: baja el móvil y hazla más de lado, a un palmo."
    if ajuste < 0.5:
        aviso = "La moneda no se ve bien en la ranura: que se vea entera por encima de la tarjeta."
    if not (0.0 <= mm <= 12.0):
        aviso, mm = "La moneda no parece llegar al fondo del surco: empújala y repite.", None
    return {**base, "mm": mm, "h_mm": h, "ajuste": float(ajuste), "px_mm": float(px_mm), "tope": p_tope.tolist(),
            "base": vert[0].tolist(), "aviso": aviso}


def medir(rutas: list[str]) -> dict:
    """D-020: las 1-3 fotos son de la estría EXTERIOR → exterior = mediana; interior y centro = None.
    Si ninguna foto tiene los ArUco, todo None (api cae a la moneda sola)."""
    fotos = [medir_foto(r) for r in rutas[:3]]
    avisos = []
    for f in fotos:
        a = (f or {}).get("aviso") if f else "No veo la plantilla (los 2 cuadros ArUco): que salgan enteros."
        if a and a not in avisos:
            avisos.append(a)
    vals = [f["mm"] for f in fotos if f and f.get("mm") is not None]
    confs = [max(0.3, 0.95 - 0.1 * f["error_px"]) for f in fotos if f and f.get("mm") is not None]
    conf = float(np.median(confs)) if confs else 0.0
    if len(vals) >= 2 and max(vals) - min(vals) > 1.0:
        avisos.append("Las fotos no coinciden (más de 1 mm): repite la que se vea peor.")
        conf *= 0.7
    return {"profundidad_mm": {"interior": None, "centro": None,
                               "exterior": float(np.median(vals)) if vals else None},
            "confianza": conf, "avisos": avisos, "_fotos": fotos}


# ---------------------------------------------------------------- banco sintético
def sintetica(mm: float, semilla: int = 0, tam=(2250, 3000), elevacion=None, distancia=None,
              grosor_mm: float = 0.0, ruido: float = 4.0, devolver_camara: bool = False):
    """Foto sintética: tarjeta con los 2 ArUco sobre la banda y la moneda de pie en la ranura.
    Devuelve (img, verdad) con verdad = profundidad en mm."""
    rnd = np.random.default_rng(semilla)
    g = geometria()
    H, W = tam
    f = 1.1 * W
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]], float)
    elev = np.radians(elevacion if elevacion is not None else rnd.uniform(30, 75))
    azim = np.radians(rnd.uniform(-75, 75))  # de frente a la tarjeta o desde un lado (cara de la moneda)
    dist = distancia if distancia is not None else rnd.uniform(220, 320)
    C = dist * np.array([np.sin(azim) * np.cos(elev), -np.cos(azim) * np.cos(elev), np.sin(elev)])
    objetivo = np.array([rnd.uniform(-8, 8), rnd.uniform(-5, 5), 6.0])
    zc = objetivo - C
    zc /= np.linalg.norm(zc)
    xc = np.cross(zc, [0, 0, 1.0])
    xc /= np.linalg.norm(xc)
    yc = np.cross(zc, xc)
    roll = np.radians(rnd.uniform(-10, 10))
    xc, yc = np.cos(roll) * xc + np.sin(roll) * yc, -np.sin(roll) * xc + np.cos(roll) * yc
    R = np.vstack([xc, yc, zc])
    rvec, _ = cv2.Rodrigues(R)
    tvec = -R @ C

    img = np.full((H, W, 3), 45, np.float32)
    img += cv2.GaussianBlur(rnd.normal(0, 12, (H, W, 1)).astype(np.float32), (0, 0), 2)[..., None]
    # textura de la tarjeta (10 px/mm): blanca, ArUcos, ranura oscura
    ppm = 10
    tw, th = 150, 56
    tex = np.full((th * ppm, tw * ppm, 3), 235, np.uint8)
    dic = cv2.aruco.getPredefinedDictionary(g["dic"])
    for i, (cx, cy) in g["centros"].items():
        lado = int(g["lado"] * ppm)
        m = cv2.aruco.generateImageMarker(dic, i, lado, borderBits=1)
        x0 = int((cx + tw / 2) * ppm - lado / 2)
        y0 = int((th / 2 - cy) * ppm - lado / 2)
        tex[y0:y0 + lado, x0:x0 + lado] = m[..., None]
    rl, ra = g["ranura"]
    cv2.rectangle(tex, (int((tw / 2 - ra / 2) * ppm), int((th / 2 - rl / 2) * ppm)),
                  (int((tw / 2 + ra / 2) * ppm), int((th / 2 + rl / 2) * ppm)), (25, 25, 25), -1)
    # textura (px) → mundo (mm, z = grosor) → imagen
    z0 = grosor_mm
    esq_tex = np.float32([[0, 0], [tw * ppm, 0], [tw * ppm, th * ppm], [0, th * ppm]])
    esq_mm = np.array([[-tw / 2, th / 2, z0], [tw / 2, th / 2, z0], [tw / 2, -th / 2, z0], [-tw / 2, -th / 2, z0]])
    esq_img = _proy(K, rvec, tvec, esq_mm).astype(np.float32)
    Ht = cv2.getPerspectiveTransform(esq_tex, esq_img)
    carta = cv2.warpPerspective(tex, Ht, (W, H)).astype(np.float32)
    m_carta = cv2.warpPerspective(np.full(tex.shape[:2], 255, np.uint8), Ht, (W, H)) > 0
    img[m_carta] = carta[m_carta]
    # moneda: disco en el plano x=0, centro a (h − R) sobre la banda (z=0); h = 23,25 − mm
    h_tope = DIAMETRO - mm  # altura del borde superior sobre la banda
    zc_m = h_tope - R_MONEDA
    th_ = np.linspace(0, 2 * np.pi, 360)
    grosor_moneda = 2.33
    todos = silueta_3d(h_tope, 0.0, z0=z0, grosor=grosor_moneda, n=1440)
    if len(todos) >= 3:
        casco = cv2.convexHull(np.round(_proy(K, rvec, tvec, todos)).astype(np.int32))
        cv2.fillConvexPoly(img, casco, (55, 160, 205))  # canto y cara: latón dorado
        # centro plateado en la cara que mira a la cámara
        lado = 1 if np.dot(np.array([1.0, 0, 0]), C) > 0 else -1
        plata = np.c_[np.full_like(th_, lado * grosor_moneda / 2), R_PLATA * np.cos(th_), zc_m + R_PLATA * np.sin(th_)]
        plata = plata[plata[:, 2] > z0]
        if len(plata) >= 3:
            cv2.fillPoly(img, [np.round(_proy(K, rvec, tvec, plata)).astype(np.int32)], (190, 190, 185), cv2.LINE_AA)
    img += rnd.normal(0, ruido, img.shape)
    img = np.clip(img, 0, 255).astype(np.uint8)
    return (img, float(mm), (K, rvec, tvec)) if devolver_camara else (img, float(mm))


def _banco(n: int = 30):
    errs = []
    for i in range(n):
        mm = float(np.random.default_rng(1000 + i).uniform(1.5, 8.5))
        img, verdad = sintetica(mm, semilla=i)
        r = medir_foto(img)
        e = None if (r is None or r.get("mm") is None) else r["mm"] - verdad
        errs.append(e)
        print(f"{i:>3} real {verdad:4.1f}  medido {('—' if e is None else f'{verdad + e:4.1f}')}  "
              f"error {('—' if e is None else f'{e:+.2f}')}  {'' if r is None else (r.get('aviso') or '')}")
    ok = [abs(e) for e in errs if e is not None]
    print(f"\nMAE {np.mean(ok):.3f} mm · medidas {len(ok)}/{n}")


if __name__ == "__main__":
    _banco()
