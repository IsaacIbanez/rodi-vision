"""Pre-check of the depth-sensor dataset (T-089, T-097): did the humans record it the way
data/propio/nivel3/tof/README.md says? Run it right after copying the files, BEFORE tof's evaluation commands:

    py -3 nivel3/protocolo/validar_tof.py [folder]        # default: data/propio/nivel3/tof

Reads every capture file the same way `nivel3.profundidad_xr` does: escaneo.html `.json`, tof-android
`.json.gz`, tof-ios TrueDepth bursts `.json.zz` (`rafaga`) and point clouds `.ply/.obj/.xyz`.
Per file: it loads; amount (web ≥ 10 captures, bursts ≥ 30 frames, clouds ≥ 5 000 points); centre distance
in the window of its tool (TrueDepth 250-300 mm, web/Android 190-210 mm); phone still (web: centre spread
≤ 5 mm, bursts: `fuse_burst()["_drift_mm"]` ≤ 1.5 mm); depth type (raw/smooth, if recorded); name; and that
`medidas.csv` has its truth rows. Exit code 1 if any file cannot be used at all.
"""
from __future__ import annotations

import csv
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CAPTURE_EXT = (".json", ".json.gz", ".json.zz")
CLOUD_EXT = (".ply", ".obj", ".xyz")
NAME = re.compile(r"^(CAL_[A-Za-z0-9]+|[A-Z]\d{2}_(DI|DD|TI|TD|-))(_r\d)?(_td_[0-9T:\-]+)?$")
WINDOW_MM = {"truedepth": (250, 300), "android": (190, 210), "web": (190, 210)}
MIN_AMOUNT = {"truedepth": 30, "android": 30, "web": 10}
STILL_WEB_MM = 5.0
STILL_BURST_MM = 1.5
MIN_POINTS = 5000


def _stem(path: Path) -> str:
    name = path.name
    for ext in CAPTURE_EXT + CLOUD_EXT:
        if name.lower().endswith(ext):
            return name[: -len(ext)]
    return path.stem


def _truth_rows(folder: Path) -> dict[str, list[dict]]:
    rows: dict[str, list[dict]] = {}
    path = folder / "medidas.csv"
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                rows.setdefault((r.get("archivo") or "").strip(), []).append(r)
    return rows


def _centre_mm(cap: dict, xr) -> float | None:
    """Median depth (mm) of the central 20 % of a capture."""
    try:
        d = xr.depth_metres(cap)
        h, w = d.shape
        c = d[int(h * .4):int(h * .6), int(w * .4):int(w * .6)]
        c = c[(c > 0) & (c == c)]
        return float(1000 * statistics.median(c.ravel().tolist())) if c.size else None
    except Exception:  # noqa: BLE001 — a field we cannot read is just not checked
        r = cap.get("resumen") or {}
        return 1000 * float(r["centro_m"]) if isinstance(r.get("centro_m"), (int, float)) else None


def check_file(path: Path, truth: dict[str, list[dict]]) -> tuple[list[str], list[str], dict]:
    """(blocking problems, warnings, info) for one depth file."""
    from nivel3 import profundidad_xr as xr
    errors, warnings, info = [], [], {}
    name = path.name.lower()
    if name.endswith(CLOUD_EXT):
        info["tool"] = "cloud"
        try:
            pts = xr.load_cloud(path)
        except Exception as e:  # noqa: BLE001
            return [f"unreadable point cloud ({type(e).__name__})"], [], info
        info["points"] = len(pts)
        if len(pts) < MIN_POINTS:
            warnings.append(f"only {len(pts)} points (want ≥ {MIN_POINTS})")
    else:
        try:
            doc = xr.read_doc(path)
            caps = xr.load_captures(doc)
        except Exception as e:  # noqa: BLE001
            return [f"unreadable capture file ({type(e).__name__})"], [], info
        if not caps:
            return ["no captures"], [], info
        burst = xr.is_burst(caps)
        tool = ("truedepth" if any(c.get("rafaga") for c in caps) else "android") if burst else "web"
        info["tool"] = tool
        info["frames" if burst else "captures"] = len(caps)
        if len(caps) < MIN_AMOUNT[tool]:
            warnings.append(f"only {len(caps)} {'frames' if burst else 'captures'} (protocol: {MIN_AMOUNT[tool]})")
        centres = [x for x in (_centre_mm(c, xr) for c in (caps[::max(1, len(caps) // 10)])) if x]
        if centres:
            med = statistics.median(centres)
            info["distance_mm"] = round(med)
            lo, hi = WINDOW_MM[tool]
            if not lo <= med <= hi:
                warnings.append(f"distance {med:.0f} mm (protocol for {tool}: {lo}-{hi})")
            if not burst:
                spread = max(centres) - min(centres)
                info["spread_mm"] = round(spread, 1)
                if spread > STILL_WEB_MM:
                    warnings.append(f"phone moved: centre distance varies {spread:.0f} mm between captures")
        if burst:
            try:
                drift = float(xr.fuse_burst(caps).get("_drift_mm") or 0.0)
                info["drift_mm"] = round(drift, 2)
                if drift > STILL_BURST_MM:
                    warnings.append(f"phone moved during the burst (drift {drift:.1f} mm > {STILL_BURST_MM})")
            except Exception as e:  # noqa: BLE001
                warnings.append(f"could not fuse the burst ({type(e).__name__})")
        types = {c.get("tipo_profundidad") for c in caps}
        types.discard(None)
        if types:
            info["depth_type"] = ",".join(sorted(types))
    if not NAME.match(_stem(path)):
        warnings.append("name is not <ID>_<wheel>[_rN][_td_<time>] or CAL_*")
    if path.name not in truth:
        warnings.append("no row in medidas.csv (no truth → cannot measure the error)")
    elif not [r for r in truth[path.name] if (r.get("metodo") or "").strip() not in ("estimate", "")]:
        warnings.append("truth only by eye (metodo=estimate): sanity check only")
    return errors, warnings, info


def main(folder: Path) -> int:
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.name.lower().endswith(CAPTURE_EXT + CLOUD_EXT))
    if not files:
        print(f"No depth files in {folder}")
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
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/propio/nivel3/tof"))
