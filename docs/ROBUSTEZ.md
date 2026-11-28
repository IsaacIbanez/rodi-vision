# Robustness — what happens when things go wrong (T-048)

> For the demo and the jury's "technical quality / robustness with bad photos" (10 %).
> Test: `py -m pytest eval/test_robustez.py -q` — **85 cases, 0 errors 500, 0 hangs, 0 invented depths** (first run 18:55, re-run 20:35,
> Nil's laptop, real levels in memory; external AI replaced by fakes so it is fast and free).

## One-line answer for the jury
**Nothing crashes:** with no internet, no API key, Gemini quota exhausted, black / burnt / blurred /
rotated / tiny / huge / HEIC / non-image photos, broken videos or odd JSON, every endpoint answers
with a clear message for the mechanic ("repeat the photo", "type it by hand"), in seconds.

## Matrix
AI conditions: **no key** · **no network** · **quota 429** (each case runs under all three).
Re-run 2026-11-28 20:35 after D-030 (N3 = wear indicator, no coins) and T-006 (exposure reasons).

| Input | N2 sidewall (`/api/n2`, motor auto) | N3 tread (`/api/n3`, wear indicator) |
|---|---|---|
| Black photo | 200 · "No se ha podido leer la medida: introdúcelo a mano" (~7 s) | 200 · "Foto muy oscura: busca más luz y repite la foto." |
| Burnt (white) photo | 200 · same as above (~4 s) | 200 · "Foto quemada (¿flash o sol directo?)…" |
| Blurred | 200 · "…introdúcelo a mano" (~7 s) | 200 · "Foto desenfocada: toca la pantalla para enfocar la banda…" |
| Rotated 90° | 200 · "…introdúcelo a mano" (~7 s) | 200 · no depth (was a false 1.8 mm → fixed, see below) |
| Tiny 40×30 | 200 · "…introdúcelo a mano" (~5 s) | 200 · "Foto con muy poca resolución (40x30)." |
| Huge 6000×4000 | 200 · "…introdúcelo a mano" (~13 s, slowest case) | 200 · "No distingo el testigo de desgaste: foto de lado del surco…" (~1 s) |
| Fake HEIC | 200 · "El archivo no es una imagen legible: repite la foto" | 200 · "Foto HEIC de iPhone: pon la cámara en 'Más compatible' (JPG)…" |
| Not an image | 200 · "El archivo no es una imagen legible" | 200 · "No se puede leer la foto." |
| Empty file | 400 · "Archivo vacío" | 400 · "Archivo vacío" |

| Other | Result |
|---|---|
| N1 text: empty, spaces, emoji, 5 000 chars, "DOT", impossible size | 200 with warnings; missing `texto` → 400 with message |
| N3: 5 photos / unknown position | handled / 400 "posicion debe ser una de …" |
| N4: `{}`, `neumaticos` as string or list, null tyres, unknown positions, text in mm, absurd DOT, 1e9 mm, negative mm, unknown language | 200, no traffic light for unusable data, warnings (**was a 500 → fixed in T-068**) |
| N5: non-video file, 4 KB truncated MP4 | 200 with `danos: []` and a warning |
| `/api/salud` with AI down | 200 |

## Found and fixed
- **N3 false positive (T-088 → fixed by n3, T-091):** a tread photo with horizontal stripes but no wear
  indicator was read as one (1.8 mm, confidence 0.77). `nivel3/testigo.py` now requires a uniform dark groove
  boxed in by lighter blocks on both sides; `test_n3_no_indicator_never_invents_a_depth` guards it.
- **N4 crashed (500) when `neumaticos` was not an object** → T-068: the report now cleans malformed input;
  negative depths and unusable values give "no measurement", never a colour.

## Known limits (honest answers if asked)
- **N2 is slow on bad photos without AI** (5-17 s here, local OCR on the laptop CPU); it still answers.
  With real phone photos of a whole wheel we measured 45-190 s with the AI on a congested free tier
  (D-021 moved to Flash-Lite and time caps for that).
- Real network loss on the phone side (tunnel down) is covered by the app's offline fallbacks and by
  `?demo=1` (recorded real answers, `app/src/demo/README.md`).

## Demo-server endurance (T-144, 2026-11-29 ~01:00, Isaac's laptop, Win 11, Python 3.14)
Driver: `python -m eval.smoke --url http://localhost:PORT --endurance 5 --parallel 2` against ONE `scripts\demo.ps1`
process (no Vite). Each run = full headless reception (plate → 4 wheels: sidewall + wear-indicator photo → review →
360° video → report + QR), inputs rotated over Didac's 14 sidewalls, Nil's wear-indicator photos and Rodi's 5 videos
(N5 from the cache bundle: **zero cold LLM calls**, N2 `local`). Server state read from the new read-only
`GET /api/diagnostico` (memory, jobs, folder sizes; also works through a tunnel).

| run | before (up to 4 image jobs at once): time · settled RSS · **peak** | after (`RODI_PESADOS=1`, N2/N3 one at a time): time · settled RSS · **peak** |
|---|---|---|
| idle | — · 55 MB · 55 MB | — · 55 MB · 55 MB |
| reception 1 | 21 s · 207 MB · **1 201 MB** | 33 s · 207 MB · **956 MB** |
| reception 2 | 24 s · 216 MB · 1 758 MB | 35 s · 220 MB · 956 MB |
| reception 3 | 27 s · 220 MB · 1 758 MB | 31 s · 230 MB · 956 MB |
| reception 4 | 23 s · 250 MB · 2 042 MB | 28 s · 255 MB · 998 MB |
| reception 5 | 25 s · 267 MB · 2 042 MB | 30 s · 266 MB · 998 MB |
| 2 receptions in parallel | 39 s · 272 MB · **3 458 MB** | 55 s · 288 MB · **998 MB** |
| +30 s idle | 271 MB | 287 MB |

Left behind after every run (both columns): **uploads 0 files**, **background jobs 0** (table capped at 500),
threads back to 2. The N5 frames folder only grows with a *new* video (+0.6 MB per video, keyed by video hash) and
the annotated N3 pictures by photo hash: bounded by the number of distinct inputs, not by the number of receptions.

**Found and fixed:** the phone uploads each photo as soon as it is taken (D-017), so up to 4 OCR/N3 jobs ran at
once; each allocates hundreds of MB (ONNX OCR on full-size photos) → peak 1.2 GB for one reception and 3.5 GB for
two at once — the likely cause of Didac's laptop dying (HUMANOS T24). Now `backend/main.py` runs the image levels
(N2, N3) **one at a time** (`RODI_PESADOS`, default 1; N1/N4/N5 not limited). Peak stays ~1 GB whatever the number of
receptions or phones; cost +5-10 s per reception and 2 parallel receptions in 55 s instead of 39 s (the
receptionist does not wait: results arrive in the background). Also: the upload size cap (200 MB) is now checked
while streaming, not after writing the whole file. Tests: `backend/test_main.py` (heavy levels never overlap and
never mix inputs; upload cap; diagnostics).

**Practical limit:** the demo laptop needs **~1.1 GB free** for the backend (peak ~1 GB on the first local OCR,
flat after that). Settled memory grows ~12 MB per reception (207 → 287 MB after 7): **no restart needed for the
demo**; on a laptop that is short of memory, restart `demo.ps1` every ~20 receptions (extrapolated, not measured).
