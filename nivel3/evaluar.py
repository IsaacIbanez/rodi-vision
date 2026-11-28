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


ZONA_ALIAS = {"i": "interior", "int": "interior", "interna": "interior", "in": "interior",
              "c": "centro", "cen": "centro", "central": "centro", "medio": "centro", "mid": "centro",
              "e": "exterior", "ext": "exterior", "externa": "exterior", "out": "exterior"}


def _zona(s) -> str:
    z = (s or "").strip().lower()
    return ZONA_ALIAS.get(z, z)


def _ruta_foto(base: Path, nid: str, foto: str) -> str:
    foto = foto.replace("\\", "/")
    for p in (Path(foto), base / foto, base / nid / foto):
        if p.is_file():
            return str(p)
    # nombres "raros": mayúsculas distintas (N01 vs n01, IMG.JPG vs img.jpg) o sin extensión
    nombre = Path(foto).name.lower()
    for d in (base / nid, base, *[c for c in base.iterdir() if c.is_dir() and c.name.lower() == nid.lower()]):
        if not d.is_dir():
            continue
        for c in d.iterdir():
            if c.is_file() and (c.name.lower() == nombre or c.stem.lower() == nombre):
                return str(c)
    return str(base / nid / foto)


def _abrir_csv(csv_path: Path) -> list[dict]:
    texto = open(csv_path, encoding="utf-8-sig", newline="").read()
    try:  # Excel en español guarda con ';'
        dialecto = csv.Sniffer().sniff(texto.splitlines()[0] if texto else ",", delimiters=",;\t")
    except csv.Error:
        dialecto = csv.excel
    filas = csv.DictReader(texto.splitlines(), dialect=dialecto)
    return [{(k or "").strip().lower(): (v or "") for k, v in f.items()} for f in filas]


def cargar(csv_path: Path):
    filas = _abrir_csv(csv_path)
    lecturas = defaultdict(list)  # (nid, zona) -> [mm]
    fotos = {}  # ruta -> (nid, variante, {zonas en las que aparece la foto})
    for f in filas:
        nid, zona = (f.get("neumatico_id") or "").strip(), _zona(f.get("zona"))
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


def ajustar(pares) -> dict:
    """pares = [(pred, real)] → {"a", "b"} con mm' = a·pred + b.

    < 6 pares: solo sesgo (a = 1). Si no, mínimos cuadrados con a acotada a [0.5, 1.5].
    """
    if not pares:
        return {"a": 1.0, "b": 0.0}
    xs, ys = [p for p, _ in pares], [r for _, r in pares]
    mx, my = mean(xs), mean(ys)
    a = 1.0
    if len(pares) >= 6:
        vx = sum((x - mx) ** 2 for x in xs)
        if vx > 1e-6:
            a = min(1.5, max(0.5, sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vx))
    return {"a": round(a, 4), "b": round(my - a * mx, 4)}


def loo_por_neumatico(trios):
    """trios = [(nid, pred, real)] → errores calibrando sin el neumático que se evalúa."""
    errs = []
    for nid in {t[0] for t in trios}:
        c = ajustar([(p, r) for n, p, r in trios if n != nid])
        errs += [c["a"] * p + c["b"] - r for n, p, r in trios if n == nid]
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--metodo", default="base", choices=sorted(METODOS))
    ap.add_argument("--csv")
    ap.add_argument("--todos", action="store_true", help="evalúa todos los métodos")
    ap.add_argument("--calibrar", action="store_true",
                    help="mide en bruto, saca el MAE calibrado (LOO por neumático) y guarda calibracion.json")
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

    nuevas = {}
    for metodo in (sorted(METODOS) if a.todos else [a.metodo]):
        glob, zona, var = [], defaultdict(list), defaultdict(list)
        trios = []
        nulos = 0
        for ruta, (nid, variante, zs) in sorted(fotos.items()):
            r = medir([ruta], metodo=metodo, calibrar=not a.calibrar)
            for z in ZONAS:
                if (nid, z) not in verdad or (zs and z not in zs):
                    continue
                p = r["profundidad_mm"][z]
                if p is None:
                    nulos += 1
                    continue
                e = p - verdad[(nid, z)]
                glob.append(e); zona[z].append(e); var[variante].append(e)
                trios.append((nid, p, verdad[(nid, z)]))
        modo = "en bruto" if a.calibrar else "con calibracion.json"
        print(f"\n=== método: {metodo} ({modo}) ===  (predicciones nulas: {nulos})")
        if not glob:
            print("  sin predicciones comparables")
            continue
        _tabla("Global", {"global": glob})
        _tabla("Por zona", zona)
        _tabla("Por variante", var)
        if a.calibrar and metodo != "base":
            if len({t[0] for t in trios}) >= 2:
                _tabla("Calibrado (LOO por neumático, error honesto)", {"global": loo_por_neumatico(trios)})
            nuevas[metodo] = ajustar([(p, r) for _, p, r in trios])
            print(f"  calibración: mm' = {nuevas[metodo]['a']}·mm {nuevas[metodo]['b']:+}")
    if a.calibrar and nuevas:
        import json
        from nivel3.api import CALIBRACION_JSON, _calibracion
        cal = _calibracion()
        cal.update(nuevas)
        with open(CALIBRACION_JSON, "w", encoding="utf-8") as f:
            json.dump(cal, f, indent=2)
        print(f"\nGuardado {CALIBRACION_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
