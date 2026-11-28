"""Banco sintético del escaneo 3D (T-041): banda con 3 surcos de profundidad conocida + moneda de pie,
vista desde varias posiciones de cámara (como fotogramas de un vídeo barriendo la banda).

Render por "salpicado" de puntos con z-buffer (sin dependencias): la banda es un campo de alturas muestreado
fino, con textura de goma (ruido con grano, para que el estéreo tenga detalle) y la moneda es un disco dorado.
Ejes (mm): x a lo ancho de la banda (de interior a exterior), y a lo largo (sentido de rodadura), z hacia fuera.
"""
from __future__ import annotations

import cv2
import numpy as np

ANCHO = 120.0    # mm de banda visibles a lo ancho
LARGO = 90.0     # mm a lo largo
PASO = 0.12      # mm entre muestras (salpicado)


def banda(prof=(6.0, 4.5, 3.0), xs=(-35.0, 0.0, 35.0), ancho_surco=9.0, semilla=0, testigo_en=None,
          testigo_y=8.0, testigo_largo=8.0):
    """Campo de alturas z(x, y) ≤ 0 (0 = superficie) y textura en gris.
    testigo_en (T-041, D-030): index of the groove with a wear indicator (TWI): a bridge across the groove whose top
    is 1.6 mm above the groove floor, `testigo_largo` mm long along the groove, centred at y = testigo_y."""
    rnd = np.random.default_rng(semilla)
    x = np.arange(-ANCHO / 2, ANCHO / 2, PASO)
    y = np.arange(-LARGO / 2, LARGO / 2, PASO)
    X, Y = np.meshgrid(x, y)
    Z = np.zeros_like(X)
    for p, cx in zip(prof, xs):
        # surco con paredes casi verticales y fondo plano (bordes suavizados 0,3 mm)
        d = np.abs(X - cx) - ancho_surco / 2
        Z = np.minimum(Z, -p * np.clip(-d / 0.3, 0, 1))
    if testigo_en is not None:
        cx, p = xs[testigo_en], prof[testigo_en]
        en = (np.abs(X - cx) < ancho_surco / 2) & (np.abs(Y - testigo_y) < testigo_largo / 2)
        Z = np.where(en, np.maximum(Z, -(p - 1.6)), Z)
    # textura: grano fino + manchas, más oscuro en el fondo de los surcos
    tex = rnd.normal(0, 1, X.shape)
    tex = cv2.GaussianBlur(tex.astype(np.float32), (0, 0), 1.2) * 28
    tex += cv2.GaussianBlur(rnd.normal(0, 1, X.shape).astype(np.float32), (0, 0), 12) * 40
    gris = np.clip(70 + tex + 4 * Z, 15, 200)
    return X, Y, Z, gris


def moneda(cx=35.0, cy=0.0, prof=3.0, paso=PASO):
    """Disco de 23,25 mm de pie en el surco (plano x = cx), con el canto tocando el fondo (z = −prof)."""
    R = 23.25 / 2
    ys = np.arange(-R, R, paso)
    zs = np.arange(-prof, -prof + 2 * R, paso)
    Yd, Zd = np.meshgrid(ys, zs)
    zc = -prof + R
    dentro = (Yd ** 2 + (Zd - zc) ** 2) <= R ** 2
    Yd, Zd = Yd[dentro], Zd[dentro]
    Xd = np.full_like(Yd, cx)
    r = np.hypot(Yd, Zd - zc)
    color = np.where(r > 8.1, 1, 0)  # 1 = anillo dorado, 0 = centro plateado
    return np.c_[Xd, Yd + cy, Zd], color


def camara(pos, mira, f, W, H):
    z = np.asarray(mira, float) - np.asarray(pos, float)
    z /= np.linalg.norm(z)
    x = np.cross(z, [0, 1.0, 0]) if abs(z[1]) < 0.9 else np.cross(z, [1.0, 0, 0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    R = np.vstack([x, y, z])
    t = -R @ np.asarray(pos, float)
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]], float)
    return K, R, t


def render(puntos, colores, K, R, t, W, H):
    """Salpicado con z-buffer: cada punto pinta su píxel si es el más cercano. Luego se rellenan huecos."""
    pc = puntos @ R.T + t
    z = pc[:, 2]
    ok = z > 1
    pc, col, z = pc[ok], colores[ok], z[ok]
    u = np.round(K[0, 0] * pc[:, 0] / z + K[0, 2]).astype(np.int64)
    v = np.round(K[1, 1] * pc[:, 1] / z + K[1, 2]).astype(np.int64)
    dentro = (u >= 0) & (u < W) & (v >= 0) & (v < H)
    u, v, z, col = u[dentro], v[dentro], z[dentro], col[dentro]
    orden = np.argsort(-z)  # de lejos a cerca: el último que escribe (el más cercano) gana
    img = np.zeros((H, W, 3), np.uint8)
    img[v[orden], u[orden]] = col[orden]
    # huecos pequeños del salpicado: se rellenan con el máximo de los vecinos; el fondo queda oscuro
    for _ in range(2):
        vacio = img.sum(axis=2) == 0
        img[vacio] = cv2.dilate(img, np.ones((3, 3), np.uint8))[vacio]
    return img


def escena(prof=(6.0, 4.5, 3.0), moneda_en=2, semilla=0, testigo_en=None):
    X, Y, Z, gris = banda(prof, semilla=semilla, testigo_en=testigo_en)
    pts = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    col = np.repeat(gris.ravel()[:, None], 3, axis=1).astype(np.uint8)
    xs = (-35.0, 0.0, 35.0)
    if moneda_en is not None:
        mp, mc = moneda(cx=xs[moneda_en], cy=-20.0, prof=prof[moneda_en])
        mcol = np.where(mc[:, None] == 1, [[55, 160, 205]], [[190, 190, 185]]).astype(np.uint8)
        pts = np.vstack([pts, mp])
        col = np.vstack([col, mcol])
    return pts, col


def video(prof=(6.0, 4.5, 3.0), n=6, W=1280, H=960, f=1100.0, semilla=0, moneda_en=2, testigo_en=None):
    """n fotogramas de una cámara que barre la banda en paralelo a ella, a ~180 mm y algo de lado
    (desde el exterior), como el vídeo del protocolo. Devuelve (frames, Ks, poses, verdad)."""
    rnd = np.random.default_rng(semilla)
    pts, col = escena(prof, moneda_en=moneda_en, semilla=semilla, testigo_en=testigo_en)
    frames, poses = [], []
    for i in range(n):
        dy = -25 + 50 * i / max(n - 1, 1)
        pos = np.array([70.0 + rnd.normal(0, 1), dy + rnd.normal(0, 1), 160.0 + rnd.normal(0, 2)])
        K, R, t = camara(pos, [5.0, dy * 0.6, -3.0], f, W, H)
        img = render(pts, col, K, R, t, W, H)
        img = np.clip(img.astype(np.float32) + rnd.normal(0, 2.5, img.shape), 0, 255).astype(np.uint8)
        frames.append(img)
        poses.append((K, R, t))
    verdad = dict(zip(("interior", "centro", "exterior"), prof))
    return frames, poses, verdad


def banco(n: int = 8, verbose: bool = True, escala: str = "moneda"):
    """Error del escaneo 3D en sintético: n vídeos con profundidades al azar.
    escala="testigo" (D-030, no coins): no coin; a wear indicator in the centre groove gives the scale."""
    from nivel3.escaneo3d import reconstruir as r
    errs, fallos = [], 0
    for sem in range(n):
        prof = tuple(float(x) for x in np.random.default_rng(300 + sem).uniform(1.8, 8.0, 3))
        if escala == "testigo":
            prof = (prof[0], max(prof[1], 3.0), prof[2])  # a TWI needs a groove deeper than 1.6 mm
            fr, poses, verdad = video(prof=prof, n=6, semilla=sem, moneda_en=None, testigo_en=1)
        else:
            fr, poses, verdad = video(prof=prof, n=6, semilla=sem)
        out = r.medir_frames(fr, K=poses[0][0], guardar=False, usar_moneda=(escala != "testigo"))
        fila = []
        for z in ("interior", "centro", "exterior"):
            m = out["profundidad_mm"][z]
            if m is None:
                fallos += 1
                fila.append(f"{z[:3]} —/{verdad[z]:.1f}")
            else:
                errs.append(m - verdad[z])
                fila.append(f"{z[:3]} {m:.2f}/{verdad[z]:.1f}")
        if verbose:
            print(f"{sem:>2}  " + "  ".join(fila) + f"  {out.get('avisos') or ''}")
    e = np.array(errs)
    print(f"\nMAE {np.abs(e).mean():.3f} mm · sesgo {e.mean():+.3f} · estrías {len(e)}/{3 * n} · sin medida {fallos}")
    return e


if __name__ == "__main__":
    import sys
    banco(escala="testigo" if "--testigo" in sys.argv else "moneda")
