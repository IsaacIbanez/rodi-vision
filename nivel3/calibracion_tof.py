"""ToF calibration against targets of KNOWN geometry (role `tof`, D-034): how many mm is the depth sensor off?

Scan each target with escaneo.html exactly like a tyre (10+ captures, phone still) and write the truth in the
**note** field of the label (or in `medidas.csv`, see `truth_from_csv`). Targets:

  flat            a flat matte surface (table / wall / floor)        → noise floor: spatial RMS to a plane and
                                                                       temporal std per pixel
  step <h>        a flat object of thickness h mm lying on a flat    → step height (two parallel planes)
                  surface, both visible (a book on a table)
  slot <w>x<d>    a straight slot w mm wide and d mm deep between    → slot depth and width: a groove of known
                  two flat objects of the same thickness               size; shows how much the sensor "fills"
                                                                       narrow grooves

    python -m nivel3.calibracion_tof data/propio/nivel3/tof        # table for every CAL* / annotated file

All measurements are made in 3D (points in mm in the camera frame), in the central part of the image (`roi`),
per capture; the result is the median over captures and the spread between captures (`sd`).
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import numpy as np

from nivel3.profundidad_xr import (CAPTURE_EXT, _stem, depth_metres, fit_plane, fuse_burst, is_burst, load_captures,
                                   points_grid, read_doc)

_NUM = r"(\d+(?:[.,]\d+)?)"
_TARGET = re.compile(
    rf"\b(flat|plano|pla|step|escalon|escalón|esglao|esglaó|slot|ranura)\b\s*[:=]?\s*(?:{_NUM}(?:\s*[x×*]\s*{_NUM})?)?",
    re.IGNORECASE)
_KIND = {"flat": "flat", "plano": "flat", "pla": "flat", "step": "step", "escalon": "step", "escalón": "step",
         "esglao": "step", "esglaó": "step", "slot": "slot", "ranura": "slot"}


def parse_target(note: str) -> dict | None:
    """'step 12.5' → {kind: step, mm: 12.5}; 'slot 8x5' → {kind: slot, width_mm: 8, mm: 5}; 'flat' → {kind: flat}."""
    m = _TARGET.search(note or "")
    if not m:
        return None
    kind = _KIND[m.group(1).lower()]
    a, b = (float(g.replace(",", ".")) if g else None for g in (m.group(2), m.group(3)))
    if kind == "flat":
        return {"kind": "flat"}
    if kind == "step":
        return {"kind": "step", "mm": a} if a is not None else None
    if a is None:
        return None
    return {"kind": "slot", "width_mm": a if b is not None else None, "mm": b if b is not None else a}


def truth_from_csv(folder: Path) -> dict:
    """medidas.csv (archivo,zona,mm_real,metodo,notas): rows with zona = flat | step | slot | slot_width."""
    out: dict[str, dict] = {}
    f = Path(folder) / "medidas.csv"
    if not f.is_file():
        return out
    with open(f, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            name, zone = _stem((row.get("archivo") or "").strip()), (row.get("zona") or "").strip().lower()
            try:
                mm = float(str(row.get("mm_real", "")).replace(",", "."))
            except ValueError:
                mm = None
            if zone == "flat":
                out[name] = {"kind": "flat"}
            elif zone == "step" and mm is not None:
                out[name] = {"kind": "step", "mm": mm}
            elif zone == "slot" and mm is not None:
                out.setdefault(name, {"kind": "slot", "width_mm": None})["mm"] = mm
            elif zone == "slot_width" and mm is not None:
                out.setdefault(name, {"kind": "slot", "mm": None})["width_mm"] = mm
    return out


# ---------------------------------------------------------------- geometry helpers
def roi_points(cap: dict, roi: float = 0.6, band_mm: float = 150.0) -> np.ndarray:
    """(N, 3) points (mm) of the central `roi` fraction of the depth image, without the far background."""
    g = points_grid(cap)
    h, w = g.shape[:2]
    mh, mw = int(round(h * (1 - roi) / 2)), int(round(w * (1 - roi) / 2))
    p = g[mh:h - mh, mw:w - mw].reshape(-1, 3)
    p = p[np.isfinite(p[:, 2])]
    if len(p) < 50:
        return p
    d = -p[:, 2]
    return p[d < np.median(d) + band_mm]


def _threshold(p: np.ndarray) -> float:
    return max(1.0, 0.006 * float(np.median(-p[:, 2])))  # ToF noise grows with range


def _mad(x) -> float:
    x = np.asarray(x, float)
    return 1.4826 * float(np.median(np.abs(x - np.median(x)))) if len(x) else float("nan")


# ---------------------------------------------------------------- measurements (one capture)
def flat_rms(p: np.ndarray) -> dict:
    n, c0 = fit_plane(p, _threshold(p))
    r = (p - c0) @ n
    return {"rms_mm": float(np.sqrt(np.mean(r ** 2))), "mad_mm": _mad(r), "p95_mm": float(np.percentile(np.abs(r), 95))}


def step_height(p: np.ndarray) -> dict | None:
    """Height between the two dominant parallel planes: RANSAC plane on the larger one, then the mode of the
    signed distances of everything else."""
    thr = _threshold(p)
    n, c0 = fit_plane(p, thr)
    s = (p - c0) @ n  # > 0 towards the camera
    off = s[np.abs(s) > 3 * thr]
    if len(off) < max(30, 0.04 * len(p)):
        return None
    edges = np.arange(off.min(), off.max() + 1.0, 0.5)
    if len(edges) < 3:
        return None
    hist, _ = np.histogram(off, edges)
    mode = edges[int(np.argmax(np.convolve(hist, np.ones(5), "same")))] + 0.25
    sel = np.abs(off - mode) < max(2 * thr, 2.0)
    second = p[np.abs(s) > 3 * thr][sel]
    tilt = float("nan")
    if len(second) >= 30:  # are the two planes really parallel? (quality check)
        c1 = second.mean(axis=0)
        n1 = np.linalg.svd(second - c1, full_matrices=False)[2][2]
        tilt = float(np.degrees(np.arccos(min(1.0, abs(float(n1 @ n))))))
    return {"mm": abs(float(np.median(off[sel]))), "share": float(sel.sum() / len(p)), "tilt_deg": tilt}


def slot_depth(p: np.ndarray, bin_mm: float = 1.0) -> dict | None:
    """Depth and width of the slot nearest to the image centre: top plane by RANSAC, profile across the slot
    (direction of maximum contrast), floor = median of the central half of the sunk run."""
    thr = _threshold(p)
    n, c0 = fit_plane(p, thr)
    rel = p - c0
    sink = -(rel @ n)  # > 0 below the top plane
    e1 = np.cross(n, [0, 1.0, 0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    best = (-1.0, e1)
    for ang in np.radians(np.arange(0, 180, 3)):
        v = np.cos(ang) * e1 + np.sin(ang) * e2
        u = rel @ v
        b = np.floor((u - u.min()) / 2.0).astype(int)
        cnt = np.bincount(b)
        mean = np.bincount(b, weights=sink) / np.maximum(cnt, 1)
        var = float(np.var(mean[cnt >= 10])) if (cnt >= 10).sum() > 5 else 0.0
        if var > best[0]:
            best = (var, v)
    u = rel @ best[1]
    edges = np.arange(np.percentile(u, 1), np.percentile(u, 99) + bin_mm, bin_mm)
    idx = np.digitize(u, edges)
    prof = np.array([np.median(sink[idx == i]) if (idx == i).sum() >= 5 else np.nan for i in range(1, len(edges))])
    if not np.isfinite(prof).any() or np.nanmax(prof) < 3 * thr:
        return None
    level = max(1.0, 0.5 * float(np.nanmax(prof)))  # half depth of the deepest feature
    sunk = np.nan_to_num(prof, nan=0.0) > level
    runs, i = [], 0
    while i < len(sunk):
        if sunk[i]:
            j = i
            while j < len(sunk) and sunk[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    centre = float(np.median(u))
    runs = [r for r in runs if r[0] > 0 and r[1] < len(sunk)]  # a run touching the border is the edge of the object
    if not runs:
        return None
    i, j = min(runs, key=lambda r: abs((edges[r[0]] + edges[r[1]]) / 2 - centre))
    q = max(0, (j - i) // 4)
    core = prof[i + q: j - q] if j - i > 2 else prof[i:j]
    inside = (u >= edges[i]) & (u <= edges[j])
    return {"mm": float(np.nanmedian(core)), "width_mm": float((j - i) * bin_mm),
            "deepest_mm": float(np.percentile(sink[inside], 95)) if inside.sum() >= 5 else float("nan")}


# ---------------------------------------------------------------- per file
def temporal_noise(caps: list[dict], roi: float = 0.6) -> float | None:
    """Median per-pixel std (mm) across captures in the central ROI. Only meaningful if the phone did not move."""
    if len(caps) < 3:
        return None
    try:
        d = np.array([depth_metres(c) * 1000.0 for c in caps])
    except ValueError:
        return None
    h, w = d.shape[1:]
    mh, mw = int(round(h * (1 - roi) / 2)), int(round(w * (1 - roi) / 2))
    d = d[:, mh:h - mh, mw:w - mw]
    ok = np.isfinite(d).all(axis=0)
    return float(np.median(np.std(d[:, ok], axis=0))) if ok.sum() >= 20 else None


def measure_file(path, target: dict | None = None, roi: float = 0.6, fuse: int = 10) -> dict:
    """Evaluate one escaneo JSON against its target (from `target`, else from the note of its label)."""
    path = Path(path)
    doc = read_doc(path)
    note = (doc.get("etiqueta") or {}).get("nota", "") if isinstance(doc, dict) else ""
    target = target or parse_target(note) or parse_target(_stem(path.name).replace("_", " "))
    caps = load_captures(doc)
    row = {"file": path.name, "target": target, "captures": len(caps), "note": note}
    raw = caps
    if is_burst(caps):
        # raw sensor burst (phone resting): measure on fused chunks of `fuse` frames → the spread between chunks is
        # the repeatability of a short scan; the per-frame noise is reported apart
        row["frame_noise_mm"] = fuse_burst(caps)["_noise_mm"]
        caps = [fuse_burst(caps[i:i + fuse]) for i in range(0, len(caps) - fuse + 1, fuse)] or [fuse_burst(caps)]
    if not target:
        row["error"] = "no target (note must say: flat | step <mm> | slot <width>x<depth>)"
        return row
    fn = {"flat": flat_rms, "step": step_height, "slot": slot_depth}[target["kind"]]
    per, dist = [], []
    for c in caps:
        try:
            p = roi_points(c, roi)
            if len(p) < 200:
                continue
            m = fn(p)
        except Exception:  # noqa: BLE001 — one bad capture must not break the file
            continue
        if m:
            per.append(m)
            dist.append(float(np.median(-p[:, 2])))
    row["valid"] = len(per)
    row["temporal_mm"] = temporal_noise(raw, roi)
    if not per:
        row["error"] = "the target is not resolved in any capture"
        return row
    row["dist_mm"] = float(np.median(dist))
    for k in per[0]:
        vals = np.array([m[k] for m in per], float)
        row[k] = float(np.nanmedian(vals))
        row[k + "_sd"] = _mad(vals[np.isfinite(vals)]) if len(vals) > 1 else None
    if target.get("mm") is not None and "mm" in row:
        row["err_mm"] = row["mm"] - target["mm"]
    if target.get("width_mm") is not None and "width_mm" in row:
        row["err_width_mm"] = row["width_mm"] - target["width_mm"]
    return row


def evaluate(folder, only_cal: bool = True) -> list[dict]:
    """Table for every calibration file of `folder` (name starting with CAL, or with a target in its note/CSV)."""
    folder = Path(folder)
    truth = truth_from_csv(folder)
    rows = []
    for f in sorted(x for x in folder.iterdir() if x.name.endswith(CAPTURE_EXT)):
        t = truth.get(_stem(f.name))
        if only_cal and not (t or f.name.upper().startswith("CAL")):
            head = read_doc(f)
            if not parse_target((head.get("etiqueta") or {}).get("nota", "") if isinstance(head, dict) else ""):
                continue
        rows.append(measure_file(f, t))
    print(table(rows))
    return rows


def table(rows: list[dict]) -> str:
    """Markdown table (goes straight into docs/IDEAS.md)."""
    f1 = lambda v, s="": "—" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f"{v:{s}.1f}"  # noqa: E731
    out = ["| file | target | truth mm | measured mm | error mm | sd between captures | dist mm | captures | notes |",
           "|---|---|---|---|---|---|---|---|---|"]
    errs = []
    for r in rows:
        t = r.get("target") or {}
        kind = t.get("kind", "?")
        if kind == "flat":
            meas, truth, err = f"plane RMS {f1(r.get('rms_mm'))} · p95 {f1(r.get('p95_mm'))}", "0", "—"
            notes = f"per-frame noise/px {f1(r.get('frame_noise_mm', r.get('temporal_mm')))}"
        else:
            truth = f1(t.get("mm")) + (f" (w {f1(t.get('width_mm'))})" if kind == "slot" else "")
            meas = f1(r.get("mm")) + (f" (w {f1(r.get('width_mm'))}, deepest {f1(r.get('deepest_mm'))})" if kind == "slot" else "")
            err = f1(r.get("err_mm"), "+")
            notes = f"tilt {f1(r.get('tilt_deg'))}°" if kind == "step" else ""
            if r.get("err_mm") is not None:
                errs.append(r["err_mm"])
        notes = r.get("error") or notes
        out.append(f"| {r['file']} | {kind} | {truth} | {meas} | {err} | {f1(r.get('mm_sd'))} | {f1(r.get('dist_mm'))} "
                   f"| {r.get('valid', 0)}/{r['captures']} | {notes} |")
    if errs:
        e = np.array(errs)
        out.append("")
        out.append(f"**Steps/slots: bias {e.mean():+.2f} mm · MAE {np.abs(e).mean():.2f} mm · max |err| "
                   f"{np.abs(e).max():.2f} mm · n={len(e)}**")
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    evaluate(sys.argv[1] if len(sys.argv) > 1 else "data/propio/nivel3/tof", only_cal="--all" not in sys.argv)
