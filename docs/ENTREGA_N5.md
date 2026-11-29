# Level 5 — delivery check (T-177, n3, 2026-11-29 ~03:15)

Fresh `git clone` of `main` (4c2668f) into a temporary folder on Nil's laptop, **no API key** (`GEMINI_API_KEY`,
`GOOGLE_API_KEY`, `ANTHROPIC_API_KEY` empty), no LLM call.

| step | command (repo root) | result | time |
|---|---|---|---|
| Level 5 tests | `py -m pytest nivel5 -q` | **69 passed** (api, comparar, postproceso, cache bundle, mejora, modelo3d, Track A converter) | 2 s |
| demo cache bundle | `py -m nivel5.cache_demo import` then `check` | 79 answers + 378 frames imported; **ALL OK** — the 5 Rodi videos answer `analisis: completo` with no key | 24 s |
| grading script | `py -m eval.corregir --nivel 5 --entrada data/rodi/nivel5` | 5 elements, 0 errors; angel 0 · bea 0 · elisenda 8 · jordi 16 · sergi 4 damages, all `completo` | 24 s (4.7 s/video) |
| 3D generic body (Track B) | `py -m nivel5.modelo3d jordi` | `modelo.glb` 57 KB + 16 pins (sergi: 4) | < 1 s |
| real 3D reconstruction (Track A) | committed assets `data/rodi/nivel5/modelo3d/<video>/reconstruccion.glb` + `pines_reconstruccion.json` | present for the 5 videos; viewer `nivel5/modelo3d/reconstruccion/visor_nube.html?video=<v>` | — |

Without the bundle and without a key, every video returns `analisis: "no_disponible"`, `motivo: "sin_clave"` (T-130),
never an empty list that looks like a clean car.

## Fixed during the check
- The first warning shown for jordi / elisenda / angel was "Daño en X visto durante el lateral derecho: comprobar el
  lado". It came from the model's whole-video walk-around, which is mirrored on Rodi's videos; in frame mode the side
  comes from geometry, so the warning was wrong and confusing. Now emitted only in the old whole-video mode
  (`RODI_N5_MODO=video`). No prompt or batch change → the cache bundle stays valid.

## Notes (not bugs)
- `eval.corregir --nivel 5` outputs `detectar()` as is; the optional `modelo3d` field is added by the backend
  (`/api/n5`), not by `detectar()`, so it is absent from the grading JSON — expected.
- `py -m nivel5.modelo3d <video>` rewrites the damage thumbnails in `data/rodi/nivel5/modelo3d/<video>/frames/`
  (same files Track A uses; byte differences only). Do not commit them after a local rebuild unless intended.
- Real reconstructions of sergi / elisenda / bea / angel were made with the CC-BY-NC checkpoint; T-174 (app)
  re-runs them with `VGGT-1B-Commercial`. jordi already uses the Commercial one.

## Tools and licences (Level 5)
Listed in the root `README.md`, "Services we use": Gemini API (frames + whole-video pass, video deleted after the
call), OpenCV/NumPy, three.js (MIT), VGGT code (VGGT licence) + `VGGT-1B-Commercial` weights, PyTorch (BSD),
pycolmap/COLMAP (BSD), huggingface_hub (Apache-2.0). TRELLIS.2 (MIT) was only tested, not shipped.
