"""Track A, attempt 2 (T-154): VGGT feed-forward multi-view reconstruction (CPU ~9 min; NVIDIA GPU: seconds).

    py -m nivel5.modelo3d.reconstruccion.vggt_cpu jordi [--n 20]

Uses the frames extracted by `python -m nivel5.modelo3d.reconstruccion <video> --solo-frames`
(data/cache/modelo3d/<video>/frames). The VGGT code is cloned in data/cache/vggt (outside git); weights:
`facebook/VGGT-1B-Commercial` (gated: licence accepted on Hugging Face + `huggingface-cli login`), override with
RODI_VGGT_CKPT. Output: data/cache/modelo3d/<video>/vggt_nube.ply + vggt_vistas.png (+ timings in vggt.json).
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
CACHE = ROOT / "data" / "cache" / "modelo3d"
VGGT_DIR = ROOT / "data" / "cache" / "vggt"
CADA_S = 0.3  # spacing of the frames written by `reconstruccion <video> --solo-frames` (its --cada default)


def E_all(extr) -> np.ndarray:
    return extr.squeeze(0).numpy().astype(np.float32)


def _ply(path: Path, xyz: np.ndarray, rgb: np.ndarray) -> None:
    with open(path, "wb") as f:
        f.write((f"ply\nformat binary_little_endian 1.0\nelement vertex {len(xyz)}\nproperty float x\n"
                 "property float y\nproperty float z\nproperty uchar red\nproperty uchar green\n"
                 "property uchar blue\nend_header\n").encode())
        rec = np.zeros(len(xyz), dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("r", "u1"), ("g", "u1"), ("b", "u1")])
        rec["x"], rec["y"], rec["z"] = xyz.T
        rec["r"], rec["g"], rec["b"] = rgb.T
        f.write(rec.tobytes())


def _vistas(xyz: np.ndarray, rgb: np.ndarray, cams: np.ndarray, out: Path) -> None:
    c = xyz.mean(axis=0)
    _, _, vt = np.linalg.svd(xyz - c, full_matrices=False)
    xyz, cams = (xyz - c) @ vt.T, (cams - c) @ vt.T
    paneles = []
    for ejes, nombre in (((0, 1), "top"), ((0, 2), "side"), ((1, 2), "front")):
        todo = np.vstack([xyz[:, ejes], cams[:, ejes]])
        lo, hi = np.percentile(todo, 1, axis=0), np.percentile(todo, 99, axis=0)
        esc = 560 / max(hi - lo)
        img = np.full((600, 600, 3), 255, np.uint8)
        uv = np.round(np.c_[20 + (xyz[:, ejes[0]] - lo[0]) * esc, 580 - (xyz[:, ejes[1]] - lo[1]) * esc]).astype(int)
        ok = (uv >= 0).all(1) & (uv < 600).all(1)
        img[uv[ok, 1], uv[ok, 0]] = rgb[ok][:, ::-1]
        for x, y in cams[:, ejes]:
            u, v = int(20 + (x - lo[0]) * esc), int(580 - (y - lo[1]) * esc)
            if 0 <= u < 600 and 0 <= v < 600:
                cv2.circle(img, (u, v), 3, (0, 0, 255), -1)
        cv2.putText(img, nombre, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        paneles.append(img)
    cv2.imwrite(str(out), np.hstack(paneles))


def _por_angulo(work: Path, todas: list[Path], n: int) -> list[Path] | None:
    """If the classic SfM pass ran (data/cache/modelo3d/<video>/sparse), pick `n` frames evenly spread by ANGLE
    around the car (the video lingers on some parts; even time spacing leaves gaps). None if not available."""
    try:
        import pycolmap
        recs = [pycolmap.Reconstruction(str(d)) for d in sorted((work / "sparse").glob("*")) if d.is_dir()]
        rec = max(recs, key=lambda r: r.num_reg_images())
        cams = {im.name: im.projection_center() for im in rec.images.values() if im.has_pose}
    except Exception:  # noqa: BLE001
        return None
    nombres = [p.name for p in todas if p.name in cams]
    if len(nombres) < n:
        return None
    C = np.array([cams[k] for k in nombres])
    c = C.mean(0)
    _, _, vt = np.linalg.svd(C - c)
    ang = np.arctan2((C - c) @ vt[1], (C - c) @ vt[0])
    orden = np.argsort(ang)
    objetivo = np.linspace(-np.pi, np.pi, n, endpoint=False) + np.pi / n
    elegidos = sorted({int(orden[np.argmin(np.abs(np.angle(np.exp(1j * (ang[orden] - a)))))]) for a in objetivo})
    por_nombre = {p.name: p for p in todas}
    return [por_nombre[nombres[i]] for i in elegidos]


def run(video: str, n: int = 20, conf_pct: float = 50.0, por_angulo: bool = False) -> dict:
    import torch
    sys.path.insert(0, str(VGGT_DIR))
    from vggt.models.vggt import VGGT
    from vggt.utils.geometry import unproject_depth_map_to_point_map
    from vggt.utils.load_fn import load_and_preprocess_images
    from vggt.utils.pose_enc import pose_encoding_to_extri_intri

    work = CACHE / video
    todas = sorted((work / "frames").glob("*.jpg"))
    if not todas:
        raise SystemExit(f"no frames in {work / 'frames'}: run `py -m nivel5.modelo3d.reconstruccion {video} --solo-frames`")
    # frames evenly spread in TIME (overlapping neighbours) — picking them by angle gave a distorted car (02:40)
    sel = (por_angulo and _por_angulo(work, todas, n)) or         [todas[int(i)] for i in np.linspace(0, len(todas) - 1, min(n, len(todas)))]
    # NVIDIA GPU if there is one (seconds instead of ~9 min on CPU), half precision there; CPU float32 otherwise.
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = (torch.bfloat16 if dev == "cuda" and torch.cuda.get_device_capability()[0] >= 8 else torch.float16)         if dev == "cuda" else torch.float32
    t0 = time.time()
    model = VGGT.from_pretrained(os.environ.get("RODI_VGGT_CKPT", "facebook/VGGT-1B-Commercial")).eval().to(dev)
    t_load = time.time() - t0
    images = load_and_preprocess_images([str(p) for p in sel])  # (S, 3, H, W), 518 px wide
    t0 = time.time()
    with torch.no_grad(), torch.autocast(device_type=dev, dtype=dtype, enabled=dev == "cuda"):
        imgs = images[None].to(dev)
        tokens, ps_idx = model.aggregator(imgs)
        pose_enc = model.camera_head(tokens)[-1]
        extr, intr = pose_encoding_to_extri_intri(pose_enc, imgs.shape[-2:])
        depth, depth_conf = model.depth_head(tokens, imgs, ps_idx)
    if dev == "cuda":
        torch.cuda.synchronize()
    extr, intr, depth, depth_conf = (x.float().cpu() for x in (extr, intr, depth, depth_conf))
    t_inf = time.time() - t0
    pts = unproject_depth_map_to_point_map(depth.squeeze(0), extr.squeeze(0), intr.squeeze(0))  # (S, H, W, 3)
    conf = depth_conf.squeeze(0).numpy()
    cols = (images.permute(0, 2, 3, 1).numpy() * 255).astype(np.uint8)
    keep = conf >= np.percentile(conf, conf_pct)
    xyz, rgb = pts[keep].astype(np.float32), cols[keep]
    E = extr.squeeze(0).numpy()  # camera-from-world 3x4
    cams = np.array([-R.T @ t for R, t in ((e[:, :3], e[:, 3]) for e in E)])
    # everything the contract converter needs (a_contrato.py): points + per-point frame + cameras + frame times
    fidx = np.broadcast_to(np.arange(len(sel))[:, None, None], keep.shape)[keep].astype(np.int16)
    t_frames = np.array([(int(p.stem) + 0.5) * CADA_S for p in sel], float)  # frames(): one per CADA_S window
    np.savez_compressed(work / "vggt.npz", xyz=xyz, rgb=rgb, conf=conf[keep].astype(np.float32), frame=fidx,
                        extr=E_all(extr), intr=intr.squeeze(0).numpy(), t=t_frames,
                        hw=np.array(images.shape[-2:]))
    _ply(work / "vggt_nube.ply", xyz, rgb)
    _vistas(xyz, rgb, cams, work / "vggt_vistas.png")
    stats = {"checkpoint": os.environ.get("RODI_VGGT_CKPT", "facebook/VGGT-1B-Commercial"), "dispositivo": dev,
             "frames": len(sel), "puntos": int(len(xyz)), "t_carga_s": round(t_load), "t_inferencia_s": round(t_inf),
             "conf_percentil": conf_pct}
    (work / "vggt.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    return stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nivel5.modelo3d.reconstruccion.vggt_cpu")
    ap.add_argument("video")
    ap.add_argument("--n", type=int, default=20, help="frames fed to VGGT (CPU time grows ~quadratically)")
    ap.add_argument("--conf", type=float, default=50.0, help="keep points above this confidence percentile")
    ap.add_argument("--por-angulo", action="store_true", help="pick frames by angle (SfM cameras); worse on jordi")
    a = ap.parse_args(argv)
    print(json.dumps(run(a.video, a.n, a.conf, a.por_angulo)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
