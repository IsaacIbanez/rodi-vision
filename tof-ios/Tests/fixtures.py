"""Recorded scans -> raw fixtures for the Swift gate tests and for the simulator's mock source (stdlib only).

    python3 Tests/fixtures.py <out folder> <scan.json.zz> [<scan.json.zz> ...]   one <name>.bin per scan
    python3 Tests/fixtures.py --mock <Resources/mock.bin> <scan.json.zz>         first frame only

<name>.bin : "RDF1", uint32 width, height, count, float64 focal (depth-map pixels), count frames of uint16 LE
             (0.1 mm units, 0 = no depth) — what Tests/main.swift `load` reads.
mock.bin   : uint32 width, uint32 height, one frame — what the app's mock source reads (App.swift).
"""
import base64
import json
import struct
import sys
import zlib
from pathlib import Path


def read(path):
    raw = Path(path).read_bytes()
    try:
        doc = json.loads(zlib.decompress(raw, -15))      # raw DEFLATE, as RodiDepth writes it
    except zlib.error:
        doc = json.loads(zlib.decompress(raw))
    maps = [c["mapa"] for c in doc["capturas"]]
    w, h = maps[0]["ancho"], maps[0]["alto"]
    frames = [base64.b64decode(m["datos_b64"]) for m in maps]
    assert all(len(f) == w * h * 2 for f in frames), "unexpected frame size"
    cam = doc.get("camara") or {}
    k = cam.get("intrinsics") or [0]
    ref = (cam.get("pre_correction_array") or [0, 0, w, h])[2]
    focal = k[0] * w / max(1.0, ref) if k[0] else 0.657 * w
    return w, h, focal, frames


def main(argv):
    if argv and argv[0] == "--mock":
        out, scan = Path(argv[1]), argv[2]
        w, h, _, frames = read(scan)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(struct.pack("<II", w, h) + frames[0])
        print(f"{out}: {w}x{h} from {Path(scan).name}")
        return
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    for scan in argv[1:]:
        w, h, focal, frames = read(scan)
        name = Path(scan).name.split(".")[0]
        with open(out / f"{name}.bin", "wb") as f:
            f.write(b"RDF1" + struct.pack("<IIId", w, h, len(frames), focal))
            for frame in frames:
                f.write(frame)
        print(f"{name}.bin: {len(frames)} frames {w}x{h}, focal {focal:.1f}")


if __name__ == "__main__":
    main(sys.argv[1:])
