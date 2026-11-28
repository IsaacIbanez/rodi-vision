# Robustness — what happens when things go wrong (T-048)

> For the demo and the jury's "technical quality / robustness with bad photos" (10 %).
> Test: `py -m pytest eval/test_robustez.py -q` — **84 cases, 0 errors 500, 0 hangs** (2026-11-28 18:55,
> Nil's laptop, real levels in memory; external AI replaced by fakes so it is fast and free).

## One-line answer for the jury
**Nothing crashes:** with no internet, no API key, Gemini quota exhausted, black / burnt / blurred /
rotated / tiny / huge / HEIC / non-image photos, broken videos or odd JSON, every endpoint answers
with a clear message for the mechanic ("repeat the photo", "type it by hand"), in seconds.

## Matrix
AI conditions: **no key** · **no network** · **quota 429** (each case runs under all three).

| Input | N2 sidewall (`/api/n2`, motor auto) | N3 tread (`/api/n3`) |
|---|---|---|
| Black photo | 200 · "No se ha podido leer la medida: introdúcelo a mano" (~5 s) | 200 · "Foto movida o desenfocada." |
| Burnt (white) photo | 200 · same as above (~6 s) | 200 · "Foto movida o desenfocada." |
| Blurred | 200 · "…introdúcelo a mano" (~12 s) | 200 · "Foto movida o desenfocada." |
| Rotated 90° | 200 · "…introdúcelo a mano" (~12 s) | 200 · "No veo la moneda: métela de pie…" |
| Tiny 40×30 | 200 · "…introdúcelo a mano" (~14 s) | 200 · "Foto con muy poca resolución (40x30)." |
| Huge 6000×4000 | 200 · "…introdúcelo a mano" (~17 s, slowest case) | 200 · "Foto algo desenfocada…" (~4 s) |
| Fake HEIC | 200 · "El archivo no es una imagen legible: repite la foto" | 200 · "Foto HEIC de iPhone: pon la cámara en 'Más compatible' (JPG)…" |
| Not an image | 200 · "El archivo no es una imagen legible" | 200 · "No se puede leer la imagen." |
| Empty file | 400 · "Archivo vacío" | 400 · "Archivo vacío" |

| Other | Result |
|---|---|
| N1 text: empty, spaces, emoji, 5 000 chars, "DOT", impossible size | 200 with warnings; missing `texto` → 400 with message |
| N3: 5 photos / unknown position | handled / 400 "posicion debe ser una de …" |
| N4: `{}`, `neumaticos` as string or list, null tyres, unknown positions, text in mm, absurd DOT, 1e9 mm, negative mm, unknown language | 200, no traffic light for unusable data, warnings (**was a 500 → fixed in T-068**) |
| N5: non-video file, 4 KB truncated MP4 | 200 with `danos: []` and a warning |
| `/api/salud` with AI down | 200 |

## Found and fixed
- **N4 crashed (500) when `neumaticos` was not an object** → T-068: the report now cleans malformed input;
  negative depths and unusable values give "no measurement", never a colour.

## Known limits (honest answers if asked)
- **N2 is slow on bad photos without AI** (5-17 s here, local OCR on the laptop CPU); it still answers.
  With real phone photos of a whole wheel we measured 45-190 s with the AI on a congested free tier
  (D-021 moved to Flash-Lite and time caps for that).
- **N3 says "blurred" for black/burnt photos**: correct outcome (repeat), less precise reason.
- Real network loss on the phone side (tunnel down) is covered by the app's offline fallbacks and by
  `?demo=1` (recorded real answers, `app/src/demo/README.md`).
