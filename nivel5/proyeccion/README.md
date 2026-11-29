# Level 5 · damages projected onto the clean mesh (T-186, D-043)

```
py -m nivel5.proyeccion sergi jordi elisenda              # placeholder two-box mesh
py -m nivel5.proyeccion sergi --malla path/to/malla.glb   # n3data's mesh (T-183)
py -m pytest nivel5/proyeccion -q
```
Needs `data/cache/modelo3d/<v>/vggt.npz` (Track A VGGT run, not in git) and the detection
`data/rodi/nivel5/auditoria/<v>_deteccion.json`. Writes `data/rodi/nivel5/proyeccion/<v>.json` (committed).

## Mesh input (agreed format)
GLB stored like `reconstruccion.glb`: glTF Y-up, i.e. the contract frame (+X front, +Y car's left, +Z up) with a
−90° rotation about X. Any scale / offset: the mesh is scaled uniformly to the car length (4.2 m), centred on the
footprint, wheels on z = 0 (VGGT width/height are too noisy to stretch it). Only the **front must face +X** (glTF +X).

## Output `data/rodi/nivel5/proyeccion/<v>.json`
- `camaras[]`: per VGGT frame `t`, `centro` (contract frame, m), `R` (camera-from-contract rotation: rows = camera
  x right / y down / z forward), `K` (intrinsics of the 518 px VGGT image: frame width → 518, height centre-cropped).
- `danos[]`: detection fields + `xyz`, `normal` on the mesh (contract frame), `metodo`
  (`rayo_camara` = first hit of the ray from the camera at the damage time; `pieza` = that hit was on the wrong
  side / end for the part, so Track A's part-snapped pin was dropped onto the mesh; `sin_impacto`), `punto_2d` +
  `punto_2d_origen` (`box_2d` / `punto_2d` from the detection, else `centro_imagen`).

## Limits
- The current detection has a timestamp per damage but **no 2D box**, so the ray goes through the image centre
  (the frame Gemini chose shows the damage, usually near the centre). A `box_2d` ([ymin, xmin, ymax, xmax], 0–1000,
  Gemini's native format) in the detection is used automatically when present.
- The camera pose at the damage time is interpolated (centre linear, rotation slerp) between the 20 VGGT frames.
