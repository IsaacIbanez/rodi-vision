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

## Tools and licences
- three.js r170 (`vendor/three.module.min.js`, `vendor/jsm/{loaders/GLTFLoader.js, controls/OrbitControls.js,
  utils/BufferGeometryUtils.js}`) — MIT, © three.js authors, `vendor/LICENSE-three.txt`; from the npm package `three`.
- The car geometry and the GLB writer are ours (this repo). OpenCV / numpy (already in requirements) for thumbnails.
