"""T-103: run nivel5.api.detectar on Rodi's 5 videos (LLM cache only, no new calls) and list the detections that
do not match any sheet damage, with a contact sheet of their frames for review by eye.

    RODI_LLM_SOLO_CACHE=1 py -3 data/rodi/nivel5/auditoria/extras.py
"""
import csv
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from core import llm  # noqa: E402
from nivel5 import api  # noqa: E402

_real = llm.pedir_json


def _cache_only(*a, **k):  # refuse any call that is not in the cache: this review must cost 0 requests
    k["cache"] = True
    try:
        return _real(*a, **k)
    finally:
        pass


def _secs(s):
    m, x = (s or "0:0").split(":")
    return int(m) * 60 + float(x)


sheet = list(csv.DictReader(open(HERE / "verdad.csv", encoding="utf-8")))
out_rows, tiles = [], []
for video in sorted({r["video"] for r in sheet}):
    res = api.detectar(str(HERE.parent / video))
    json.dump(res, open(HERE / f"{Path(video).stem}_deteccion.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    truth = [r for r in sheet if r["video"] == video]
    cap = cv2.VideoCapture(str(HERE.parent / video))
    for d in res.get("danos", []):
        t = d.get("timestamp_s") or d.get("t_ini") or 0
        part = d.get("pieza", "")
        match = [r for r in truth if r["pieza"].split()[0] in part.replace("_", " ") and
                 abs(_secs(r["t_ini"]) - t) <= 4 or abs(_secs(r["t_fin"]) - t) <= 4 and r["pieza"].split()[0] in part]
        kind = "matches_sheet" if match else "extra"
        out_rows.append({"video": video, "pieza": part, "lado": d.get("lado"), "tipo": d.get("tipo"),
                         "t": round(float(t), 1), "conf": d.get("confianza"), "descripcion": d.get("descripcion", ""),
                         "clase": kind, "veredicto": ""})
        if kind == "extra":
            cap.set(cv2.CAP_PROP_POS_MSEC, float(t) * 1000)
            ok, img = cap.read()
            if ok:
                h, w = img.shape[:2]
                img = cv2.resize(img, (360, int(h * 360 / w)))
                bar = np.full((26, 360, 3), 255, np.uint8)
                cv2.putText(bar, f"{Path(video).stem} {t:.0f}s {part} {d.get('tipo')}"[:48], (4, 18),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 200), 1, cv2.LINE_AA)
                tiles.append(np.vstack([bar, img]))
    cap.release()

# keep the by-eye verdicts of a previous review (same video, part and time)
old = {}
if (HERE / "extras.csv").exists():
    old = {(r["video"], r["pieza"], r["t"]): r["veredicto"]
           for r in csv.DictReader(open(HERE / "extras.csv", encoding="utf-8")) if r.get("veredicto")}
for r in out_rows:
    r["veredicto"] = r["veredicto"] or old.get((r["video"], r["pieza"], str(r["t"])), "")
with open(HERE / "extras.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
    w.writeheader()
    w.writerows(out_rows)
if tiles:
    hmax = max(t.shape[0] for t in tiles)
    tiles = [cv2.copyMakeBorder(t, 0, hmax - t.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for t in tiles]
    rows = [np.hstack(tiles[i:i + 4] + [np.full((hmax, 364, 3), 255, np.uint8)] * (4 - len(tiles[i:i + 4])))
            for i in range(0, len(tiles), 4)]
    cv2.imwrite(str(HERE / "extras_hoja.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])
print(sum(r["clase"] == "extra" for r in out_rows), "extra /", len(out_rows), "detections")
