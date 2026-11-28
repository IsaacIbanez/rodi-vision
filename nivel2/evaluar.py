"""Mide cuánto acierta leer_flanco.

    python -m nivel2.evaluar                               # fotos reales (data/propio/nivel2)
    python -m nivel2.evaluar --dir data/sintetico/nivel2   # banco sintético
    python -m nivel2.evaluar --motor local|barato|auto|completo   (D-014)

Lee `<dir>/etiquetas.csv` con columnas:
    archivo,codigo,notas
    flanco1.jpg,205/55 R16 91V DOT 3423,sol directo
`codigo` es lo que pone de verdad en el flanco (lo pasa nivel1 para sacar los campos).
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

from nivel1.api import interpretar
from nivel2.api import leer_flanco

DIR = Path("data/propio/nivel2")
CAMPOS = ("ancho_mm", "perfil_pct", "llanta_pulgadas", "indice_carga", "codigo_velocidad", "dot")


def _campo(d: dict, c: str):
    if c == "dot":
        return (d["dot"]["semana"], d["dot"]["anyo"]) if d.get("dot") else None
    return d.get(c)


def evaluar(directorio: Path, motor: str = "auto", modelo: str | None = None,
            proveedor: str = "gemini") -> dict:
    filas = list(csv.DictReader(open(directorio / "etiquetas.csv", encoding="utf-8")))
    aciertos, total = defaultdict(int), defaultdict(int)
    por_nota: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    calibracion = []  # (confianza, todo_ok)
    segundos, coste, motores = [], 0.0, defaultdict(int)
    for f in filas:
        real = interpretar(f["codigo"])
        leido = leer_flanco(str(directorio / f["archivo"]), motor=motor, modelo=modelo,
                            proveedor=proveedor)
        segundos.append(leido.get("segundos", 0))
        coste += leido.get("coste_estimado_eur", 0)
        motores[leido.get("motor_usado", "?")] += 1
        fallos = []
        for c in CAMPOS:
            esperado = _campo(real, c)
            if esperado is None:
                continue
            total[c] += 1
            nota = por_nota[f.get("notas", "")]
            nota[1] += 1
            if _campo(leido, c) == esperado:
                aciertos[c] += 1
                nota[0] += 1
            else:
                fallos.append(f"{c}: {_campo(leido, c)} != {esperado}")
        calibracion.append((leido["confianza"], not fallos))
        print(f"{f['archivo']:<28} conf={leido['confianza']:.2f} lect={leido.get('lecturas', '-')} "
              f"motor={leido.get('motor_usado')} {leido.get('segundos')} s "
              f"acuerdo={leido.get('acuerdo', {})}\n    {'OK' if not fallos else '; '.join(fallos)}"
              f"  [{f.get('notas', '')}]  leído: {leido.get('texto_leido')}", flush=True)

    print(f"\n| Campo | {motor} |\n|---|---|")
    for c in CAMPOS:
        if total[c]:
            print(f"| {c} | {aciertos[c]}/{total[c]} ({100 * aciertos[c] / total[c]:.0f} %) |")
    n, t = sum(aciertos.values()), sum(total.values())
    print(f"| **Total** | **{n}/{t} ({100 * n / max(t, 1):.0f} %)** |  ({len(filas)} fotos)")
    print("\n| Condición | % campos OK |\n|---|---|")
    for nota, (ok, tt) in sorted(por_nota.items()):
        print(f"| {nota or '-'} | {ok}/{tt} ({100 * ok / max(tt, 1):.0f} %) |")
    print(f"\nTiempo medio {sum(segundos) / max(len(segundos), 1):.1f} s/foto · coste estimado "
          f"{coste:.4f} € ({coste / max(len(filas), 1):.5f} €/foto) · motores {dict(motores)}")
    altas = [ok for c, ok in calibracion if c >= 0.85]
    bajas = [ok for c, ok in calibracion if c < 0.85]
    print(f"\nCalibración: conf ≥ 0,85 → {sum(altas)}/{len(altas)} fotos perfectas; "
          f"conf < 0,85 → {sum(bajas)}/{len(bajas)} perfectas")
    return {"aciertos": dict(aciertos), "total": dict(total)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DIR))
    ap.add_argument("--motor", default="auto", choices=("local", "barato", "auto", "completo"))
    ap.add_argument("--proveedor", default="gemini")
    ap.add_argument("--modelo", default=None)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    evaluar(Path(a.dir), a.motor, a.modelo, a.proveedor)


if __name__ == "__main__":
    main()
