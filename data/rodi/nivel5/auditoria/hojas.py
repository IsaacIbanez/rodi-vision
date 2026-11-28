"""T-103: contact sheets of Rodi's damages — for each damage in danos_rodi.csv, 3 frames inside its time range
(start, middle, end), labelled with the damage. One JPEG per video in this folder.

    py -3 data/rodi/nivel5/auditoria/hojas.py
"""
import csv
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
VIDEOS = HERE.parent
W = 300  # thumbnail width


def _secs(mmss: str) -> float:
    m, s = (mmss or "0:0").split(":")
    return int(m) * 60 + float(s)


def _frame(cap, t: float):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, img = cap.read()
    if not ok:
        return None
    h, w = img.shape[:2]
    return cv2.resize(img, (W, int(h * W / w)))


def main() -> None:
    rows = list(csv.DictReader(open(VIDEOS / "danos_rodi.csv", encoding="utf-8")))
    for video in sorted({r["video"] for r in rows}):
        cap = cv2.VideoCapture(str(VIDEOS / video))
        tiles = []
        for r in [x for x in rows if x["video"] == video]:
            t0, t1 = _secs(r["t_ini"]), _secs(r["t_fin"])
            t1 = min(t1, t0 + 6) if t1 > t0 + 6 else t1  # whole-video damages: first seconds only
            thumbs = [f for f in (_frame(cap, t) for t in (t0, (t0 + t1) / 2, t1)) if f is not None]
            if not thumbs:
                continue
            hmax = max(f.shape[0] for f in thumbs)
            row = np.hstack([cv2.copyMakeBorder(f, 0, hmax - f.shape[0], 0, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
                             for f in thumbs])
            label = f"#{r['n']} {r['pieza']} {r['lado']} {r['tipo']} ({r['seguridad']}) {r['t_ini']}-{r['t_fin']}"
            bar = np.full((28, row.shape[1], 3), 255, np.uint8)
            cv2.putText(bar, label[:70], (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 200), 1, cv2.LINE_AA)
            tiles.append(np.vstack([bar, row]))
        cap.release()
        if tiles:
            wmax = max(t.shape[1] for t in tiles)
            sheet = np.vstack([cv2.copyMakeBorder(t, 0, 6, 0, wmax - t.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255))
                               for t in tiles])
            out = HERE / f"{Path(video).stem}_hoja.jpg"
            cv2.imwrite(str(out), sheet, [cv2.IMWRITE_JPEG_QUALITY, 80])
            print(out.name, sheet.shape)


if __name__ == "__main__":
    main()
