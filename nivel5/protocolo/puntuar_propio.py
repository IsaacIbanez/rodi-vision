"""Score Level 5 on OUR OWN videos (T-109): every video in data/propio/nivel5/ against danos.csv, plus the
entry/exit pair (<car>_entrada / <car>_salida: the tape on a door must come out as a NEW damage).

    py -3 nivel5/protocolo/puntuar_propio.py [folder] [--sin-limpiar]

detectar() uses the LLM cache (re-runs are free); then nivel5.postproceso.limpiar (T-108) unless --sin-limpiar.
A truth row is FOUND when a detection has the same base part (door, bumper, wheel…) and the same side; own
csv rows have no times, so time is not used. Precision = detections that match a truth row / all detections.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
VIDEO_EXT = (".mp4", ".mov", ".webm", ".m4v", ".avi")


def _base(p: str) -> str:
    for s in ("_izquierda", "_derecha", "_izquierdo", "_derecho"):
        if p.endswith(s):
            return p[: -len(s)]
    return p


def _matches(truth_row: dict, det: dict) -> bool:
    from nivel5.evaluar import pieza_real
    part, side = pieza_real(truth_row["pieza"], truth_row.get("lado") or "")
    # headlights / tail lights: the part list files them under front/rear, limpiar() under the side of their name
    # (T-197) — the full part name already says which one it is
    return _base(det.get("pieza") or "") == _base(part) and (det.get("lado") == side or side is None
                                                            or det.get("pieza") == part)


def score(folder: Path, clean: bool = True, detect=None) -> dict:
    """{'videos': {name: {...}}, 'pairs': {car: {...}}}. `detect` is injectable for tests."""
    from nivel5 import api
    from nivel5.postproceso import limpiar
    detect = detect or api.detectar
    truth: dict[str, list[dict]] = {}
    with (folder / "danos.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            truth.setdefault(r["video"].strip(), [])
            if (r.get("pieza") or "").strip():
                truth[r["video"].strip()].append(r)
    results, dets_by_video = {}, {}
    for v in sorted(p for p in folder.iterdir() if p.suffix.lower() in VIDEO_EXT):
        res = detect(str(v))
        dets = limpiar(res.get("danos", [])) if clean else res.get("danos", [])
        dets_by_video[v.name] = {**res, "danos": dets}
        rows = truth.get(v.name, [])
        found = [r for r in rows if any(_matches(r, d) for d in dets)]
        good = [d for d in dets if any(_matches(r, d) for r in rows)]
        results[v.name] = {"truth": len(rows), "found": len(found), "detections": len(dets), "correct": len(good),
                           "missed": [f"{r['pieza']} {r.get('lado', '')}".strip() for r in rows if r not in found],
                           "has_truth": v.name in truth}
    pairs = {}
    for name in results:
        if name.rsplit(".", 1)[0].endswith("_entrada"):
            car = name.rsplit(".", 1)[0][: -len("_entrada")]
            exit_name = next((n for n in results if n.rsplit(".", 1)[0] == f"{car}_salida"), None)
            if exit_name:
                cmp = api.comparar(dets_by_video[name], dets_by_video[exit_name])
                new_truth = [r for r in truth.get(exit_name, []) if "tape" in (r.get("notas") or "").lower()
                             or "cinta" in (r.get("notas") or "").lower()]
                pairs[car] = {"new_reported": len(cmp.get("nuevos", [])),
                              "tape_found": any(_matches(r, d) for r in new_truth for d in cmp.get("nuevos", [])),
                              "tape_rows": len(new_truth)}
    return {"videos": results, "pairs": pairs}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    folder = Path(args[0]) if args else ROOT / "data/propio/nivel5"
    if not (folder / "danos.csv").exists():
        print(f"No danos.csv in {folder}")
        return 1
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    out = score(folder, clean="--sin-limpiar" not in sys.argv)
    if not out["videos"]:
        print(f"No videos in {folder}")
        return 0
    print("| video | found / truth | correct / detections | missed |")
    print("|---|---|---|---|")
    for v, r in out["videos"].items():
        flag = "" if r["has_truth"] else " (no rows in danos.csv)"
        print(f"| {v}{flag} | {r['found']}/{r['truth']} | {r['correct']}/{r['detections']} | {', '.join(r['missed']) or '—'} |")
    for car, p in out["pairs"].items():
        print(f"Pair {car}: {p['new_reported']} new damages reported at exit; tape found: "
              f"{'YES' if p['tape_found'] else 'NO'} ({p['tape_rows']} tape row(s) in danos.csv)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
