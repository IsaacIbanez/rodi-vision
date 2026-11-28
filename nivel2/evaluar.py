"""Mide cuánto acierta leer_flanco.

    python -m nivel2.evaluar                               # fotos reales (data/propio/nivel2)
    python -m nivel2.evaluar --dir data/sintetico/nivel2   # banco sintético
    python -m nivel2.evaluar --motor local|barato|auto|completo   (D-014; "todos" o "local,auto")
    python -m nivel2.evaluar --validar                     # revisa etiquetas.csv antes de medir
    python -m nivel2.evaluar --motor todos --grupo validacion   # solo las fotos reservadas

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


IMAGENES = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp")
N_VALIDACION = 3


def leer_filas(directorio: Path) -> list[dict]:
    with open(directorio / "etiquetas.csv", encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items() if k}
                for r in csv.DictReader(f) if (r.get("archivo") or "").strip()]


def reservadas(directorio: Path, filas: list[dict]) -> set[str]:
    """Fotos de VALIDACIÓN: no se usan para ajustar nada. Mismo criterio que nivel2/aumentar.py
    (hash del nombre, estable) y se apuntan en <dir>/reservadas.txt."""
    fichero = directorio / "reservadas.txt"
    if fichero.is_file():
        return {x.strip() for x in fichero.read_text(encoding="utf-8").splitlines() if x.strip()}
    if len(filas) <= N_VALIDACION + 2:
        return set()
    from nivel2.aumentar import reservadas as _res
    res = _res([r for r in filas if r.get("codigo")], N_VALIDACION)
    fichero.write_text("\n".join(sorted(res)) + "\n", encoding="utf-8")
    return res


def validar(directorio: Path) -> int:
    """Revisa etiquetas.csv con nivel1 ANTES de evaluar. Devuelve el nº de problemas."""
    filas = leer_filas(directorio)
    problemas = []
    vistos = set()
    for i, f in enumerate(filas, 2):
        a, c = f["archivo"], f.get("codigo", "")
        if a in vistos:
            problemas.append(f"línea {i}: {a} repetido")
        vistos.add(a)
        if not (directorio / a).is_file():
            problemas.append(f"línea {i}: no existe la foto {a}")
        if not c:
            problemas.append(f"línea {i}: {a} sin código")
            continue
        r = interpretar(c)
        grupos = [n for n, ok in (("medida", r["ancho_mm"]), ("carga/velocidad", r["indice_carga"]),
                                  ("DOT", r["dot"])) if ok is None]
        if len(grupos) == 3:
            problemas.append(f"línea {i}: {a}: '{c}' no se entiende ({'; '.join(r['avisos'])})")
            continue
        malos = [x for x in r["avisos"] if "revisar" in x or "futuro" in x or "semana" in x]
        if malos:
            problemas.append(f"línea {i}: {a}: '{c}' → {'; '.join(malos)}")
        if "DOT" in c.upper() and r["dot"] is None:
            problemas.append(f"línea {i}: {a}: hay 'DOT' pero no 4 cifras de fecha válidas en '{c}'")
        print(f"  ok  {a:<22} {c:<40} falta: {', '.join(grupos) or '—'}")
    en_csv = {f["archivo"] for f in filas}
    sueltas = sorted(p.name for p in directorio.iterdir()
                     if p.suffix.lower() in IMAGENES and p.name not in en_csv)
    for x in sueltas:
        problemas.append(f"foto sin etiqueta: {x}")
    print(f"\n{len(filas)} filas · {len(sueltas)} fotos sin etiqueta · {len(problemas)} problemas")
    for x in problemas:
        print("  ⚠", x)
    res = reservadas(directorio, filas)
    print(f"Validación (no ajustar con ellas): {', '.join(sorted(res)) or '— (pocas fotos)'}")
    return len(problemas)


def evaluar(directorio: Path, motor: str = "auto", modelo: str | None = None,
            proveedor: str = "gemini", grupo: str = "todas") -> dict:
    filas = [f for f in leer_filas(directorio) if f.get("codigo")]
    res = reservadas(directorio, filas)
    if grupo == "validacion":
        filas = [f for f in filas if f["archivo"] in res]
    elif grupo == "ajuste":
        filas = [f for f in filas if f["archivo"] not in res]
    print(f"### motor={motor} · grupo={grupo} · {len(filas)} fotos", flush=True)
    aciertos, total = defaultdict(int), defaultdict(int)
    por_nota: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    calibracion = []  # (confianza, todo_ok)
    segundos, coste, motores = [], 0.0, defaultdict(int)
    for f in filas:
        real = interpretar(f["codigo"])
        leido = leer_flanco(str(directorio / f["archivo"]), motor=motor, modelo=modelo,
                            proveedor=proveedor)
        segundos.append(leido.get("tiempo_s", 0))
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
              f"motor={leido.get('motor_usado')} {leido.get('tiempo_s')} s "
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
    return {"aciertos": dict(aciertos), "total": dict(total), "fotos": len(filas),
            "tiempo": sum(segundos) / max(len(segundos), 1), "coste": coste / max(len(filas), 1),
            "perfectas": sum(ok for _, ok in calibracion), "motores": dict(motores)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DIR))
    ap.add_argument("--motor", default="auto",
                    help="local|barato|auto|completo, o varios separados por comas (todos = los 4)")
    ap.add_argument("--grupo", default="todas", choices=("todas", "ajuste", "validacion"),
                    help="validacion = fotos reservadas (reservadas.txt), ajuste = el resto")
    ap.add_argument("--validar", action="store_true", help="solo revisa etiquetas.csv con nivel1")
    ap.add_argument("--proveedor", default="gemini")
    ap.add_argument("--modelo", default=None)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    d = Path(a.dir)
    if a.validar:
        sys.exit(1 if validar(d) else 0)
    motores = ["local", "barato", "auto", "completo"] if a.motor == "todos" else a.motor.split(",")
    resumen = {m: evaluar(d, m.strip(), a.modelo, a.proveedor, a.grupo) for m in motores}
    if len(resumen) > 1:
        print(f"\n## Resumen ({a.grupo})\n| Motor | % campos OK | Fotos perfectas | Tiempo | Coste/foto |\n"
              "|---|---|---|---|---|")
        for m, r in resumen.items():
            n, t = sum(r["aciertos"].values()), sum(r["total"].values())
            print(f"| {m} | {n}/{t} ({100 * n / max(t, 1):.0f} %) | {r['perfectas']}/{r['fotos']} | "
                  f"{r['tiempo']:.1f} s | {r['coste']:.5f} € |")


if __name__ == "__main__":
    main()
