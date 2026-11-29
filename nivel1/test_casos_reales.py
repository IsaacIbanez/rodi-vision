"""T-149: Level 1 parser against 200+ real-world tyre code variants (nivel1/casos_reales.csv).

    python -m pytest nivel1/test_casos_reales.py -q
    python -m nivel1.test_casos_reales            # failure table by family (no pytest needed)

Each row gives the expected fields; an empty cell means the field must be null. Malformed codes (family K) must
give null + a warning, never a confident wrong value. `extras`: xl, runflat, ms, zr, dual=<n>, dot=<wwyy>.
"""
from __future__ import annotations

import csv
import datetime as dt
from collections import defaultdict
from pathlib import Path

import pytest

from nivel1.api import interpretar

CSV = Path(__file__).with_name("casos_reales.csv")
HOY = dt.date(2026, 11, 29)
FIELDS = {"ancho": "ancho_mm", "perfil": "perfil_pct", "construccion": "construccion", "llanta": "llanta_pulgadas",
          "carga": "indice_carga", "velocidad": "codigo_velocidad"}


def _rows() -> list[dict]:
    with CSV.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _expected(row: dict, key: str):
    v = row[key].strip()
    if v == "":
        return None
    if key == "llanta":
        x = float(v)
        return int(x) if x.is_integer() else x
    if key in ("ancho", "perfil", "carga"):
        return int(v)
    return v


def problems(row: dict) -> list[str]:
    """Differences between what the parser returns and the expected row (empty list = right)."""
    got = interpretar(row["codigo"], hoy=HOY)
    out = []
    for col, field in FIELDS.items():
        exp, val = _expected(row, col), got.get(field)
        if exp != val:
            out.append(f"{field}: {val!r} != {exp!r}")
    flags = {e.split("=")[0]: (e.split("=")[1] if "=" in e else True)
             for e in row["extras"].split(";") if e.strip()}
    for flag in ("xl", "runflat", "ms", "zr"):
        if bool(got.get(flag)) != (flag in flags):
            out.append(f"{flag}: {got.get(flag)!r} != {flag in flags!r}")
    dual = int(flags["dual"]) if "dual" in flags else None
    if got.get("indice_carga_doble") != dual:
        out.append(f"indice_carga_doble: {got.get('indice_carga_doble')!r} != {dual!r}")
    dot = got.get("dot")
    dot_code = f"{dot['semana']:02d}{dot['anyo'] % 100:02d}" if dot else None
    if dot_code != flags.get("dot"):
        out.append(f"dot: {dot_code!r} != {flags.get('dot')!r}")
    # a null field must come with an explanation, and a malformed code must not look confident
    if any(got.get(f) is None for f in ("ancho_mm", "indice_carga")) and not got["avisos"]:
        out.append("null field without a warning")
    return out


ROWS = _rows()


@pytest.mark.parametrize("row", ROWS, ids=[f"{r['familia'][:1]}-{i:03d}" for i, r in enumerate(ROWS)])
def test_real_world_code(row):
    assert not problems(row), f"{row['codigo']!r} ({row['notas']}): {problems(row)}"


def test_enough_cases_and_well_formed_rate():
    well = [r for r in ROWS if not r["familia"].startswith("K")]
    assert len(ROWS) >= 200
    ok = sum(not problems(r) for r in well)
    assert ok / len(well) >= 0.95, f"{ok}/{len(well)}"


def test_speed():
    import time
    t0 = time.perf_counter()
    for r in ROWS:
        interpretar(r["codigo"], hoy=HOY)
    assert (time.perf_counter() - t0) / len(ROWS) < 0.001  # < 1 ms per code


def report() -> None:
    by_family: dict[str, list] = defaultdict(list)
    for r in ROWS:
        by_family[r["familia"]].append((r, problems(r)))
    total = bad = 0
    print("| family | cases | right | failures (examples) |\n|---|---|---|---|")
    for fam, items in sorted(by_family.items()):
        fails = [(r, p) for r, p in items if p]
        total += len(items)
        bad += len(fails)
        ex = "; ".join(f"`{r['codigo']}` → {p[0]}" for r, p in fails[:2])
        print(f"| {fam} | {len(items)} | {len(items) - len(fails)} | {ex} |")
    print(f"| **all** | **{total}** | **{total - bad}** | |")


if __name__ == "__main__":
    import sys
    for s in (sys.stdout,):
        s.reconfigure(encoding="utf-8", errors="replace")
    report()
