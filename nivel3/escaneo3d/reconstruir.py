"""T-041 (D-027) — escaneo 3D de la banda por fotogrametría, solo con OpenCV + NumPy (CPU, sin COLMAP).

    medir_video(ruta_video) -> {"profundidad_mm": {interior, centro, exterior}, "malla": "<ruta .ply>", ...}
    medir_frames(frames, K=None) -> ídem

1. Fotogramas: se toman ~8 del vídeo (5-10 s barriendo la banda de lado, con una moneda de 1 € de pie en un surco).
2. Par estéreo: SIFT + matriz esencial (RANSAC) entre el primero y el que da más paralaje → pose relativa.
3. Estéreo denso: rectificación + SGBM → nube de puntos (a escala desconocida).
4. Escala: la moneda (Ø 23,25 mm) en la nube → mm reales.
5. Superficie de la banda: plano por RANSAC; profundidad = distancia por debajo del plano.
6. Perfil transversal (a lo ancho de la banda): los surcos son los tramos hundidos; profundidad de cada surco =
   mediana del fondo. Exterior = el surco más cercano a la cámara (el vídeo se graba desde fuera).
7. Malla/nube coloreada en .ply para enseñarla.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

DIAMETRO = 23.25
ZONAS = ("interior", "centro", "exterior")
CACHE = Path(__file__).resolve().parent.parent.parent / "data" / "cache" / "nivel3"


# ---------------------------------------------------------------- vídeo → fotogramas
def fotogramas(ruta: str, n: int = 8, lado: int = 1280) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(ruta))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    idx = np.linspace(0, max(total - 1, 0), n).astype(int) if total else range(n)
    out = []
    for i in idx:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, f = cap.read()
        if not ok:
            continue
        e = lado / max(f.shape[:2])
        out.append(cv2.resize(f, None, fx=e, fy=e, interpolation=cv2.INTER_AREA) if e < 1 else f)
    cap.release()
    return out


def k_por_defecto(forma, f_rel: float = 0.78) -> np.ndarray:
    """Cámara principal de un móvil (≈ 24 mm equivalentes): f ≈ 0,78 × lado largo."""
    h, w = forma[:2]
    f = f_rel * max(w, h)
    return np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]], float)


# ---------------------------------------------------------------- pose relativa
def _sift(gris):
    return cv2.SIFT_create(nfeatures=6000).detectAndCompute(gris, None)


def pose_relativa(a, b, K):
    """(R, t, n_inliers, paralaje_px) de la cámara b respecto a la a. t unitario."""
    ga, gb = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b))
    ka, da = _sift(ga)
    kb, db = _sift(gb)
    if da is None or db is None or len(ka) < 50 or len(kb) < 50:
        return None
    m = cv2.BFMatcher(cv2.NORM_L2).knnMatch(da, db, k=2)
    buenos = [x for x, y in (p for p in m if len(p) == 2) if x.distance < 0.75 * y.distance]
    if len(buenos) < 50:
        return None
    pa = np.float32([ka[x.queryIdx].pt for x in buenos])
    pb = np.float32([kb[x.trainIdx].pt for x in buenos])
    try:
        E, inl = cv2.findEssentialMat(pa, pb, K, method=cv2.RANSAC, prob=0.999, threshold=0.8)
        if E is None:
            return None
        n, R, t, inl2 = cv2.recoverPose(E[:3], pa, pb, K, mask=inl)
    except cv2.error:  # puntos degenerados (casi sin movimiento): este par no sirve
        return None
    sel = inl2.ravel() > 0
    paralaje = float(np.median(np.linalg.norm(pa[sel] - pb[sel], axis=1))) if sel.any() else 0.0
    return R, t.ravel(), int(n), paralaje


# ---------------------------------------------------------------- estéreo denso
def nube_estereo(a, b, K, R, t):
    """Nube 3D (en el sistema de la cámara a rectificada), colores, máscara y la imagen a rectificada."""
    h, w = a.shape[:2]
    d0 = np.zeros(5)
    R1, R2, P1, P2, Q, _, _ = cv2.stereoRectify(K, d0, K, d0, (w, h), np.asarray(R, np.float64),
                                                np.asarray(t, np.float64).reshape(3, 1), alpha=0)
    m1 = cv2.initUndistortRectifyMap(K, d0, R1, P1, (w, h), cv2.CV_32FC1)
    m2 = cv2.initUndistortRectifyMap(K, d0, R2, P2, (w, h), cv2.CV_32FC1)
    ra = cv2.remap(a, *m1, cv2.INTER_LINEAR)
    rb = cv2.remap(b, *m2, cv2.INTER_LINEAR)
    # vertical o horizontal: stereoRectify deja la disparidad en x si el desplazamiento es mayor en x
    vertical = abs(P2[1, 3]) > abs(P2[0, 3])
    if vertical:
        ra, rb = cv2.rotate(ra, cv2.ROTATE_90_CLOCKWISE), cv2.rotate(rb, cv2.ROTATE_90_CLOCKWISE)
    ga, gb = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (ra, rb))
    nd = 16 * int(np.ceil(max(ga.shape) * 0.25 / 16))
    sgbm = cv2.StereoSGBM_create(minDisparity=0, numDisparities=nd, blockSize=5, P1=8 * 3 * 25, P2=32 * 3 * 25,
                                 uniquenessRatio=8, speckleWindowSize=100, speckleRange=2,
                                 mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
    signo = 1.0
    disp = sgbm.compute(ga, gb).astype(np.float32) / 16
    if (disp > 0).mean() < 0.05:  # la cámara b quedó al otro lado: se busca en espejo
        signo = -1.0
        disp = cv2.flip(sgbm.compute(cv2.flip(ga, 1), cv2.flip(gb, 1)).astype(np.float32) / 16, 1)
    if vertical:
        disp = cv2.rotate(disp, cv2.ROTATE_90_COUNTERCLOCKWISE)
        ra = cv2.rotate(ra, cv2.ROTATE_90_COUNTERCLOCKWISE)
    ok = disp > 0.5
    # Triangulación explícita (evita los líos de signo de la matriz Q con rectificación vertical o en espejo):
    # pareja del píxel izquierdo en la imagen derecha rectificada.
    ys, xs = np.nonzero(ok)
    d = disp[ys, xs]
    if vertical:  # rotada 90° horaria: x' = (h-1) - y  →  y_der = y_izq + signo·d
        xr, yr = xs.astype(np.float32), ys + signo * d
    else:
        xr, yr = xs - signo * d, ys.astype(np.float32)
    izq = np.vstack([xs, ys]).astype(np.float64)
    der = np.vstack([xr, yr]).astype(np.float64)
    X = cv2.triangulatePoints(P1, P2, izq, der)
    X = (X[:3] / X[3]).T
    xyz = np.full((h, w, 3), np.nan, np.float32)
    xyz[ys, xs] = X
    ok &= np.isfinite(xyz).all(axis=2)
    return xyz, ra, ok, P1


# ---------------------------------------------------------------- escala con la moneda
def _mascara_moneda(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hue, s, v = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    oro = (hue >= 8) & (hue <= 38) & (s > 70) & (v > 80)
    m = cv2.morphologyEx(oro.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros(m.shape, np.uint8)
    if cs:
        c = max(cs, key=cv2.contourArea)
        cv2.fillConvexPoly(out, cv2.convexHull(c), 1)  # anillo dorado + centro plateado
    return out > 0


def escala_moneda(xyz, ok, mascara, f_px: float):
    """mm por unidad de la nube. El eje mayor de la elipse de la moneda en la imagen (px) × su profundidad
    mediana / focal = su diámetro en unidades de la nube, que debe medir 23,25 mm. Más robusto que la
    extensión 3D de la moneda (vista casi de canto, el estéreo la mezcla con la goma de alrededor)."""
    if mascara.sum() < 50 or (mascara & ok).sum() < 30:
        return None
    cs, _ = cv2.findContours(mascara.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    if len(c) < 5:
        return None
    (_, _), (e1, e2), _ = cv2.fitEllipse(c)
    eje_px = max(e1, e2)
    z = float(np.median(np.abs(xyz[mascara & ok][:, 2])))
    diametro_u = eje_px * z / f_px
    return DIAMETRO / diametro_u if diametro_u > 0 else None


# ---------------------------------------------------------------- superficie y surcos
def plano_ransac(p, umbral, iteraciones=400, semilla=0):
    rnd = np.random.default_rng(semilla)
    mejor, mejor_n = None, -1
    for _ in range(iteraciones):
        a, b, c = p[rnd.choice(len(p), 3, replace=False)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-9:
            continue
        n /= np.linalg.norm(n)
        k = int((np.abs((p - a) @ n) < umbral).sum())
        if k > mejor_n:
            mejor, mejor_n = (n, a), k
    n, a = mejor
    sel = np.abs((p - a) @ n) < umbral
    c0 = p[sel].mean(axis=0)
    _, _, vt = np.linalg.svd(p[sel] - c0, full_matrices=False)
    return vt[2], c0


def surcos(p_mm, camara_mm=np.zeros(3), bin_mm=0.4, min_prof=0.8):
    """Profundidad de los (hasta) 3 surcos desde la nube en mm. Devuelve (dict, perfil)."""
    n, c0 = plano_ransac(p_mm, umbral=0.35)
    if np.dot(camara_mm - c0, n) < 0:
        n = -n  # normal hacia la cámara: fuera de la banda
    prof = -((p_mm - c0) @ n)  # > 0 por debajo de la superficie
    if (prof > min_prof).sum() < 200:
        return {z: None for z in ZONAS}, None
    # dirección "a lo ancho" de la banda: la que da el perfil con más contraste (surcos bien separados de
    # los tacos). Se prueban ángulos en el plano (el PCA falla: 3 surcos separados ocupan más a lo ancho).
    e1 = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    rel = p_mm - c0
    muestra = np.random.default_rng(0).choice(len(rel), min(len(rel), 60000), replace=False)
    mejor_var, ancho = -1.0, e1
    for ang in np.radians(np.arange(0, 180, 3)):
        d = np.cos(ang) * e1 + np.sin(ang) * e2
        uu = rel[muestra] @ d
        b = np.floor((uu - uu.min()) / 1.0).astype(int)
        cuenta = np.bincount(b)
        media = np.bincount(b, weights=prof[muestra]) / np.maximum(cuenta, 1)
        var = float(np.var(media[cuenta >= 10])) if (cuenta >= 10).sum() > 5 else 0.0
        if var > mejor_var:
            mejor_var, ancho = var, d
    u = rel @ ancho
    bins = np.arange(np.percentile(u, 1), np.percentile(u, 99) + bin_mm, bin_mm)
    idx = np.digitize(u, bins)
    perfil = np.full(len(bins), np.nan)
    for i in range(1, len(bins)):
        sel = idx == i
        if sel.sum() >= 15:
            perfil[i - 1] = np.percentile(prof[sel], 75)
    hundido = np.nan_to_num(perfil, nan=0) > min_prof
    validos = np.nonzero(~np.isnan(perfil))[0]
    ini, fin = (validos[0], validos[-1]) if len(validos) else (0, len(perfil) - 1)
    tramos, i = [], 0
    while i < len(hundido):
        if hundido[i]:
            j = i
            while j < len(hundido) and hundido[j]:
                j += 1
            ancho_mm = (j - i) * bin_mm
            toca_borde = i <= ini + 2 or j - 1 >= fin - 2  # rampa al borde de los datos: no es un surco
            fondo = float(np.nanpercentile(perfil[i:j], 85))  # el fondo, sin las paredes suavizadas
            if 2.0 <= ancho_mm <= 25.0 and not toca_borde and fondo <= 12.0:
                tramos.append(((bins[i] + bins[j - 1]) / 2, fondo, ancho_mm))
            i = j
        else:
            i += 1
    tramos = sorted(tramos, key=lambda t: -t[2])[:3]
    tramos.sort(key=lambda t: t[0])
    cam_u = float((camara_mm - c0) @ ancho)
    if tramos and abs(tramos[0][0] - cam_u) < abs(tramos[-1][0] - cam_u):
        tramos = tramos[::-1]  # el último debe ser el más cercano a la cámara (exterior)
    out = {z: None for z in ZONAS}
    geo_tramos = {}
    for z, t in zip(ZONAS[3 - len(tramos):] if len(tramos) < 3 else ZONAS, tramos):
        out[z] = t[1]
        geo_tramos[z] = (float(t[0]), float(t[1]), float(t[2]))
    return out, {"u": bins.tolist(), "prof": np.nan_to_num(perfil, nan=0).tolist(),
                 "geo": {"n": n.tolist(), "c0": c0.tolist(), "ancho": ancho.tolist(), "tramos": geo_tramos}}


# ---------------------------------------------------------------- scale from the wear indicator (D-030: no coins)
TWI_MM = 1.6          # wear-indicator height above the groove floor (legal minimum)
DIST_PROTOCOLO = 180.0  # assumed camera distance (mm) for the provisional scale; it cancels out in the ratio


def altura_testigo(p_mm, geo, bin_mm: float = 0.5):
    """Height of the wear indicator above the groove floor, in the units of `p_mm`, or None.

    Along each groove found by `surcos`, the floor profile (depth vs. position along the groove) is flat except
    where the TWI bridges it: a raised step 4-20 mm long. For every candidate step: floor = median of the profile
    OUTSIDE the step, top = median of the central 60 % of the step, noise = MAD of the floor. The step must stand
    out ≥ 3× the noise; the most prominent one wins. Returns (height, groove_zone)."""
    if not geo or not geo.get("tramos"):
        return None
    n, c0, ancho = (np.asarray(geo[k], float) for k in ("n", "c0", "ancho"))
    largo = np.cross(n, ancho)
    rel = p_mm - c0
    prof = -(rel @ n)
    u, v = rel @ ancho, rel @ largo
    mejor = None  # (prominence, height, zone)
    for zona, (uc, fondo, w) in geo["tramos"].items():
        sel = np.abs(u - uc) < 0.3 * w  # the middle of the groove: away from the walls
        if sel.sum() < 300:
            continue
        vv, pp = v[sel], prof[sel]
        bins = np.arange(vv.min(), vv.max() + bin_mm, bin_mm)
        idx = np.digitize(vv, bins)
        suelo = np.array([np.median(pp[idx == i]) if (idx == i).sum() >= 8 else np.nan
                          for i in range(1, len(bins))])
        if (~np.isnan(suelo)).sum() < 20:
            continue
        base0 = float(np.nanmedian(suelo))
        alto = np.nan_to_num(base0 - suelo, nan=0.0)
        umbral = max(0.12 * base0, 0.3)
        i = 0
        while i < len(alto):
            if alto[i] <= umbral:
                i += 1
                continue
            j = i
            while j < len(alto) and alto[j] > umbral:
                j += 1
            largo_mm = (j - i) * bin_mm
            if 4.0 <= largo_mm <= 20.0:
                # LOCAL floor on both sides of the step (±8 mm): the groove floor is not flat along its length
                # (perspective, plane tilt, ends where surface points leak in), so a global median is biased.
                k = int(round(8.0 / bin_mm))
                g = 3  # skip ~1.5 mm next to the step: the stereo smooths its edges (that biased h low)
                antes, despues = suelo[max(i - g - k, 0):max(i - g, 0)], suelo[j + g:j + g + k]
                antes, despues = antes[~np.isnan(antes)], despues[~np.isnan(despues)]
                m = max(1, int(0.2 * (j - i)))
                dentro = suelo[i + m:j - m]
                dentro = dentro[~np.isnan(dentro)]
                if len(antes) >= 4 and len(despues) >= 4 and len(dentro) >= 3:
                    base = 0.5 * (float(np.median(antes)) + float(np.median(despues)))
                    fuera = np.r_[antes - np.median(antes), despues - np.median(despues)]
                    ruido = 1.4826 * float(np.median(np.abs(fuera))) + 0.02
                    h = base - float(np.median(dentro))
                    prominencia = h / ruido
                    if prominencia >= 2.5 and 0.1 * base < h < 0.9 * base and (mejor is None or prominencia > mejor[0]):
                        mejor = (prominencia, h, zona)
            i = j
    return (mejor[1], mejor[2]) if mejor else None


def guardar_ply(ruta: Path, puntos, colores, max_puntos=300_000):
    if len(puntos) > max_puntos:
        sel = np.random.default_rng(0).choice(len(puntos), max_puntos, replace=False)
        puntos, colores = puntos[sel], colores[sel]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "wb") as f:
        f.write((f"ply\nformat binary_little_endian 1.0\nelement vertex {len(puntos)}\n"
                 "property float x\nproperty float y\nproperty float z\n"
                 "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n").encode())
        reg = np.zeros(len(puntos), dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
                                           ("r", "u1"), ("g", "u1"), ("b", "u1")])
        reg["x"], reg["y"], reg["z"] = puntos[:, 0], puntos[:, 1], puntos[:, 2]
        reg["r"], reg["g"], reg["b"] = colores[:, 2], colores[:, 1], colores[:, 0]
        f.write(reg.tobytes())


# ---------------------------------------------------------------- todo junto
def medir_frames(frames, K=None, guardar: bool = True, usar_moneda: bool = True) -> dict:
    vacio = {"profundidad_mm": {z: None for z in ZONAS}, "confianza": 0.0}
    if len(frames) < 2:
        return {**vacio, "avisos": ["Vídeo demasiado corto: barre la banda 5-10 s."]}
    K = K if K is not None else k_por_defecto(frames[0].shape)
    # par con más paralaje (sin pasarse: el estéreo denso necesita solape)
    # paralaje objetivo ≈ 6 % del ancho: suficiente para la profundidad sin perder solape ni la moneda
    objetivo = 0.06 * max(frames[0].shape[:2])
    mejor = None
    for j in range(1, len(frames)):
        r = pose_relativa(frames[0], frames[j], K)
        if r is not None and r[2] >= 30 and (mejor is None or abs(r[3] - objetivo) < abs(mejor[1][3] - objetivo)):
            mejor = (j, r)
    if mejor is None:
        return {**vacio, "avisos": ["No hay suficiente detalle o movimiento: barre la banda despacio, de lado."]}
    j, (R, t, n_inl, paralaje) = mejor
    xyz, ra, ok, P1 = nube_estereo(frames[0], frames[j], K, R, t)
    moneda = _mascara_moneda(ra)
    escala = escala_moneda(xyz, ok, moneda, float(P1[0, 0])) if usar_moneda else None
    fuente = "moneda"
    if escala is None:
        # D-030 (no coins): provisional scale from the protocol distance; the wear indicator fixes it below
        d_med = float(np.median(np.linalg.norm(xyz[ok], axis=1)))
        escala, fuente = DIST_PROTOCOLO / max(d_med, 1e-9), "testigo"
    sel = ok & ~cv2.dilate(moneda.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool) if fuente == "moneda" else ok
    p_mm = xyz[sel] * escala
    # fuera los puntos lejanos o absurdos (fondo, errores del estéreo)
    med = np.median(p_mm, axis=0)
    cerca = np.linalg.norm(p_mm - med, axis=1) < 120
    p_mm = p_mm[cerca]
    prof, perfil = surcos(p_mm)
    avisos = []
    if fuente == "testigo":
        tw = altura_testigo(p_mm, (perfil or {}).get("geo"))
        if tw is None:
            return {**vacio, "avisos": ["No encuentro el testigo de desgaste en el vídeo: es la escala (1,6 mm). "
                                        "Barre la banda pasando por encima de un testigo."], "metodo_usado": "foto3d"}
        k = TWI_MM / tw[0]
        prof = {z: (v * k if v is not None else None) for z, v in prof.items()}
        escala *= k
        perfil = {**perfil, "testigo_en": tw[1]}
    if perfil is not None:
        perfil.pop("geo", None)
    out = {"profundidad_mm": prof, "confianza": 0.5 if any(v is not None for v in prof.values()) else 0.0,
           "avisos": avisos, "perfil": perfil, "escala_mm": float(escala), "escala_fuente": fuente,
           "par": [0, j], "inliers": n_inl, "metodo_usado": "foto3d"}
    if guardar:
        CACHE.mkdir(parents=True, exist_ok=True)
        nombre = f"escaneo_{abs(hash(frames[0].tobytes()[:5000])) % 10**10}.ply"
        guardar_ply(CACHE / nombre, xyz[ok] * escala, ra[ok])
        out["malla"] = f"n3/{nombre}"
    return out


def medir_video(ruta: str, K=None) -> dict:
    fr = fotogramas(ruta)
    if not fr:
        return {"profundidad_mm": {z: None for z in ZONAS}, "confianza": 0.0, "avisos": ["No se puede leer el vídeo."]}
    return medir_frames(fr, K)
