"""T-183 / D-043: clean "blueprint" base mesh per body type (generic, CC0) for the Level 5 3D view.

    py -3 -m nivel5.modelo3d.base [sergi jordi elisenda]

TripoSR (single image -> 3D) gave unrecognisable blobs on our close-up frames, and TRELLIS.2 / TripoSG need a CUDA
GPU, so D-043's fallback is used: a generic car mesh per body type from Kenney "Car Kit" 3.1 (CC0, public domain,
www.kenney.nl; vendored in nivel5/modelo3d/base/), scaled to the real car's length / width / height.

Output per video: data/rodi/nivel5/modelo3d/<v>/malla.glb (input of n3's damage projection, T-186) and a copy in
app/public/reconstruccion/<v>/malla.glb. Frame: stored like reconstruccion.glb, i.e. glTF Y-up = contract frame
(+X front, +Y car's left, +Z up, metres) rotated -90 deg about X: glTF +X = front, +Y = up, -Z = car's left.
Wheels on the ground (glTF y = 0), centred in length and width. Transform is baked into the vertices (no root node).
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
import trimesh

from nivel5.modelo3d import OUT_DIR, ROOT

KIT = Path(__file__).resolve().parent / "base"
APP = ROOT / "app" / "public" / "reconstruccion"

# video -> (Kenney model, real car, length, width, height in metres; manufacturer figures, rounded)
COCHES = {
    "sergi": ("suv-luxury", "BMW X1 (SUV)", 4.50, 1.85, 1.64),
    "jordi": ("hatchback-sports", "Renault Megane (compact hatchback)", 4.36, 1.81, 1.45),
    "elisenda": ("suv-luxury", "Toyota Corolla Touring Sports (estate: long roof, lowered)", 4.65, 1.79, 1.46),
    "bea": ("suv-luxury", "Toyota C-HR (compact crossover)", 4.36, 1.80, 1.55),
    "angel": ("hatchback-sports", "Renault Clio (small hatchback)", 4.05, 1.73, 1.44),
}


def construir(modelo: str, largo: float, ancho: float, alto: float) -> trimesh.Scene:
    """Kenney model (glTF Y-up, front +Z, left +X) -> agreed frame (front +X, up +Y, left -Z), real size."""
    escena = trimesh.load(KIT / f"{modelo}.glb", force="scene")
    giro = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])   # +Z -> +X, +X (left) -> -Z
    escena.apply_transform(giro)
    lo, hi = escena.bounds
    centro = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    escala = np.array([largo, alto, ancho]) / (hi - lo)
    m = np.diag([*escala, 1.0])
    m[:3, 3] = -centro * escala
    escena.apply_transform(m)
    return escena


def generar(video: str) -> dict:
    modelo, coche, largo, ancho, alto = COCHES[video]
    escena = construir(modelo, largo, ancho, alto)
    plano = trimesh.Scene(escena.dump())          # bake node transforms into the vertices (no root node)
    dst = OUT_DIR / video / "malla.glb"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(plano.export(file_type="glb"))
    (APP / video).mkdir(parents=True, exist_ok=True)
    shutil.copy2(dst, APP / video / "malla.glb")
    lo, hi = plano.bounds
    return {"video": video, "modelo": modelo, "coche": coche, "bbox_min": lo.round(3).tolist(),
            "bbox_max": hi.round(3).tolist(), "kb": dst.stat().st_size // 1024}


if __name__ == "__main__":
    for v in sys.argv[1:] or list(COCHES):
        print(generar(v))
