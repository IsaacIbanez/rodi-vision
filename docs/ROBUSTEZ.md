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

## Level 2 local-only (no AI) on Didac's 14 real sidewall photos (T-132, n3data, D-038)
`py -3 -m nivel2.evaluar --motor local` (RapidOCR on the laptop, 0 LLM calls; ~65 s/photo on Nil's laptop, ~10 s on
Isaac's). Every OCR plan of `nivel2.ocr_local.leer` was dumped per photo to see *where* each field is lost.

| photo | size (w/a/rim) | load+speed | DOT | why a field is lost |
|---|---|---|---|---|
| 01 | ✅ | ✅ | ✅ | — |
| 02 | ❌ | ❌ | ❌ | read but broken: "205/55 LBELE 205765R" (rim lost), DOT 2826 glued in "201VC17X2826" without the word DOT |
| 03 | ✅ | ❌→✅ | (none) | read but misparsed: "22575081798Y" (slash read as 7, R as 8) → **fixed** |
| 04 | ❌ (235/60 vs 225/50) | ✅ | (none) | misread digits (2→3, 5→6) in every plan: not fixable by rules |
| 05 | ✅ | ✅ | ❌ | DOT not detected in any plan |
| 06 | ❌ | ❌ | ❌ | **not detected**: no text in any plan (whole wheel at ~1 m, text ~30 px) |
| 07 | ❌ | ❌ | (none) | **not detected** (same) |
| 08 | ✅ | ✅ | (none) | — |
| 09 | ❌ | ❌ | ❌ | **not detected**: only "HB0726" (the DOT date, without the word DOT) |
| 10 | ❌ | ❌ | ✅ | detected but unreadable ("805745R17", "021853192WR2") |
| 11 | ✅ | ✅ | ❌→✅ | DOT date hidden by OCR junk "DOT 1CX4L@21HP2624" → **fixed** |
| 12 | ❌ | ❌ | ❌ | almost not detected: "185160R5" (rim digit lost) |
| 13 | ❌→✅ | ✅ | ✅ | size without slash + junk word before the rim "18565 FICTENT R15" → **fixed** |
| 14 | ❌ | ❌ | ❌ | **not detected** (only "70T" fragments) |

**Fixes (nivel2/postproceso.py, text rules, ~0 ms):** junk symbols inside the DOT code; size without slash with a junk
word before the rim; R read as 8 in a glued size. Cross-plan voting was checked on the dump and adds nothing beyond
these (no photo has a group that only a losing plan reads correctly).
**Honest conclusion:** 5 of the 14 photos (06, 07, 09, 12, 14) give almost no text in any OCR variant — whole-wheel
shots at ~1 m where the code is ~30 px high. No text rule can fix that: the local path needs **close-ups**
(code ≈ ⅓ of the photo width, HUMANOS T12) and the capture guide must ask for them.
Capture-guide check: the app already asks for it (`app/src/i18n.ts` `ayudaFlancoCorta`: "De prop (30-40 cm): la mida
ocupa mitja foto. Sense flaix"), so the 14 test photos simply predate that guide.

**Result (`py -3 -m nivel2.evaluar --motor local`, same laptop, before → after T-132): 31/80 (39 %) → 38/80 (48 %)
of fields**, 4 → 5 photos perfect (03 now fully read, 11 gets its DOT, 13 its size, 14 one field). Per field after:
width 6/14, aspect 6/14, rim 7/14, load 7/14, speed 8/14, DOT 4/10. (The 42/80 of `eval/DRY_RUN.md` comes from
`eval/corregir` on Isaac's laptop, a different scorer — re-run it there for a like-for-like number.) The fourth fix
is in `nivel2/ocr_local.py`: each OCR plan is now scored on the *corrected* text, so a plan that the rules can repair
wins over a weaker one. No regression: nivel2 tests 64/64 (the synthetic bench is not generated on this laptop —
~65 s/photo here; the rules only add matches that the code-format checks validate). With the cheap Gemini
confirmation (`RODI_N2_CONFIRM=1`, T-027) the same photos reach ~86 % when there is quota.

### Retake signal for unreadable sidewalls (T-150)
When a read happened but no valid size came out, `leer_flanco` now returns `repetir: true`, `motivo_repetir`
(`demasiado_lejos | borrosa | oscura | sin_texto`), `altura_texto_px` (estimate, when the whole wheel is in frame:
2.5 % of the tyre radius) and puts ONE retake instruction first in `avisos` ("Acerca el móvil al código del flanco
(30-40 cm, que ocupe media foto) y repite la foto"). Never set when the size was read; not set on an engine failure.
On Didac's 14 photos (local-only): raised for the 7 without a size — 02, 06, 07, 09, 10, 12, 14, all
`demasiado_lejos`, estimated code height 19-31 px — and for none of the 7 whose size was read. Cost ~0.1 s, only on
the photos that raise it.

## Level 1 — real-world code variants (T-149)
**Level 1 parser stress (n12, T-149, 2026-11-29 01:20) — `nivel1/casos_reales.csv`, 208 real-world codes in 13
  families, parametrised test `nivel1/test_casos_reales.py` (`python -m nivel1.test_casos_reales` prints the table).**
  Before → after (right / cases): metric 28/28 → 28 · no spaces 14/22 → 22 · case/spacing 22/22 · ZR 15/15 ·
  P/LT/C 13/15 → 15 · extras 16/16 · DOT 12/12 · flotation 0/4 → 4 · motorbike 5/5 · OCR noise 14/34 → 34 ·
  malformed 10/13 → 13 · old notation 2/4 → 4 · catalogue+DOT 18/18 · **total 169/208 (81 %) → 208/208**, < 1 ms/code.
  Fixes (nivel1/api.py): rim stuck to the load index after a digit (`225/40R1892Y`); OCR letters for digits only
  inside a plausible size / load index (O/S/I/L/|/B → 0/5/1/1/1/8: `205/5S RI6 9IV`); size without aspect ratio
  (`185R14C 102/100R` → perfil null + warning); flotation inches (`31x10.50R15LT` → 267 mm, perfil null);
  old `HR15`/`VR15` → speed from the size; impossible width/profile/rim (999, 57, R31) → **null + warning**
  instead of a confident wrong value. N2 local on the 14 real photos unchanged (42/80), no regression.

## Level 2 — cheap model on every photo (D-039, T-165, 2026-11-29 ~02:20, Isaac's laptop)
Didac's 14 real whole-wheel sidewall photos (truth `data/propio/nivel2/etiquetas.csv`, 80 fields). Model calls with
the free-tier key, LLM disk cache ON (one pass each); "local" = RapidOCR on the laptop CPU after T-155.

| Engine | Fields / 80 | Photos fully right | s / photo | € / photo (estimate) |
|---|---|---|---|---|
| Local OCR only (`motor=local`, offline) | 52 (65 %) | 5 | ~8 | 0 |
| gemini-3.5-flash-lite, 1 read, crop at 1600 px | 53 (66 %) | 3 | 2.4 | 0.0002 |
| **gemini-3.5-flash-lite, 1 read, crop at 1024 px** | **55 (69 %)** | 3 | ~2 | 0.0002 |
| gemini-3.1-flash-lite, 1 read, 1600 px | 54 (68 %) | 3 | 2.4 | 0.0002 |
| gemini-3.6-flash, 1 read, 1600 px | — | — | > 20 s cap on 13/14 (free tier, 20 req/day) | 0.0008 |
| **`auto` default (D-039): local + flash-lite 3.5 @1024 in parallel, B/C reads on disagreement, N1-validated vote** | **65 (81 %)** | **7** | 13.6 (max 19, in the background, D-017) | 0.0006 |

Default chosen: `motor="auto"` with a key = local OCR and **gemini-3.5-flash-lite** on every photo, the crop sent at
**1024 px** (`RODI_N2_LADO_LLM`), read A started in parallel with the local OCR; when the two disagree, reads B
(enhanced) and C (unwrapped) of the model break the tie; every read goes through the N1 rules before the vote, so a
size that does not validate never wins. `RODI_N2_CONFIRM=0` = old local-first. Without key / quota / network /
within the 20 s cap: the local read is the answer, `motor_usado: "local"` + `respaldo_local` (`sin_clave`, `tiempo`,
`sin_respuesta`) + a Spanish warning. What leaves the laptop: the cropped sidewall photo (≤ 1024 px), nothing else.
**Number to quote for Level 2: 81 % of fields on 14 real whole-wheel photos (local + cheap model), 65 % fully offline.**

**T-181 (Isaac, 2026-11-29 03:40): ONE full-resolution photo of the whole wheel.** Didac's photos are 4000×2252
px, but Level 2 used to cut them three times (wheel crop ≤ 2000 px, local OCR ≤ 1600 px, model copy ≤ 1024 px), so
the code looked "19-31 px high" (T-155). Now the crop keeps the photo's resolution (`RODI_N2_LADO_RECORTE` 4000),
the model gets the full-res crop (`RODI_N2_LADO_LLM` 4000). The local OCR keeps its 2000 px crop / 1600 px input:
at full res it read WORSE (48/80 vs 52/80; T-155's passes are tuned for that scale). Same 14 photos:
| Engine | before | after |
|---|---|---|
| model alone (flash-lite 3.5, 1 read) | 55/80 at 1024 px | **60/80 (75 %)** on the full-res crop |
| local OCR alone (offline) | 52/80 (65 %) | 52/80 (65 %) — unchanged (full res tried: 48/80) |
| `auto` default (local + model, D-039) | 65/80 (81 %), 7 perfect, 13.6 s | **66/80 (82 %), 8 perfect, 11.1 s**, 0.0006 €/photo |
App: the in-app viewfinder now asks `takePhoto()` for the sensor's maximum resolution; where the browser cannot take
a full-sensor still (no ImageCapture: Safari on iPhone) the native camera (full-res photo) is used instead of a video
frame. The sidewall prompt asks for the whole wheel ("Tota la roda a la foto, amb la mida a la vista").
**Number to quote for Level 2: 82 % of fields on 14 real whole-wheel photos (local + cheap model); 65 % fully offline.**

### DOT on whole-wheel photos: DOT-only second pass on full-resolution sidewall tiles (T-185, tof, 2026-11-29 05:30)
Isaac's phone test: size OK, DOT missed. On the 14 photos the 4 lost DOT dates were three misreads of the LAST digit
(0920 / 0923 for 0924, 0112 for 0122) and one not found: on a whole-wheel photo the DOT date is ~25 px high and the
model reads it from a downscaled copy of the whole crop.
**Fix (`nivel2/preproceso.teselas_dot` + `nivel2/api._dot_read`):** when the normal reads do not settle the date
(`acuerdo.dot` = nada / uno / empate) and the cloud model is in use, the sidewall ring is unwrapped at the photo's
full resolution, cut into 5 overlapping tiles (108° each, text upright), enlarged ×2 and sent in ONE extra call
with a DOT-only prompt ("the 4 final digits one by one; date alone is fine if the plant code is unreadable; null
if no DOT"). A date the model is sure of and that passes the N1 rules (week 01-53, not in the future) decides the
DOT group; otherwise the answer says why: `dot_motivo` = `no_encontrado` ("No se ve la fecha DOT en esta foto
(puede estar en la otra cara…): haz una foto de cerca del código DOT") or `dudoso`, so the app can ask for the
close-up (T-188). `pase_dot` = {llamadas, leido}. `RODI_N2_DOT=0` switches it off. Offline path untouched.

| 14 real whole-wheel photos, same day, same cache | DOT date | all fields | time / cost per photo |
|---|---|---|---|
| `auto` default, before (`RODI_N2_DOT=0`) | 6/10 | 65/80 (81 %) | 9.6 s · 0.0006 € |
| `auto` default, after | **8/10** | **67/80 (84 %)** | 9.1 s · 0.0007 € |
| `barato` (model only), before → after | 6/10 → **8/10** | 65/80 → **67/80** | 9.4 → 7.1 s |
| `local` (offline) | unchanged — the pass needs the cloud model | 52/80 (65 %) | — |

Fixed: 05 (0920 → 0924) and 12 (0112 → 0122). Still wrong: 06 (same tyre as 05, last digit 3/8 for 4: reported as
`dudoso`) and 14 (date oval ~18 px, half hidden by leaves: `no_encontrado`). Photo 08, labelled "DOT not visible",
does show the tail of its DOT at the edge of the frame ("…0636 1425"); the pass read 1425 in some runs and nothing in others.
What was tried and dropped: the 4 strips stacked in one image (4/10: the model downsizes it and loses the digit
again), 5 tiles as 5 parallel calls (same hits, but the requests-per-minute limit pushed them past the 20 s cap),
CLAHE tiles (same 6/10 alone, more split votes). Numbers vary by ±1 field between runs (model, not code).

### Size not read on whole-wheel photos: second pass on pieces of the full photo (T-185, tof, 2026-11-29 05:35)
The other 10 lost fields were photos 07 and 09: no size at all. Cause: the wheel detection. On 07 and 09 the Hough
circle lands on the RIM (and on 06 on the wheel arch), so the tyre crop and the unwrapped strip show spokes, not
sidewall; a radial brightness profile does not separate rubber from arch or shadow reliably either.
**Fix (`nivel2/preproceso.teselas_foto` + `nivel2/api._tile_read`):** no detection at all — when the size or the
load/speed is not settled (nada / uno / empate) and the cloud model is in use, the whole full-resolution photo is
cut into 3 × 2 overlapping pieces, enlarged ×1.5, and sent in ONE extra call (same prompt format as the normal
reads). Its size and load/speed decide the unsettled groups (N1-validated like every read); its DOT is dropped on
purpose (at that scale it repeats the 0920-for-0924 misread and would "confirm" it — the DOT keeps its own pass).
Alone, that single call reads size + load/speed on 13 of the 14 photos (65/70 fields). Both passes run at the same
time when both are needed.

| 14 real whole-wheel photos, default `auto`, same day | size (3 fields) | load / speed | DOT | all fields | time · cost |
|---|---|---|---|---|---|
| before (`RODI_N2_DOT=0`) | 12/14 each | 11/14 · 12/14 | 6/10 | 65/80 (81 %) | 9.6 s · 0.0006 € |
| + DOT pass | 12/14 each | 11/14 · 12/14 | 8/10 | 67/80 (84 %) | 9.1 s · 0.0007 € |
| + DOT pass + size pass | **14/14 each** | **13/14 · 14/14** | **8/10** | **77/80 (96 %)**, 10 photos perfect | 9.0 s · 0.0008 € |
| `local` (offline), after | — | — | — | 52/80 (65 %), unchanged | 8.0 s · 0 € |

Still wrong: 06 (shot from the side, half under the arch: load index 82 for 86, DOT last digit; flagged `uno` /
`dudoso`) and the DOT of 14 (`no_encontrado`). A DOT-pass date older than 12 years that no normal read saw is not
accepted on its own (misread guard). Runs vary by ±1-2 fields (model, not code); 81 nivel2 tests green.
**Number to quote for Level 2 (proposal to orq, pending one run on the demo laptop): 96 % of fields on 14 real
whole-wheel photos with the cheap model (was 82 %); 65 % fully offline.**

### N2 latency: model reads in parallel with the local OCR (T-194, n12, 2026-11-29 06:40)
Dry run 1.5 on Didac's laptop: 27.3 s/photo with the cheap model. Timeline per photo (cold cache, my laptop): the
`auto` chain was strictly sequential — local OCR (5-13 s, incl. its ×2 tiled pass) → read B (CLAHE crop, 2.4 MB) →
read C (unwrapped, 1 MB) → DOT / size pass (5-6 tiles, 4-6 MB) — each model call 1.5-6 s, plus the occasional request
stuck 17-30 s behind the free-tier rate limit. On a slower uplink that adds up to Didac's 27 s.
**Fix (`nivel2/api.py`, `RODI_N2_PARALELO=1` default, only when a key is configured):**
1. Reads A, B and C start together with the local OCR; the DOT / size passes start as soon as the model reads are in
   (on what they say), not after the local OCR. The vote uses the SAME reads as before (local, A, B, C only when A and
   B disagree; a pass only when the final vote leaves its group unsettled) — only B/C are paid for on the rare photo
   where local and A already agree (+0.0004 €).
2. Once two model reads are in, a straggler gets `RODI_N2_GRACIA_S` = 3 s more and is left behind (B stands in for a
   slow or failed A) instead of holding the answer up to the 20 s cap.
3. With the cloud in use the local OCR skips its ×2 tiled pass (T-155): that pass is the offline rescue for small
   text; next to the model reading the full-res photo it added no field (79/80 with it, without it, and even with no
   local OCR at all, cached model answers) and cost up to 6 s. Without a key, or if every model read fails, the local
   OCR keeps / gets back its tiled pass: offline unchanged.

| 14 real whole-wheel photos | fields | time per photo |
|---|---|---|
| sequential vs parallel, same cached model answers | 79/80 = 79/80 (identical decisions) | — |
| photos 05-08, cold cache, back to back: sequential → parallel | 19/22 → 19/22 | 21.8 → **11.0 s** (max 24.4 → 14.1) |
| one photo at a time, cold cache (03, 08): parallel final | 10/10 | **9-11 s** (critical path = local OCR ~9 s) |
| all 14 back to back, cold cache, parallel final | 77/80 (model run-to-run ±2) | 13.8 s mean; 4 photos 19-26 s = rate limit of a 14-photo burst (~28 calls/min) |
| `local` (offline, no key) | 52/80 (65 %), unchanged | unchanged |
(b) of the task, photos 07 and 09 without any size: already fixed by T-185's size pass (size 14/14).
`RODI_N2_PARALELO=0` restores the sequential path. 89 nivel2 tests (8 new: same decision as sequential, overlap,
straggler, B for a failed A, tiled pass skipped only with the cloud, offline path untouched).
