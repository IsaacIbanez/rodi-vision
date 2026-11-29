"""py -3 -m nivel5.modelo3d <video|all> [--deteccion out5.json] [--video ruta.mp4]   (T-154)"""
import argparse
import sys

from nivel5.modelo3d import build

RODI = ("angel", "bea", "elisenda", "jordi", "sergi")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m nivel5.modelo3d")
    ap.add_argument("video", help="video name (sergi) or 'all' for Rodi's 5 videos")
    ap.add_argument("--deteccion", help="detectar() JSON (default: the cached audit detection)")
    ap.add_argument("--video", dest="video_path", help="video file, for thumbnails when no frame is cached")
    a = ap.parse_args(argv)
    for v in (RODI if a.video == "all" else (a.video,)):
        doc = build(v, a.deteccion, a.video_path)
        sin = sum(1 for p in doc["pines"] if not p["frame"])
        print(f"{v}: modelo.glb {doc['modelo_bytes'] // 1024} KB, {len(doc['pines'])} pins"
              f"{f', {sin} without thumbnail' if sin else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
