"""Level 5 repeatability and model comparison on Rodi's 5 videos (cold cache: every run is a fresh Gemini answer).

    py -3 data/rodi/nivel5/auditoria/repetir.py flash-lite:3 gemini-3.6-flash:2

Each argument is `<model>:<runs>` ("flash-lite" = the default model). Every run calls `nivel5.api.detectar` (with
`limpiar`) on the 5 videos with RODI_LLM_CACHE=0, saves the result in data/cache/n5_runs/<model>_<k>/ (not in git)
and scores it with puntuar.score(fuzzy=True): strict / lenient recall, side, detections that match a reviewed
real/plausible extra or a sheet damage ("good"), reviewed false positives ("bad") and new ones ("unreviewed").
"""
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
os.chdir(ROOT)
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass
os.environ["RODI_LLM_CACHE"] = "0"

from nivel5 import api  # noqa: E402
import puntuar  # noqa: E402

VIDEOS = ["angel.mp4", "bea.mp4", "elisenda.mp4", "jordi.mp4", "sergi.mp4"]
OUT = ROOT / "data/cache/n5_runs"


def run(model: str, k: int) -> dict:
    label = f"{model}_{k}"
    folder = OUT / label
    folder.mkdir(parents=True, exist_ok=True)
    dets, secs = {}, {}
    for v in VIDEOS:
        t = time.perf_counter()
        r = api.detectar(str(HERE.parent / v), modelo=None if model == "flash-lite" else model)
        secs[v] = time.perf_counter() - t
        (folder / f"{Path(v).stem}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        dets[v] = r.get("danos", [])
    res = puntuar.score(dets, fuzzy=True)
    tot = res["tot"]
    bad = tot["prec"][1] - tot["prec"][0] - tot["unreviewed"]
    line = (f"| {model} | {k} | {puntuar.pct(tot['visible'])} | {puntuar.pct(tot['lenient'])} | "
            f"{puntuar.pct(tot['side'])} | {tot['prec'][1]} | {tot['prec'][0]} | {bad} | {tot['unreviewed']} | "
            f"{sum(secs.values()) / len(secs):.0f} s (max {max(secs.values()):.0f}) |")
    print(line, flush=True)
    (folder / "score.txt").write_text(line + "\nMissed: " + "; ".join(res["missed"]) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    print("| model | run | strict | lenient | side | detections | good | bad | unreviewed | s/video |")
    print("|---|---|---|---|---|---|---|---|---|---|", flush=True)
    for arg in sys.argv[1:] or ["flash-lite:1"]:
        model, _, n = arg.partition(":")
        for k in range(1, int(n or 1) + 1):
            run(model, k)
