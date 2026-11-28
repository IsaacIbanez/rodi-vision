"""Arnés de error del nivel 3.

    python -m nivel3.evaluar [--metodo base] [--csv RUTA] [--todos]

CSV (n3data): neumatico_id,foto,variante,zona,mm_real,punto_medida,notas
- Verdad por (neumatico_id, zona) = media de todas sus mm_real (2 lecturas por zona).
- Cada foto distinta se pasa a medir([foto]) y se compara en las zonas que tienen verdad.
- `foto` puede ser relativa a la carpeta del CSV o a data/propio/nivel3/<neumatico_id>/.
Saca MAE global, por zona y por variante, y la repetibilidad del propio profundímetro.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from nivel3.api import METODOS, ZONAS, medir

RAIZ = Path(__file__).resolve().parent.parent
CANDIDATOS_CSV = [
    os.environ.get("RODI_N3_CSV", ""),
    RAIZ / "data/propio/nivel3/medidas.csv",
    RAIZ.parent / "rodi-n3data/data/propio/nivel3/medidas.csv",  # clon de n3data, mismo portátil
]


def _num(s):
    try:
        return float(str(s).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _ruta_foto(base: Path, nid: str, foto: str) -> str:
    for p in (Path(foto), base / foto, base / nid / foto):
        if p.is_file():
            return str(p)
    return str(base / nid / foto)


def cargar(csv_path: Path):
    filas = list(csv.DictReader(open(csv_path, encoding="utf-8-sig", newline="")))
    lecturas = defaultdict(list)  # (nid, zona) -> [mm]
    fotos = {}  # ruta -> (nid, variante, {zonas en las que aparece la foto})
    for f in filas:
        nid, zona = (f.get("neumatico_id") or "").strip(), (f.get("zona") or "").strip().lower()
        mm = _num(f.get("mm_real"))
        if nid and zona in ZONAS and mm is not None:
            lecturas[(nid, zona)].append(mm)
        foto = (f.get("foto") or "").strip()
        if nid and foto:
            ruta = _ruta_foto(csv_path.parent, nid, foto)
            _, _, zs = fotos.setdefault(ruta, (nid, (f.get("variante") or "libre").strip(), set()))
            if zona in ZONAS:
                zs.add(zona)
    return lecturas, fotos


def _tabla(titulo, grupos):
    print(f"\n{titulo}")
    print(f"  {'grupo':<14}{'n':>4}{'MAE mm':>9}{'sesgo':>8}{'≤0.5':>7}{'≤1.0':>7}")
    for g, errs in sorted(grupos.items()):
        if not errs:
            continue
        ab = [abs(e) for e in errs]
        print(f"  {g:<14}{len(errs):>4}{mean(ab):>9.2f}{mean(errs):>+8.2f}"
              f"{sum(a <= 0.5 for a in ab) / len(ab):>7.0%}{sum(a <= 1.0 for a in ab) / len(ab):>7.0%}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--metodo", default="base", choices=sorted(METODOS))
    ap.add_argument("--csv")
    ap.add_argument("--todos", action="store_true", help="evalúa todos los métodos")
    a = ap.parse_args(argv)

    rutas = [Path(a.csv)] if a.csv else [Path(p) for p in CANDIDATOS_CSV if p]
    csv_path = next((p for p in rutas if p.is_file()), None)
    if not csv_path:
        print("No encuentro medidas.csv. Probé:\n  " + "\n  ".join(map(str, rutas)))
        return 1
    lecturas, fotos = cargar(csv_path)
    verdad = {k: mean(v) for k, v in lecturas.items()}
    print(f"CSV: {csv_path}\nNeumáticos: {len({k[0] for k in verdad})} · zonas con verdad: "
          f"{len(verdad)} · fotos: {len(fotos)}")

    dif = [max(v) - min(v) for v in lecturas.values() if len(v) >= 2]
    if dif:
        print(f"Profundímetro: dispersión media entre lecturas {mean(dif):.2f} mm (máx {max(dif):.2f})")

    for metodo in (sorted(METODOS) if a.todos else [a.metodo]):
        glob, zona, var = [], defaultdict(list), defaultdict(list)
        nulos = 0
        for ruta, (nid, variante, zs) in sorted(fotos.items()):
            r = medir([ruta], metodo=metodo)
            for z in ZONAS:
                if (nid, z) not in verdad or (zs and z not in zs):
                    continue
                p = r["profundidad_mm"][z]
                if p is None:
                    nulos += 1
                    continue
                e = p - verdad[(nid, z)]
                glob.append(e); zona[z].append(e); var[variante].append(e)
        print(f"\n=== método: {metodo} ===  (predicciones nulas: {nulos})")
        if not glob:
            print("  sin predicciones comparables")
            continue
        _tabla("Global", {"global": glob})
        _tabla("Por zona", zona)
        _tabla("Por variante", var)
    return 0


if __name__ == "__main__":
    sys.exit(main())
