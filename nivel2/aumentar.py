"""Augmentation of the REAL sidewall photos (Isaac's idea, phase 1) — author: n3, for the local OCR.

    py -m nivel2.aumentar                       # data/propio/nivel2 → data/sintetico/nivel2_aumentado
    py -m nivel2.aumentar -n 30 --reservar 3
    py -m nivel2.aumentar --calibrar            # local OCR on the augmented set: confidence → % perfect table
    py -m nivel2.evaluar --dir data/sintetico/nivel2_aumentado --motor local   # % per condition

- Input: folder with `etiquetas.csv` (archivo,codigo,notas) and the photos (n12's format).
- **Reserve** (`--reservar`, 3 by default): photos that are NEVER augmented nor used for tuning; chosen
  stably (hash of the file name) and listed in `reservadas.txt`. Validate with them:
  `py -m nivel2.evaluar --dir data/sintetico/nivel2_aumentado/reservadas --motor local`.
- Output (outside git, D-011): `<salida>/<photo>__<n>_<conditions>.jpg` + `etiquetas.csv` with
  notas = applied conditions, so `nivel2.evaluar` gives the % per condition.
Conditions (data values, kept in Spanish): reflejo, sol, contraluz, desenfoque, movida, giro, perspectiva, ruido,
jpeg, recorte (1-3 per variant).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "data" / "propio" / "nivel2"
SALIDA = RAIZ / "data" / "sintetico" / "nivel2_aumentado"
CONDICIONES = ("reflejo", "sol", "contraluz", "desenfoque", "movida", "giro", "perspectiva", "ruido",
               "jpeg", "recorte")


# ---------------------------------------------------------------- transformations
def _reflejo(img, rnd):
    h, w = img.shape[:2]
    cx, cy = rnd.uniform(0.2, 0.8) * w, rnd.uniform(0.2, 0.8) * h
    sx, sy = rnd.uniform(0.05, 0.2) * w, rnd.uniform(0.03, 0.12) * h
    yy, xx = np.mgrid[0:h, 0:w]
    g = np.exp(-(((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2) / 2)
    return np.clip(img + rnd.uniform(90, 200) * g[..., None], 0, 255)


def _sol(img, rnd):
    return np.clip((img / 255.0) ** rnd.uniform(0.5, 0.8) * 255 * rnd.uniform(1.0, 1.2), 0, 255)


def _contraluz(img, rnd):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    vin = 1 - 0.6 * (np.hypot((xx - w / 2) / w, (yy - h / 2) / h) / 0.7)
    return np.clip(img * rnd.uniform(0.3, 0.55) * np.clip(vin, 0.3, 1)[..., None], 0, 255)


def _desenfoque(img, rnd):
    return cv2.GaussianBlur(img, (0, 0), rnd.uniform(1.0, 2.8))


def _movida(img, rnd):
    k = int(rnd.integers(7, 17))
    ker = np.zeros((k, k), np.float32)
    ker[k // 2, :] = 1.0 / k
    M = cv2.getRotationMatrix2D((k / 2, k / 2), rnd.uniform(0, 180), 1.0)
    ker = cv2.warpAffine(ker, M, (k, k))
    return cv2.filter2D(img, -1, ker / max(ker.sum(), 1e-6))


def _giro(img, rnd):
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rnd.uniform(-30, 30), 1.0)
    return cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REFLECT)


def _perspectiva(img, rnd):
    h, w = img.shape[:2]
    d = rnd.uniform(0.05, 0.18)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = src + np.float32(rnd.uniform(-d, d, (4, 2)) * [w, h])
    return cv2.warpPerspective(img, cv2.getPerspectiveTransform(src, dst), (w, h), borderMode=cv2.BORDER_REFLECT)


def _ruido(img, rnd):
    return np.clip(img + rnd.normal(0, rnd.uniform(6, 16), img.shape), 0, 255)


def _jpeg(img, rnd):
    ok, buf = cv2.imencode(".jpg", np.clip(img, 0, 255).astype(np.uint8),
                           [cv2.IMWRITE_JPEG_QUALITY, int(rnd.integers(25, 60))])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR).astype(np.float32) if ok else img


def _recorte(img, rnd):
    h, w = img.shape[:2]
    f = rnd.uniform(0.82, 0.95)
    ch, cw = int(h * f), int(w * f)
    y, x = int(rnd.integers(0, h - ch + 1)), int(rnd.integers(0, w - cw + 1))
    return cv2.resize(img[y:y + ch, x:x + cw], (w, h))


TRANSFORMAR = {"reflejo": _reflejo, "sol": _sol, "contraluz": _contraluz, "desenfoque": _desenfoque,
               "movida": _movida, "giro": _giro, "perspectiva": _perspectiva, "ruido": _ruido,
               "jpeg": _jpeg, "recorte": _recorte}
ORDEN = ("recorte", "giro", "perspectiva", "sol", "contraluz", "reflejo", "desenfoque", "movida", "ruido", "jpeg")


def variante(img, rnd, conds: list[str]):
    x = img.astype(np.float32)
    for c in ORDEN:  # physical order: geometry → light → optics → sensor → compression
        if c in conds:
            x = TRANSFORMAR[c](x, rnd)
    return np.clip(x, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- dataset
def leer_etiquetas(d: Path) -> list[dict]:
    with open(d / "etiquetas.csv", encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if (r.get("archivo") or "").strip() and (r.get("codigo") or "").strip()]


def reservadas(filas: list[dict], k: int) -> set[str]:
    """The k photos with the lowest name hash: stable even when new photos are added."""
    orden = sorted(filas, key=lambda r: hashlib.sha1(r["archivo"].encode()).hexdigest())
    return {r["archivo"] for r in orden[:k]}


def aumentar(entrada: Path, salida: Path, n: int, k: int, semilla: int = 0) -> tuple[int, set[str]]:
    filas = leer_etiquetas(entrada)
    res = reservadas(filas, k) if len(filas) > k else set()
    if salida.exists():
        shutil.rmtree(salida)
    (salida / "reservadas").mkdir(parents=True)
    out, total = [], 0
    for i, r in enumerate(filas):
        ruta = entrada / r["archivo"]
        img = cv2.imdecode(np.fromfile(str(ruta), np.uint8), cv2.IMREAD_COLOR) if ruta.is_file() else None
        if img is None:
            print(f"  ⚠️ cannot read {ruta}")
            continue
        if r["archivo"] in res:
            shutil.copy(ruta, salida / "reservadas" / r["archivo"])
            continue
        e = 1600 / max(img.shape[:2])
        if e < 1:
            img = cv2.resize(img, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
        rnd = np.random.default_rng(semilla * 100003 + i)
        base = Path(r["archivo"]).stem
        cv2.imwrite(str(salida / f"{base}__00_original.jpg"), img)
        out.append({"archivo": f"{base}__00_original.jpg", "codigo": r["codigo"], "notas": "original"})
        for j in range(1, n + 1):
            conds = sorted(rnd.choice(CONDICIONES, size=int(rnd.integers(1, 4)), replace=False).tolist())
            nombre = f"{base}__{j:02d}_{'+'.join(conds)}.jpg"
            cv2.imwrite(str(salida / nombre), variante(img, rnd, conds), [cv2.IMWRITE_JPEG_QUALITY, 92])
            out.append({"archivo": nombre, "codigo": r["codigo"], "notas": "+".join(conds)})
            total += 1
    for destino, filas_out in ((salida, out), (salida / "reservadas", [r for r in filas if r["archivo"] in res])):
        with open(destino / "etiquetas.csv", "w", encoding="utf-8", newline="") as f:
            wr = csv.DictWriter(f, ["archivo", "codigo", "notas"], extrasaction="ignore")
            wr.writeheader()
            wr.writerows(filas_out)
    (salida / "reservadas.txt").write_text("\n".join(sorted(res)) + "\n", encoding="utf-8")
    return total, res


# ---------------------------------------------------------------- confidence calibration
def calibrar(d: Path, limite: int | None = None) -> None:
    """Local OCR on `d`: per confidence bucket, % of perfect reads (size+service+DOT).
    Used to set the threshold at which `leer_flanco(motor="auto")` trusts the local engine."""
    from nivel1.api import interpretar
    from nivel2 import ocr_local, preproceso
    filas = leer_etiquetas(d)[:limite]
    datos = []
    for r in filas:
        v = interpretar(r["codigo"])
        ruta = d / r["archivo"]
        lect = ocr_local.leer(preproceso.recortar(ruta) or ruta)
        p = interpretar(lect["texto"])
        claves = ("ancho_mm", "perfil_pct", "llanta_pulgadas", "indice_carga", "codigo_velocidad")
        perfecta = all(p[c] == v[c] for c in claves) and (p["dot"] or {}).get("anyo") == (v["dot"] or {}).get("anyo") \
            and (p["dot"] or {}).get("semana") == (v["dot"] or {}).get("semana")
        datos.append((lect["confianza"], perfecta, r["notas"]))
        print(f"  {r['archivo']:<45} conf={lect['confianza']:.2f} {'OK' if perfecta else '--'}")
    print("\n| confidence ≥ | photos | % perfect | % of all that stays local |")
    print("|---|---|---|---|")
    for u in (0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95):
        sel = [ok for c, ok, _ in datos if c >= u]
        if sel:
            print(f"| {u:.2f} | {len(sel)} | {sum(sel) / len(sel):.0%} | {len(sel) / len(datos):.0%} |")
    print("Recommended threshold: the lowest with ≥ 95 % perfect (below it, auto should go to the cheap model).")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", default=str(ENTRADA))
    ap.add_argument("--salida", default=str(SALIDA))
    ap.add_argument("-n", type=int, default=30, help="variants per photo")
    ap.add_argument("--reservar", type=int, default=3, help="real photos that are never augmented")
    ap.add_argument("--calibrar", action="store_true", help="only calibrate on --salida (already augmented)")
    ap.add_argument("--limite", type=int, default=None, help="with --calibrar: max photos")
    a = ap.parse_args(argv)
    if a.calibrar:
        calibrar(Path(a.salida), a.limite)
        return 0
    entrada = Path(a.entrada)
    if not (entrada / "etiquetas.csv").is_file() or not leer_etiquetas(entrada):
        print(f"No labelled photos in {entrada} (missing etiquetas.csv with archivo,codigo,notas).")
        return 1
    total, res = aumentar(entrada, Path(a.salida), a.n, a.reservar)
    print(f"{total} variants in {a.salida} · reserved (do not touch): {', '.join(sorted(res)) or '—'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
