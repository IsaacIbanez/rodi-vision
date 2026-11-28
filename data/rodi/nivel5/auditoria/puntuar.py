"""T-107: fair Level 5 score on Rodi's 5 videos, using the audited truth (verdad.csv) instead of the raw sheets.

    py -3 data/rodi/nivel5/auditoria/puntuar.py            # reads <video>_deteccion.json written by extras.py

A sheet damage is FOUND if a detection of the same base part (bumper, door, wheel… via nivel5.evaluar.pieza_real)
lies within ±4 s of its time range; the side is checked separately. Reported:
- strict recall: found / damages graded `visible` (9);
- lenient recall: found / `visible` + `ambiguous` (27);
- side right: among the found ones, same left/right/front/rear as the sheet;
- precision with the by-eye review of the extras (extras.csv): detections that are real or plausible / all.
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from nivel5.evaluar import pieza_real  # noqa: E402

MARGIN = 4.0
SUFFIX = sys.argv[1] if len(sys.argv) > 1 else "deteccion"   # e.g. "limpio" for nivel5.postproceso output


def _secs(s):
    m, x = (s or "0:0").split(":")
    return int(m) * 60 + float(x)


def _base(p):
    return (p or "").split("_")[0]


def main() -> None:
    truth = list(csv.DictReader(open(HERE / "verdad.csv", encoding="utf-8")))
    extras = {(r["video"], r["pieza"], r["t"]): r["veredicto"].split(":")[0]
              for r in csv.DictReader(open(HERE / "extras.csv", encoding="utf-8")) if r["clase"] == "extra"}
    rows, tot = [], {"visible": [0, 0], "lenient": [0, 0], "side": [0, 0], "prec": [0, 0]}
    for video in sorted({r["video"] for r in truth}):
        path = HERE / f"{Path(video).stem}_{SUFFIX}.json"
        dets = json.load(open(path, encoding="utf-8")).get("danos", []) if path.exists() else []
        found_v = found_l = n_v = n_l = 0
        for r in [x for x in truth if x["video"] == video]:
            part, side = pieza_real(r["pieza"], r["lado"])
            t0, t1 = _secs(r["t_ini"]), _secs(r["t_fin"])
            hit = [d for d in dets if _base(d.get("pieza")) == _base(part) and
                   t0 - MARGIN <= float(d.get("timestamp_s") or d.get("t_ini") or -99) <= t1 + MARGIN]
            if r["veredicto"] == "visible":
                n_v += 1
                found_v += bool(hit)
            if r["veredicto"] in ("visible", "ambiguous"):
                n_l += 1
                found_l += bool(hit)
                if hit:
                    tot["side"][1] += 1
                    tot["side"][0] += any(d.get("lado") == side for d in hit)
        good = sum(1 for d in dets if extras.get((video, d.get("pieza"), str(round(float(d.get("timestamp_s") or d.get("t_ini") or 0), 1))),
                                                   "real") in ("real", "plausible", "real_wrong_side", "matches_sheet"))
        rows.append((video, found_v, n_v, found_l, n_l, good, len(dets)))
        tot["visible"][0] += found_v; tot["visible"][1] += n_v
        tot["lenient"][0] += found_l; tot["lenient"][1] += n_l
        tot["prec"][0] += good; tot["prec"][1] += len(dets)
    print("| video | strict (visible) | lenient (visible+ambiguous) | real/plausible detections |")
    print("|---|---|---|---|")
    for v, fv, nv, fl, nl, g, n in rows:
        print(f"| {v} | {fv}/{nv} | {fl}/{nl} | {g}/{n} |")
    pct = lambda a: f"{a[0]}/{a[1]} ({100 * a[0] / a[1]:.0f} %)" if a[1] else "–"
    print(f"| **total** | **{pct(tot['visible'])}** | **{pct(tot['lenient'])}** | **{pct(tot['prec'])}** |")
    print(f"Side right among the found ones: {pct(tot['side'])}")


if __name__ == "__main__":
    main()
