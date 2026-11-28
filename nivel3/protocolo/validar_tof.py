"""Pre-check of the ToF dataset (T-089): did the humans record it the way data/propio/nivel3/tof/README.md says?
Run it right after copying the files, BEFORE the evaluation commands of `tof`:

    py -3 nivel3/protocolo/validar_tof.py [folder]        # default: data/propio/nivel3/tof

Checks per JSON file: it parses, number of captures (web ≥ 10), centre distance (190-210 mm), phone still
(centre distance spread across captures), depth type (raw/smooth, if recorded), name `<id>_<wheel>[_rN]` or
`CAL_*`, and that `medidas.csv` has its truth rows. Prints one line per file and a summary; exit code 1 if any
file has a blocking problem (unreadable JSON or no captures).
"""
from __future__ import annotations

import csv
import json
import re
import statistics
import sys
from pathlib import Path

NAME = re.compile(r"^(CAL_[A-Za-z0-9]+|[A-Z]\d{2}_(DI|DD|TI|TD|-)(_r\d)?)$")
DIST_MM = (190, 210)
STILL_MM = 5.0      # centre distance spread above this = the phone moved
MIN_CAPTURES = 10


def _truth_rows(folder: Path) -> dict[str, list[dict]]:
    rows: dict[str, list[dict]] = {}
    path = folder / "medidas.csv"
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                rows.setdefault((r.get("archivo") or "").strip(), []).append(r)
    return rows


def check_file(path: Path, truth: dict[str, list[dict]]) -> tuple[list[str], list[str], dict]:
    """(blocking problems, warnings, info) for one capture file."""
    errors, warnings, info = [], [], {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001 — report, never crash
        return [f"unreadable JSON ({type(e).__name__})"], [], info
    caps = data.get("capturas") if isinstance(data, dict) else None
    if not caps:
        return ["no captures"], [], info
    info["captures"] = len(caps)
    if len(caps) < MIN_CAPTURES:
        warnings.append(f"only {len(caps)} captures (protocol: {MIN_CAPTURES})")
    centres = [c.get("resumen", {}).get("centro_m") for c in caps if isinstance(c, dict)]
    centres = [1000 * float(x) for x in centres if isinstance(x, (int, float))]
    if centres:
        med = statistics.median(centres)
        info["distance_mm"] = round(med)
        if not DIST_MM[0] <= med <= DIST_MM[1]:
            warnings.append(f"distance {med:.0f} mm (protocol: {DIST_MM[0]}-{DIST_MM[1]})")
        spread = max(centres) - min(centres)
        info["spread_mm"] = round(spread, 1)
        if spread > STILL_MM:
            warnings.append(f"phone moved: centre distance varies {spread:.0f} mm between captures")
    types = {(c.get("mapa") or {}).get("tipo_profundidad") for c in caps if isinstance(c, dict)}
    types.discard(None)
    info["depth_type"] = ",".join(sorted(types)) or "?"
    stem = path.stem
    if not NAME.match(stem):
        warnings.append("name is not <ID>_<wheel>[_rN] or CAL_*")
    if path.name not in truth:
        warnings.append("no row in medidas.csv (no truth → cannot measure the error)")
    else:
        usable = [r for r in truth[path.name] if (r.get("metodo") or "").strip() not in ("estimate", "")]
        if not usable:
            warnings.append("truth only by eye (metodo=estimate): sanity check only")
    return errors, warnings, info


def main(folder: Path) -> int:
    files = sorted(p for p in folder.glob("*.json"))
    if not files:
        print(f"No .json files in {folder}")
        return 0
    truth = _truth_rows(folder)
    blocking = 0
    for p in files:
        errors, warnings, info = check_file(p, truth)
        blocking += bool(errors)
        mark = "ERROR" if errors else ("WARN " if warnings else "OK   ")
        facts = " ".join(f"{k}={v}" for k, v in info.items())
        print(f"{mark} {p.name}: {facts}" + ("" if not (errors or warnings) else " | " + "; ".join(errors + warnings)))
    orphans = sorted(set(truth) - {p.name for p in files} - {""})
    for o in orphans:
        print(f"WARN  medidas.csv row for a missing file: {o}")
    print(f"{len(files)} files · {blocking} with blocking problems · {len(orphans)} orphan truth rows")
    return 1 if blocking else 0


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data/propio/nivel3/tof"))
