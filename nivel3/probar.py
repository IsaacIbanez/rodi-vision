"""Revisión rápida de fotos reales del N3 (T2/T4): una subcarpeta por rueda → mm, avisos y anotada.

    py -m nivel3.probar                         # data/propio/nivel3/*/
    py -m nivel3.probar data/propio/nivel3/stand

Por rueda: las fotos se ordenan interior → centro → exterior si el nombre lo dice
(int/cen/ext, i/c/e, interior/centro/exterior, 1/2/3); si no, por nombre. 1 foto = toda la banda.
Si `medidas.csv` (de n3data) tiene `mm_real` para esa rueda, saca el error por zona y el MAE.
Imprime la ruta de cada imagen anotada para mirarla (data/cache/nivel3/).
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path
from statistics import mean

from nivel3.api import ZONAS, medir
from nivel3.evaluar import RAIZ, cargar

EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}
NOMBRES = [({"int", "interior", "interna", "in"}, 0), ({"cen", "centro", "central", "mid", "medio"}, 1),
           ({"ext", "exterior", "externa", "out"}, 2)]
CORTOS = [({"i", "1"}, 0), ({"c", "2"}, 1), ({"e", "3"}, 2)]


def _zona(nombre: str) -> int | None:
    """Zona por palabras completas del nombre ("R01_int", "rueda1-centro", "i.jpg"); el "1" de
    "R01" no cuenta porque no es una palabra suelta."""
    trozos = [t for t in re.split(r"[^a-z0-9]+", Path(nombre).stem.lower()) if t]
    for grupo in (NOMBRES, CORTOS):
        for palabras, z in grupo:
            if any(t in palabras for t in trozos):
                return z
    return None


def fotos_de(carpeta: Path) -> list[Path]:
    fotos = sorted(p for p in carpeta.iterdir() if p.suffix.lower() in EXT)
    if len(fotos) == 3 and len({_zona(p.name) for p in fotos} - {None}) == 3:
        fotos.sort(key=lambda p: _zona(p.name))
    return fotos[:3]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", nargs="?", default=str(RAIZ / "data/propio/nivel3"))
    a = ap.parse_args(argv)
    base = Path(a.dir)
    ruedas = [d for d in sorted(base.iterdir()) if d.is_dir() and fotos_de(d)] if base.is_dir() else []
    if base.is_dir() and fotos_de(base):
        ruedas = [base] + ruedas
    if not ruedas:
        print(f"No hay fotos en {base} (una subcarpeta por rueda con 1-3 fotos).")
        return 1
    verdad = {}
    csv_path = base / "medidas.csv"
    if csv_path.is_file():
        lecturas, _ = cargar(csv_path)
        verdad = {k: mean(v) for k, v in lecturas.items()}
    errores = []
    print(f"{'rueda':<14}{'int':>6}{'cen':>6}{'ext':>6}{'conf':>6}{'s':>6}  avisos / anotada")
    for d in ruedas:
        fotos = fotos_de(d)
        t = time.perf_counter()
        r = medir([str(p) for p in fotos])
        s = time.perf_counter() - t
        p = r["profundidad_mm"]
        fmt = lambda v: f"{v:.1f}" if v is not None else "—"  # noqa: E731
        print(f"{d.name:<14}{fmt(p['interior']):>6}{fmt(p['centro']):>6}{fmt(p['exterior']):>6}"
              f"{r['confianza']:>6.2f}{s:>6.2f}  {'; '.join(r['avisos']) or 'ok'}")
        if r.get("anotada"):
            print(f"{'':<14}→ data/cache/nivel3/{r['anotada'].split('/', 1)[1]}")
        for z in ZONAS:
            if (d.name, z) in verdad and p[z] is not None:
                e = p[z] - verdad[(d.name, z)]
                errores.append(e)
                print(f"{'':<14}  {z}: real {verdad[(d.name, z)]:.1f} → error {e:+.1f} mm")
    if errores:
        print(f"\nMAE {mean(abs(e) for e in errores):.2f} mm · sesgo {mean(errores):+.2f} mm · n={len(errores)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
