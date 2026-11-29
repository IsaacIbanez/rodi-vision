"""Track A (T-154): sharp frames from a Rodi video → incremental SfM with pycolmap (CPU) → coloured point cloud.

No LLM calls. Needs `pycolmap` (CPU wheels; COLMAP's dense stereo needs CUDA, which Nil's laptop does not have).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
VIDEOS = ROOT / "data" / "rodi" / "nivel5"
CACHE = ROOT / "data" / "cache" / "modelo3d"


def frames(video: Path, out: Path, cada_s: float = 0.3, lado: int = 1280) -> list[Path]:
    """Sharpest frame of every `cada_s` window (Laplacian variance), resized so the long side is `lado`."""
    out.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    best, best_n, win, i, paths = None, -1.0, 0, 0, []

    def flush():
        if best is not None:
            p = out / f"{len(paths):04d}.jpg"
            cv2.imwrite(str(p), best, [cv2.IMWRITE_JPEG_QUALITY, 92])
            paths.append(p)

    while True:
        ok, img = cap.read()
        if not ok:
            break
        w = int((i / fps) // cada_s)
        i += 1
        if w != win:
            flush()
            best, best_n, win = None, -1.0, w
        g = cv2.cvtColor(cv2.resize(img, (320, int(320 * img.shape[0] / img.shape[1]))), cv2.COLOR_BGR2GRAY)
        n = cv2.Laplacian(g, cv2.CV_64F).var()
        if n > best_n:
            e = lado / max(img.shape[:2])
            best, best_n = (cv2.resize(img, None, fx=e, fy=e, interpolation=cv2.INTER_AREA) if e < 1 else img), n
    flush()
    cap.release()
    return paths


def sfm(img_dir: Path, work: Path) -> dict:
    """Sequential matching (video) + incremental mapping; writes the largest model as PLY. Returns stats."""
    import pycolmap
    work.mkdir(parents=True, exist_ok=True)
    db = work / "database.db"
    if db.exists():
        db.unlink()
    t = time.time()
    ext = pycolmap.FeatureExtractionOptions()  # pycolmap 4.x API
    ext.sift.max_num_features = 8192
    ext.max_image_size = 1280
    pycolmap.extract_features(db, img_dir, camera_mode=pycolmap.CameraMode.SINGLE, extraction_options=ext,
                              device=pycolmap.Device.cpu)
    t_feat = time.time() - t
    t = time.time()
    seq = pycolmap.SequentialPairingOptions()
    seq.overlap = int(os.environ.get("RODI_SFM_SOLAPE", "12"))
    seq.quadratic_overlap = True
    seq.loop_detection = False
    pycolmap.match_sequential(db, pairing_options=seq, device=pycolmap.Device.cpu)
    t_match = time.time() - t
    t = time.time()
    modelos = pycolmap.incremental_mapping(db, img_dir, work / "sparse")
    t_map = time.time() - t
    if not modelos:
        return {"ok": False, "t_features_s": round(t_feat), "t_matching_s": round(t_match), "t_mapping_s": round(t_map)}
    rec = max(modelos.values(), key=lambda r: r.num_reg_images())
    rec.export_PLY(str(work / "nube.ply"))
    return {"ok": True, "imagenes": len(list(img_dir.glob("*.jpg"))), "registradas": rec.num_reg_images(),
            "puntos": rec.num_points3D(), "modelos": len(modelos), "t_features_s": round(t_feat),
            "t_matching_s": round(t_match), "t_mapping_s": round(t_map)}


def nube(work: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(xyz, rgb, camera centres) of the largest sparse model, PCA-aligned: X = longest axis, Z = least spread."""
    import pycolmap
    modelos = [pycolmap.Reconstruction(str(d)) for d in sorted((work / "sparse").glob("*")) if d.is_dir()]
    rec = max(modelos, key=lambda r: r.num_reg_images())
    pts = [(p.xyz, p.color, p.track.length()) for p in rec.points3D.values()]
    xyz = np.array([a for a, _, n in pts if n >= 3], float)
    rgb = np.array([c for _, c, n in pts if n >= 3], float)
    cams = np.array([im.projection_center() for im in rec.images.values() if im.has_pose], float)
    c = np.median(xyz, axis=0)
    keep = np.linalg.norm(xyz - c, axis=1) < 4 * np.median(np.linalg.norm(xyz - c, axis=1))  # drop far outliers
    xyz, rgb = xyz[keep], rgb[keep]
    c = xyz.mean(axis=0)
    _, _, vt = np.linalg.svd(xyz - c, full_matrices=False)
    return (xyz - c) @ vt.T, rgb, (cams - c) @ vt.T


def vistas(work: Path, out: Path) -> None:
    """Three orthographic views (top, side, front) of the coloured cloud + camera path, for the go/no-go."""
    xyz, rgb, cams = nube(work)
    paneles = []
    for ejes, nombre in (((0, 1), "top (X-Y)"), ((0, 2), "side (X-Z)"), ((1, 2), "front (Y-Z)")):
        a, b = ejes
        todo = np.vstack([xyz[:, ejes], cams[:, ejes]])
        lo, hi = np.percentile(todo, 1, axis=0), np.percentile(todo, 99, axis=0)
        esc = 560 / max(hi - lo)
        img = np.full((600, 600, 3), 255, np.uint8)
        for (x, y), col in zip(xyz[:, ejes], rgb):
            u, v = int(20 + (x - lo[0]) * esc), int(580 - (y - lo[1]) * esc)
            if 0 <= u < 600 and 0 <= v < 600:
                cv2.circle(img, (u, v), 1, tuple(int(k) for k in col[::-1]), -1)
        for x, y in cams[:, ejes]:
            u, v = int(20 + (x - lo[0]) * esc), int(580 - (y - lo[1]) * esc)
            if 0 <= u < 600 and 0 <= v < 600:
                cv2.circle(img, (u, v), 3, (0, 0, 255), -1)
        cv2.putText(img, nombre, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        paneles.append(img)
    cv2.imwrite(str(out), np.hstack(paneles))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nivel5.modelo3d.reconstruccion")
    ap.add_argument("video", help="sergi | elisenda | … (data/rodi/nivel5/<video>.mp4) or a path")
    ap.add_argument("--cada", type=float, default=0.3, help="seconds between sampled frames")
    ap.add_argument("--solo-frames", action="store_true")
    ap.add_argument("--vistas", action="store_true", help="only render the views of an existing model")
    a = ap.parse_args(argv)
    video = Path(a.video) if Path(a.video).is_file() else VIDEOS / f"{a.video}.mp4"
    work = CACHE / video.stem
    if a.vistas:
        vistas(work, work / "vistas.png")
        print(work / "vistas.png")
        return 0
    t = time.time()
    fs = frames(video, work / "frames", a.cada)
    print(f"{len(fs)} frames in {time.time() - t:.1f} s → {work / 'frames'}")
    if a.solo_frames:
        return 0
    stats = sfm(work / "frames", work)
    (work / "sfm.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    print(json.dumps(stats))
    if stats.get("ok"):
        vistas(work, work / "vistas.png")
    return 0 if stats.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
