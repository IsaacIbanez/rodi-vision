"""Measures how well leer_flanco reads sidewalls.

    python -m nivel2.evaluar                               # real photos (data/propio/nivel2)
    python -m nivel2.evaluar --dir data/sintetico/nivel2   # synthetic bench
    python -m nivel2.evaluar --motor local|barato|auto|completo   (D-014; "todos" or "local,auto")
    python -m nivel2.evaluar --validar                     # check etiquetas.csv before measuring
    python -m nivel2.evaluar --motor todos --grupo validacion   # only the reserved photos

Reads `<dir>/etiquetas.csv` with columns:
    archivo,codigo,notas
    flanco1.jpg,205/55 R16 91V DOT 3423,sol directo
`codigo` is what is really written on the sidewall (nivel1 turns it into fields).
CLI flags and CSV columns are kept as they are (D-028 phase 1: no interface changes).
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
FIELDS = ("ancho_mm", "perfil_pct", "llanta_pulgadas", "indice_carga", "codigo_velocidad", "dot")


def _field(d: dict, c: str):
    if c == "dot":
        return (d["dot"]["semana"], d["dot"]["anyo"]) if d.get("dot") else None
    return d.get(c)


IMAGES = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp")
N_VALIDATION = 3


def leer_filas(directorio: Path) -> list[dict]:
    """Rows of etiquetas.csv (blank rows skipped)."""
    with open(directorio / "etiquetas.csv", encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items() if k}
                for r in csv.DictReader(f) if (r.get("archivo") or "").strip()]


def reservadas(directorio: Path, filas: list[dict]) -> set[str]:
    """VALIDATION photos: never used to tune anything. Same rule as nivel2/aumentar.py (stable hash of the
    file name); listed in <dir>/reservadas.txt."""
    listing = directorio / "reservadas.txt"
    if listing.is_file():
        return {x.strip() for x in listing.read_text(encoding="utf-8").splitlines() if x.strip()}
    if len(filas) <= N_VALIDATION + 2:
        return set()
    from nivel2.aumentar import reservadas as _reserved
    res = _reserved([r for r in filas if r.get("codigo")], N_VALIDATION)
    listing.write_text("\n".join(sorted(res)) + "\n", encoding="utf-8")
    return res


def validar(directorio: Path) -> int:
    """Checks etiquetas.csv with nivel1 BEFORE evaluating. Returns the number of problems."""
    rows = leer_filas(directorio)
    problems = []
    seen = set()
    for i, f in enumerate(rows, 2):
        a, c = f["archivo"], f.get("codigo", "")
        if a in seen:
            problems.append(f"line {i}: {a} repeated")
        seen.add(a)
        if not (directorio / a).is_file():
            problems.append(f"line {i}: photo {a} does not exist")
        if not c:
            problems.append(f"line {i}: {a} has no code")
            continue
        r = interpretar(c)
        missing = [n for n, ok in (("size", r["ancho_mm"]), ("load/speed", r["indice_carga"]),
                                   ("DOT", r["dot"])) if ok is None]
        if len(missing) == 3:
            problems.append(f"line {i}: {a}: '{c}' not understood ({'; '.join(r['avisos'])})")
            continue
        bad = [x for x in r["avisos"] if "revisar" in x or "futuro" in x or "semana" in x]
        if bad:
            problems.append(f"line {i}: {a}: '{c}' → {'; '.join(bad)}")
        if "DOT" in c.upper() and r["dot"] is None:
            problems.append(f"line {i}: {a}: has 'DOT' but no valid 4-digit date in '{c}'")
        print(f"  ok  {a:<22} {c:<40} missing: {', '.join(missing) or '—'}")
    in_csv = {f["archivo"] for f in rows}
    loose = sorted(p.name for p in directorio.iterdir() if p.suffix.lower() in IMAGES and p.name not in in_csv)
    for x in loose:
        problems.append(f"photo without label: {x}")
    print(f"\n{len(rows)} rows · {len(loose)} photos without label · {len(problems)} problems")
    for x in problems:
        print("  ⚠", x)
    res = reservadas(directorio, rows)
    print(f"Validation (do not tune with them): {', '.join(sorted(res)) or '— (too few photos)'}")
    return len(problems)


def evaluar(directorio: Path, motor: str = "auto", modelo: str | None = None,
            proveedor: str = "gemini", grupo: str = "todas") -> dict:
    """Per-field accuracy, per-condition accuracy (`notas`), time, cost and confidence calibration."""
    rows = [f for f in leer_filas(directorio) if f.get("codigo")]
    res = reservadas(directorio, rows)
    if grupo == "validacion":
        rows = [f for f in rows if f["archivo"] in res]
    elif grupo == "ajuste":
        rows = [f for f in rows if f["archivo"] not in res]
    print(f"### engine={motor} · group={grupo} · {len(rows)} photos", flush=True)
    hits, total = defaultdict(int), defaultdict(int)
    by_note: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    calibration = []  # (confidence, all fields right)
    seconds, cost, engines = [], 0.0, defaultdict(int)
    for f in rows:
        truth = interpretar(f["codigo"])
        got = leer_flanco(str(directorio / f["archivo"]), motor=motor, modelo=modelo, proveedor=proveedor)
        seconds.append(got.get("tiempo_s", 0))
        cost += got.get("coste_estimado_eur", 0)
        engines[got.get("motor_usado", "?")] += 1
        errors = []
        for c in FIELDS:
            expected = _field(truth, c)
            if expected is None:
                continue
            total[c] += 1
            note = by_note[f.get("notas", "")]
            note[1] += 1
            if _field(got, c) == expected:
                hits[c] += 1
                note[0] += 1
            else:
                errors.append(f"{c}: {_field(got, c)} != {expected}")
        calibration.append((got["confianza"], not errors))
        print(f"{f['archivo']:<28} conf={got['confianza']:.2f} reads={got.get('lecturas', '-')} "
              f"engine={got.get('motor_usado')} {got.get('tiempo_s')} s "
              f"agreement={got.get('acuerdo', {})}\n    {'OK' if not errors else '; '.join(errors)}"
              f"  [{f.get('notas', '')}]  read: {got.get('texto_leido')}", flush=True)

    print(f"\n| Field | {motor} |\n|---|---|")
    for c in FIELDS:
        if total[c]:
            print(f"| {c} | {hits[c]}/{total[c]} ({100 * hits[c] / total[c]:.0f} %) |")
    n, t = sum(hits.values()), sum(total.values())
    print(f"| **Total** | **{n}/{t} ({100 * n / max(t, 1):.0f} %)** |  ({len(rows)} photos)")
    print("\n| Condition | % fields OK |\n|---|---|")
    for note, (ok, tt) in sorted(by_note.items()):
        print(f"| {note or '-'} | {ok}/{tt} ({100 * ok / max(tt, 1):.0f} %) |")
    print(f"\nMean time {sum(seconds) / max(len(seconds), 1):.1f} s/photo · estimated cost "
          f"{cost:.4f} € ({cost / max(len(rows), 1):.5f} €/photo) · engines {dict(engines)}")
    high = [ok for c, ok in calibration if c >= 0.85]
    low = [ok for c, ok in calibration if c < 0.85]
    print(f"\nCalibration: conf ≥ 0.85 → {sum(high)}/{len(high)} perfect photos; "
          f"conf < 0.85 → {sum(low)}/{len(low)} perfect")
    return {"aciertos": dict(hits), "total": dict(total), "fotos": len(rows),
            "tiempo": sum(seconds) / max(len(seconds), 1), "coste": cost / max(len(rows), 1),
            "perfectas": sum(ok for _, ok in calibration), "motores": dict(engines)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DIR))
    ap.add_argument("--motor", default="auto",
                    help="local|barato|auto|completo, or several comma-separated (todos = all 4)")
    ap.add_argument("--grupo", default="todas", choices=("todas", "ajuste", "validacion"),
                    help="validacion = reserved photos (reservadas.txt), ajuste = the rest")
    ap.add_argument("--validar", action="store_true", help="only check etiquetas.csv with nivel1")
    ap.add_argument("--proveedor", default="gemini")
    ap.add_argument("--modelo", default=None)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    d = Path(a.dir)
    if a.validar:
        sys.exit(1 if validar(d) else 0)
    engines = ["local", "barato", "auto", "completo"] if a.motor == "todos" else a.motor.split(",")
    summary = {m: evaluar(d, m.strip(), a.modelo, a.proveedor, a.grupo) for m in engines}
    if len(summary) > 1:
        print(f"\n## Summary ({a.grupo})\n| Engine | % fields OK | Perfect photos | Time | Cost/photo |\n"
              "|---|---|---|---|---|")
        for m, r in summary.items():
            n, t = sum(r["aciertos"].values()), sum(r["total"].values())
            print(f"| {m} | {n}/{t} ({100 * n / max(t, 1):.0f} %) | {r['perfectas']}/{r['fotos']} | "
                  f"{r['tiempo']:.1f} s | {r['coste']:.5f} € |")


if __name__ == "__main__":
    main()
