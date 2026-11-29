# nivel5/modelo3d — the car in 3D with its damages pinned (T-154)

Rotate the car, tap a damage → photo of the moment in the video + description. Built from a `detectar()` answer
(Level 5), **no LLM calls, no network**.

```
py -3 -m nivel5.modelo3d all                 # Rodi's 5 videos, from the cached audit detections
py -3 -m nivel5.modelo3d mi_coche --deteccion out5.json --video mi_coche.mp4
py -3 -m http.server 8765                    # from the repo root, then:
# http://localhost:8765/nivel5/modelo3d/visor.html?car=jordi        (?base=<folder> for any other output)
```
![jordi](../../data/rodi/nivel5/modelo3d/visor_jordi.png)

## Output contract (the frontend only needs this)
`data/rodi/nivel5/modelo3d/<video>/`:
- `modelo.glb` — glTF 2.0 binary, ~57 KB. One node per part, **named with the canonical vocabulary** of
  `nivel5/postproceso.py` (`puerta_delantera_izquierda`, `parachoques_trasero`, `llanta_trasera_derecha`…) so a
  damaged part can be highlighted by name; root node `coche` rotated −90° about X (model is Z-up, glTF is Y-up).
- `pines.json` — `{video, origen: "generico"|"reconstruccion", unidades: "m", ejes, modelo, analisis, matricula,
  vehiculo, pines: [{id, pieza, lado, tipo, gravedad, xyz: [x,y,z], normal: [x,y,z], frame, t, descripcion}]}`.
  Axes: **+X = front of the car, +Y = the car's LEFT, +Z = up, origin = centre of the wheelbase on the ground**
  (metres). `frame` = relative path of a 320-px thumbnail (`frames/NN.jpg`) or null; `t` = seconds in the video.
- `visor.html` (this folder) is the reference viewer: three.js r170 vendored in `vendor/` (works offline), orbit
  with touch, pins coloured by `gravedad` (grave red, media orange, leve yellow), damaged parts tinted, tap a pin →
  card. In the app it only needs `modelo.glb` + `pines.json` + the thumbnails, and the same −90° X rotation for
  the pin group.

## Track B (this, `origen: "generico"`) — done
A procedural low-poly compact car (≈ 4.3 × 1.8 × 1.45 m, our own geometry written in `__init__.py`, no external
asset) with every canonical part as a box/cylinder; each damage goes to the centre of its part's outer face (left
parts on +Y, right parts on −Y, front +X, rear −X, roof +Z, wheels on their outer face), several damages on the same
part are spread 12 cm apart; `otro` goes to the middle of its side. Thumbnails come from the saved evidence frame
(`data/cache/nivel5`) or, failing that, the video at the damage's timestamp. Works for ANY video's detection.
Limits: the body is generic (not the real model/colour), and the pin is at the part's centre, not at the exact
spot of the damage (`zona` text is shown in the card instead).

## Track A (`origen: "reconstruccion"`) — real 3D from the video
Owner `n3` (time-boxed 90 min, see the task). Same contract → the viewer loads it unchanged.

**Hardware (Nil's laptop):** no NVIDIA GPU (Intel Arc integrated), Core Ultra 7 155H, 31 GB RAM → CPU only: no
COLMAP dense stereo (CUDA), no Gaussian splatting.

**Attempt 1 — classic SfM, pycolmap 4.2.1 (BSD-3, CPU)** · `py -m nivel5.modelo3d.reconstruccion <video>`:
sharpest frame every 0.3 s (≤ 1280 px) → SIFT (8192 features) → sequential matching → incremental mapping →
coloured sparse cloud + 3 orthographic views (`data/rodi/nivel5/modelo3d/_trackA/*_sfm_vistas.png`, red = cameras).

| video | frames | registered | 3D points | time (features / matching / mapping) | result |
|---|---|---|---|---|---|
| sergi (white BMW X1, glossy) | 111 | 81 | 4 157 | 8 / 32 / 12 s | camera arc OK, almost **no points on the car** (white glossy paint has no texture; points are pillars and other cars) |
| jordi (old blue Mégane, faded paint) | 250 | 211 | 6 597 | 17 / 17 / 93 s | full loop of the camera, the car's **footprint** shows in the top view, but far too sparse to recognise the car |

Verdict: **no-go for classic SfM** on these phone videos (glossy paint, car park, no dense stereo without CUDA).

**Attempt 2 — VGGT (Meta, CVPR 2025), learned feed-forward multi-view reconstruction, CPU → GO.**
`py -m nivel5.modelo3d.reconstruccion.vggt_cpu jordi --n 20` (code cloned in `data/cache/vggt`, outside git;
PyTorch 2.15 CPU). 20 frames evenly spread over the walk-around (518 px) → cameras + depth maps → coloured dense
cloud: **2.7 M points** (top 50 % confidence), load 307 s (first run, incl. the 5 GB download), inference
**546 s** on the Core Ultra 7 (≈ 7.4 GB RAM). The car is clearly recognisable: roof and windscreen from above,
wheels with the hubcap from the side, rear lights and the plate "B 7348 TD" from behind
(`data/rodi/nivel5/modelo3d/_trackA/jordi_vggt_vistas.png`).
- **Licence:** run with the original `facebook/VGGT-1B` checkpoint (**CC-BY-NC 4.0: non-commercial, hackathon
  demo only** — Nil's decision 01:45) because access to `facebook/VGGT-1B-Commercial` was still pending review.
  For any real use, switch to the Commercial checkpoint: `RODI_VGGT_CKPT=facebook/VGGT-1B-Commercial` (same code).
  VGGT code: VGGT licence (commercial use allowed, no military use).
- **To the contract:** `py -m nivel5.modelo3d.reconstruccion.a_contrato jordi` → `data/rodi/nivel5/modelo3d/
  jordi/reconstruccion.glb` (coloured POINTS, voxel-downsampled ≤ 150 k) + `pines_reconstruccion.json`
  (`origen: "reconstruccion"`, scale normalised to 4.2 m because the reconstruction has no metric scale; each
  damage pinned on the first surface the camera saw at its timestamp). Kept next to Track B's `modelo.glb` /
  `pines.json` (not overwritten) so the backend keeps serving the generic model until someone switches.
- Not real-time: ~10 min per car on this CPU → an offline "after the reception" step, or a GPU server.
- **Published (02:20):** jordi re-run with **`facebook/VGGT-1B-Commercial`** (access approved; VGGT licence, commercial
  use allowed): 20 frames, 565 s on CPU → cropped to the car (inside the camera loop, above the ground, below roof
  height) + confidence/isolated-point cleanup → `jordi/reconstruccion.glb` (106 k points, 1.7 MB) +
  `reconstruccion.ply` + `pines_reconstruccion.json` (16 pins). Views: `_trackA/jordi_vggt_coche_vistas.png`.
  Quick viewer: `py -m http.server 8766 --bind 127.0.0.1` (repo root) →
  `/nivel5/modelo3d/reconstruccion/visor_nube.html?video=jordi`.
- Tried and dropped (02:40): 26 frames picked evenly by ANGLE (21 kept) + looser confidence → 4.2 M points but a
  distorted car (wheels lost, skewed sides): too wide a baseline between neighbouring frames for VGGT. Frames
  evenly spread in TIME (overlapping neighbours) work better → use `vggt_cpu.py` without the SfM cameras, or delete
  data/cache/modelo3d/<video>/sparse before running it.
- **Completion (Nil's options 1+2, 02:35):** the published GLB has three node groups — `nube_real` (seen in the
  video), `nube_simetria` (mirrored about the car's mid-plane only where the video saw nothing, paled) and
  `carcasa_*` (Track B's generic body scaled to the measured car, translucent). Damages stay on real points.
- **Other videos:** handed to `app` on Didac's laptop (RTX 3050, 4 GB) — task T-168, `vggt_cpu.py` uses CUDA + bf16
  automatically; start with `--n 12` on 4 GB.

## Tools and licences
- three.js r170 (`vendor/three.module.min.js`, `vendor/jsm/{loaders/GLTFLoader.js, controls/OrbitControls.js,
  utils/BufferGeometryUtils.js}`) — MIT, © three.js authors, `vendor/LICENSE-three.txt`; from the npm package `three`.
- The car geometry and the GLB writer are ours (this repo). OpenCV / numpy (already in requirements) for thumbnails.

## Pins on the real reconstruction (T-169, n3data)
Track A placed each pin where the camera was looking at the damage's second → it followed the camera, not the
part: on jordi 4 pairs of damages shared one point, the front-left headlight and the rear-left wing landed on the
RIGHT side, roof/wheel pins sat at door height. `py -3 -m nivel5.modelo3d.pines_reales <video>` re-places them with
the Track B rule (the part decides): generic anchor of the part scaled to the reconstructed car (length / width /
height from `alineacion`), never across the car's centre line, snapped to the outer skin of the cloud within
0.30 m (nearest point if none); several damages on one part are spread along the face; the old point is kept as
`xyz_camara`.

| jordi (16 pins) | right side | right part x-range | shared points |
|---|---|---|---|
| camera pins (before) | 14/16 | 12/16 | 4 pairs |
| **part-snapped (after)** | **16/16** | **15/16** (mirror 2 cm behind the generic range: the real car's mirror) | **0** |

Views in the app's 3D tab after the fix: `data/rodi/nivel5/modelo3d/jordi_pines_qa_a.png`, `…_b.png`. The app copy
(`app/public/reconstruccion/jordi/pines_reconstruccion.json`) is refreshed with the same file. Run it for every new
reconstruction (T-168) before copying it to the app.

## Base mesh per body type (T-183, D-043)
`py -3 -m nivel5.modelo3d.base [sergi jordi elisenda]` writes `data/rodi/nivel5/modelo3d/<v>/malla.glb` (+ copy in
`app/public/reconstruccion/<v>/malla.glb`): a clean generic car from Kenney "Car Kit" 3.1 (**CC0**, vendored in
`base/`), scaled to the real car (sergi BMW X1 → `suv-luxury` 4.50×1.85×1.64 m; jordi Renault Megane →
`hatchback-sports` 4.36×1.81×1.45 m; elisenda Corolla Touring Sports → `suv-luxury` lowered, 4.65×1.79×1.46 m).
Frame as agreed with n3 (T-186): glTF Y-up, **+X = front**, +Y = up, −Z = car's left (= contract frame rotated −90°
about X), wheels on y = 0, centred; transforms baked into the vertices. Input of `py -m nivel5.proyeccion <v> --malla`.
Why not image → 3D: TripoSR (MIT, CPU) on our close-up frames (sergi rear 1 s, jordi side 3 s, sergi front 15 s) gave
boxy blobs, not cars; TRELLIS.2 / TripoSG need a CUDA GPU.
