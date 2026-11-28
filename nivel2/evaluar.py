"""Mide cuánto acierta leer_flanco con nuestras fotos.

    python -m nivel2.evaluar                      # Gemini por defecto
    python -m nivel2.evaluar --proveedor claude

Lee `data/propio/nivel2/etiquetas.csv` con columnas:
    archivo,codigo,notas
    flanco1.jpg,205/55 R16 91V DOT 3423,sol directo
`codigo` es lo que pone de verdad en el flanco (lo pasa nivel1 para sacar los campos).
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from nivel1.api import interpretar
from nivel2.api import leer_flanco

DIR = Path("data/propio/nivel2")
CAMPOS = ("ancho_mm", "perfil_pct", "llanta_pulgadas", "indice_carga", "codigo_velocidad", "dot")


def _campo(d: dict, c: str):
    if c == "dot":
        return (d["dot"]["semana"], d["dot"]["anyo"]) if d.get("dot") else None
    return d.get(c)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--proveedor", default="gemini")
    ap.add_argument("--modelo", default=None)
    a = ap.parse_args()

    filas = list(csv.DictReader(open(DIR / "etiquetas.csv", encoding="utf-8")))
    aciertos = {c: 0 for c in CAMPOS}
    total = {c: 0 for c in CAMPOS}
    for f in filas:
        real = interpretar(f["codigo"])
        leido = leer_flanco(str(DIR / f["archivo"]), proveedor=a.proveedor, modelo=a.modelo)
        fallos = []
        for c in CAMPOS:
            esperado = _campo(real, c)
            if esperado is None:
                continue
            total[c] += 1
            if _campo(leido, c) == esperado:
                aciertos[c] += 1
            else:
                fallos.append(f"{c}: {_campo(leido, c)} != {esperado}")
        print(f"{f['archivo']:<22} conf={leido['confianza']:.2f}  "
              f"{'OK' if not fallos else '; '.join(fallos)}  [{f.get('notas', '')}]")

    print(f"\n| Campo | {a.proveedor} |\n|---|---|")
    for c in CAMPOS:
        if total[c]:
            print(f"| {c} | {aciertos[c]}/{total[c]} ({100 * aciertos[c] / total[c]:.0f} %) |")
    n, t = sum(aciertos.values()), sum(total.values())
    print(f"| **Total** | **{n}/{t} ({100 * n / max(t, 1):.0f} %)** |  ({len(filas)} fotos)")


if __name__ == "__main__":
    main()
