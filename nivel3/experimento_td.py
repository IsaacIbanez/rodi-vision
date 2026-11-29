"""Read a folder of Face ID scans as an experiment (T-182, HUMANOS T35): one line per scan with HOW it was taken
(the `config` RodiDepth 3 saves in the file: distance window, views) and what it measured, then the comparisons
that need no extra captures — the same scans with fewer views, or without the views far from frontal.

    py -3 -m nivel3.experimento_td data/propio/nivel3/tof/demo [--verdad 5.5]

Scans are grouped by the distance window of their `config` ("near" / "far" / "default") and, inside a group, by
the wheel position of the file (`etiqueta.rueda`), so three scans of R01 at the near end are one row of the
summary: mean, spread between scans (the repeatability that matters on stage) and, with --verdad, the error.
Nothing here changes the measurement: it only calls `medir_truedepth` on subsets of the frames.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from nivel3 import profundidad_xr as x


def window(config: dict) -> str:
    """Name of the distance window a scan was taken with."""
    lo, hi = config.get("min"), config.get("max")
    if lo is None or hi is None:
        return "old app"
    if hi <= 190:
        return f"near {lo:.0f}-{hi:.0f}"
    if lo >= 190:
        return f"far {lo:.0f}-{hi:.0f}"
    return f"default {lo:.0f}-{hi:.0f}"


def summary(r: dict) -> dict:
    """The few numbers of a Level 3 answer this report uses."""
    vals = [g["profundidad_mm"] for g in r.get("estrias", [])]
    cal = r.get("calibracion") or {}
    return {"mean": float(np.mean(vals)) if vals else float("nan"), "grooves": vals, "views": r.get("vistas"),
            "spread": r.get("vistas_dispersion_mm"), "dist": cal.get("distancia_mm"), "u": cal.get("incertidumbre_mm"),
            "redo": bool(r.get("repetir")), "why": r.get("repetir_motivo")}


def subset(caps: list[dict], keep) -> list[dict]:
    """The frames of the views for which keep(view index) is true, re-tagged 0..n-1."""
    views = sorted({c["vista"] for c in caps if keep(c["vista"])})
    renum = {v: k for k, v in enumerate(views)}
    return [{**c, "vista": renum[c["vista"]]} for c in caps if c["vista"] in renum]


def read_scan(path: Path) -> dict:
    """One scan: how it was taken, the full measurement, and the same scan with 5 / 3 views and frontal views only."""
    doc = x.read_doc(path)
    caps = x.load_captures(doc)
    config = doc.get("config") or {}
    views = doc.get("vistas") or []
    out = {"file": path.name, "wheel": (doc.get("etiqueta") or {}).get("rueda") or "-", "window": window(config),
           "taken": len(views), "frames": len(caps), "photos": len(doc.get("fotos") or []),
           "tilts": [(round(v.get("inclinacion_x", 0.0), 1), round(v.get("inclinacion_y", 0.0), 1)) for v in views],
           "dists": [round(v.get("distancia_mm", 0.0)) for v in views]}
    with np.errstate(all="ignore"):
        out["full"] = summary(x.medir_truedepth(caps))
        if x.truedepth_views(caps):
            n = len({c["vista"] for c in caps})
            for k in (5, 3):
                if n > k:   # the first k views, as if the scan had stopped there
                    out[f"first{k}"] = summary(x.medir_truedepth(subset(caps, lambda v, k=k: v < k)))
            # views within 10 degrees of frontal (the app allows 20): does dropping the oblique ones change it?
            frontal = {i for i, v in enumerate(views)
                       if abs(v.get("inclinacion_x", 0.0)) <= 10 and abs(v.get("inclinacion_y", 0.0)) <= 10}
            if 2 <= len(frontal) < n:
                out["frontal10"] = summary(x.medir_truedepth(subset(caps, lambda v: v in frontal)))
    return out


def report(folder: Path, truth: float | None = None) -> str:
    scans = [read_scan(p) for p in sorted(folder.glob("*.json.zz"))]
    lines = [f"{len(scans)} scans in {folder}", "",
             "| scan | wheel | window | views | distance mm | mean mm | grooves | between views | ± | scan again |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for s in scans:
        f = s["full"]
        lines.append(f"| {s['file']} | {s['wheel']} | {s['window']} | {f['views'] or '-'} of {s['taken'] or '-'} | "
                     f"{f['dist'] or '-'} | {f['mean']:.2f} | {' '.join('%.1f' % v for v in f['grooves'])} | "
                     f"{f['spread'] if f['spread'] is not None else '-'} | {f['u'] or '-'} | {'YES' if f['redo'] else ''} |")
    groups: dict = {}
    for s in scans:
        groups.setdefault((s["wheel"], s["window"]), []).append(s)
    lines += ["", "| wheel | window | scans | mean of the scans | sd between scans | "
              + ("error vs caliper | " if truth is not None else "") + "first 5 views | first 3 views | frontal only |",
              "|---|---|---|---|---|" + ("---|" if truth is not None else "") + "---|---|---|"]
    for (wheel, win), group in sorted(groups.items()):
        means = np.array([s["full"]["mean"] for s in group])

        def alt(key):
            v = [s[key]["mean"] for s in group if key in s]
            return f"{np.mean(v):.2f} (sd {np.std(v, ddof=1):.2f})" if len(v) >= 2 else (f"{v[0]:.2f}" if v else "-")
        sd = f"{np.std(means, ddof=1):.2f}" if len(means) >= 2 else "-"
        err = f"{np.nanmean(means) - truth:+.2f} | " if truth is not None else ""
        lines.append(f"| {wheel} | {win} | {len(group)} | {np.nanmean(means):.2f} | {sd} | {err}"
                     f"{alt('first5')} | {alt('first3')} | {alt('frontal10')} |")
    return "\n".join(lines)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    truth = float(sys.argv[sys.argv.index("--verdad") + 1]) if "--verdad" in sys.argv else None
    if truth is not None:
        args = [a for a in args if a != sys.argv[sys.argv.index("--verdad") + 1]]
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(Path(args[0] if args else "data/propio/nivel3/tof/demo"), truth))
