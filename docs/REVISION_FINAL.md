# Final review (T-213, D-053) — `tof`, 2026-11-29 09:31-09:55

Reviewed: `origin/main` as it was at 09:31 (tag `entrega-2026-11-29-0915` + n12's docs commit). Findings only:
nothing was changed except this file. How it was done: the grader path was RUN on a clean export of the tree
(`git archive`, no caches) with a fresh virtualenv built from `requirements.txt` (Python 3.14, no API key); the
rest was read by four independent reviewers (backend + web app, the iPhone app, every public number against its
source, delivery + contracts) and every item ranked BLOCKER below was re-checked by hand. Items marked
UNVERIFIED could not be confirmed in the time.

**Verdict: five blockers, none of them deep.** Two are code with small, low-risk fixes (B1 the grader skips Face ID scans; B4 the 3D car
restarts itself), one is the live demo server being down (B2), two are public sentences that are not true as written
(B3 "works offline", B5 "the app shows the ±"). Everything else is text, or can be avoided by how the demo is driven.
No leaked secret, no licence problem, and the grader runs all five levels on a clean machine.

Ranking: **BLOCKER** = the jury's grading, the live demo or a public claim breaks · **SHOULD FIX before 10:30** =
cheap, low risk, visible · **AFTER** = real, not for today.

## 1. BLOCKERS

### B1 · The grader cannot run our Level 3 method (Face ID scans are skipped) — code, 3 lines
- **Where:** `eval/corregir.py:161-172` (`descubrir`, level 3).
- **Scenario (run):** `python -m eval.corregir --nivel 3 --entrada data/propio/nivel3/tof/R03_C_td_r2.json.zz`
  prints "No level 3 element found", writes `{"total": 0}` and exits 0. A folder of scans, or a tyre subfolder
  with a scan inside, gives "0 elements" too. Only images and files whose suffix is exactly `.json` are taken;
  RodiDepth saves `<name>.json.zz`.
- The level itself is fine: `nivel3.api.medir([], posicion="DI", capturas_xr="<that file>")` answers
  `{"interior": 5.5, "centro": 5.8, "exterior": 5.1}`, `metodo_usado: "tof"`, about 3 s, offline.
- `eval/README.md` has no Face ID example: its Level 3 example uses the OLD ToF file `R02_DI.json` (answers
  all-null "the depth sensor does not distinguish the grooves") and synthetic wear-indicator photos, the method
  D-047 removed from the app. A jury member following the README reproduces every level except the one we present.
- **Fix:** accept names ending in `.json`, `.json.zz`, `.json.gz` wherever `.json` is accepted today (file per tyre
  and inside a tyre folder), id = the name up to the first dot; one example line in `eval/README.md`; one test.
- **Risk:** low — new extensions only; nothing accepted today changes.

### B2 · The demo server address is dead (live, not code)
- **Scenario (observed 09:38):** `https://utc-alone-championships-lectures.trycloudflare.com` answered 200 at
  ~09:05 and does not resolve at 09:38 (NXDOMAIN on two resolvers; other sites resolve). A quick tunnel loses its
  name when `cloudflared` stops: the tunnel on Didac's laptop died or restarted. The address is written in
  `coord/estado/app.md`, D-053 and the message Isaac was given for the integrated app.
- **Fix (no code):** bring the tunnel up, publish the new address, stop the laptop from sleeping, and keep the LAN
  address (`http://<ip>:8000`) written down as the second way in. The integrated iPhone app takes either (shake →
  type the address).
- **Risk:** none. This is the one item that can sink the demo by itself.

### B3 · "Works offline" is said without its conditions — text
- **Where:** `README.md:10-11` ("Everything runs on the laptop, local first; external AI is only a labelled
  fallback"), `docs/DEVPOST.md:74` ("Every level works offline on a normal laptop"), `docs/PITCH.md:16` ("sin
  internet, sigue funcionando"), deck `docs/presentacion/index.html:137`.
- **Why it is false as written:** `README.md:17` itself says the cheap model reads every sidewall photo by default
  (D-039); Level 5 has no local path — run with no key it answers `analisis: "no_disponible"` for any video that
  is not one of Rodi's five cached ones.
- **Fix:** "Levels 1, 3 and 4 run on the laptop; Level 2 uses a cheap model by default and drops to local OCR with
  no internet (94 % → 65 % of the fields); Level 5 needs the model and says 'not available' offline. Every level
  always returns a valid JSON." **Risk:** none.

### B4 · The 3D car restarts itself about twice a second in two of its three places — code, 2 edits + rebuild
- **Where:** `app/src/revelar3d.tsx:36-165` builds the whole scene (new WebGL renderer, model, animation from
  zero) in one effect whose dependencies are `[danos, matricula]` — the identity of the array. `Asistente`
  re-renders every 500 ms (`app/src/App.tsx:132`, the clock), so a caller that builds a new array on each render
  restarts the scene on each tick; the 3 s "fall back to the 2D sheet" timer is cleared each time, so the fallback
  required by D-052 never fires either.
- **Scenarios (read in the code, NOT observed in a browser — `app` can confirm in ten seconds):**
  (a) the wait car during the 360° analysis: `app/src/ficha.tsx:129` passes `danos={[]}`, a new array every
  render — for the whole wait the turning car snaps back to its start every half second;
  (b) the report page: `app/src/App.tsx:721` builds `danos.map(...)` on every render (used at `:741` → `:812`) —
  the reveal never gets past the sweep, no pins, the label stays on "Escanejant el cotxe…";
  (c) the reveal right after the scan (`PasoVideo`, a stable state array) is the one that works; it restarts once
  per thumbnail that arrives in the first seconds (`app/src/fondoN5.ts:37,70`), then runs.
  Not affected: the customer's QR report and the delivery comparison.
- **Fix:** `ficha.tsx:129` a module-level constant for the empty list; `App.tsx:721` the mapped list in
  `useMemo([danos])`. Sturdier: key the effect on a string of the damages' ids and parts instead of the array.
- **Risk:** low, but it is a rebuild of the demo server and needs 30 s of watching it move (a screenshot does not
  show it). **Without code:** open the app with `?v3d=0` (2D sheet everywhere, no reveal).

### B5 · "…and the app shows the ± next to the number" is not true in the reception — text (or 1 line of code)
- **Where:** the D-051 sentence, quoted in the pitch, the deck and `docs/DEMO.md`.
- **Why:** `incertidumbre_mm` is rendered only in `app/src/medidaN3.tsx:24-26`, the "measure one tyre" screen
  that D-046 took out of the visible flow (`setModoN3(true)` is never called). The wheel card of the reception
  (`app/src/App.tsx:510-526`) shows the confidence chip and the warning "Medida con el sensor de profundidad
  Face ID del iPhone: orientativa (±1 mm)" — in Spanish also on the Catalan screens (no pattern for it in
  `app/src/i18n.ts`).
- **Fix:** say "…and the app labels it as an orientative measure, ±1 mm"; or one line in `TarjetaNeum` that prints
  `calibracion.incertidumbre_mm` (code + rebuild). **Risk:** none for the text.

## 2. SHOULD FIX before 10:30 (text unless said otherwise)

| # | Where | What is wrong | Say instead |
|---|---|---|---|
| S1 | `README.md` "Grading script", `eval/README.md` | Level 5 with no key answers "not available"; Rodi's five videos answer in full after `python -m nivel5.cache_demo import` (run: 5 videos OK), but that command is not in either file; `README.md:36` says "everything except N5 works without it" | one line: "Level 5 without a key: run `python -m nivel5.cache_demo import` first" |
| S2 | `docs/DEVPOST.md:7` (title), `docs/PITCH.md:16` and `:38`, deck `:166` | "check-in in one minute" is the photo time of the OLD flow, measured before the Face ID scan existed; `docs/DEMO.md` says the current flow is not timed | "about a minute of photos for the four wheels" where it says photos; "under 3 minutes" for the reception |
| S3 | `README.md:17`, `docs/PITCH.md:37` | "only the cropped wheel leaves the laptop": the size pass sends the whole photo in 3×2 pieces (`nivel2/api.py`, T-185) | "the sidewall photo leaves the laptop" |
| S4 | `README.md:17`, `docs/PITCH.md:36`, `docs/DEMO.md:111` | "0.0006 €/photo"; the pipeline that gives 94 % costs 0.0008 € (`docs/ROBUSTEZ.md:224`) | "under 0.001 € per photo" |
| S5 | `README.md:75-77`, deck `:154` | "~365 tests, ~1 min", "376 passed"; `docs/ENTREGA.md:136` says 743 passed in 172-330 s. `RODI_LENTOS=1 pytest` is bash-only | the real count and time; the PowerShell form |
| S6 | `docs/DEVPOST.md:39-40`, `docs/PITCH.md:13` and `:35`, deck `:129` | Xsara "0 false new damages" without saying these are the two night videos the comparison was tuned on (8 before tuning, `nivel5/README.md`) | add "on the two night videos we tuned on" |
| S7 | `docs/DEMO.md:114`, `docs/PITCH.md:34` | "3 de cada 4 cosas que marcamos son reales" (old 21/28) and "los 9 daños" | "21 de 25" as in `DEMO.md:166`; "8-9 de 9" |
| S8 | `docs/PITCH.md:11`, `docs/DEVPOST.md:38` | side right 19/20 without the caveat that `README.md:20` carries (scored after swapping left/right on 10 rows of Rodi's own sheets; 17/20 before) | copy the caveat |
| S9 | `nivel2/README.md:16`; `docs/LOCAL.md:12-15,30` (linked from `README.md:11` and `:125`); `README.md:127` → `nivel3/protocolo/PROTOCOLO.md` | 96 % (D-049 says 94 %); LOCAL.md still describes "Gemini only if confidence < 0.7", "N5 paused", ToF/wear-indicator N3, "84 cases"; PROTOCOLO.md describes the Android ToF + wear-indicator photo | 94 %; one line on top of LOCAL.md and PROTOCOLO.md: "superseded, see README" |
| S10 | `docs/DEMO.md:144-146` | "3 validation photos (not used for tuning) 15/15 …" comes from the old pipeline; later fixes were made photo by photo on all 14, so 94 % is an in-sample figure | delete the sentence |
| S11 | `docs/DEMO.md:126`, `app/src/demo/` | `?demo=1` (the offline Plan B) still shows three wheels measured "con el testigo" (D-047) | if it is shown on stage, say "recorded before the Face ID scan"; data change is AFTER |
| S12 | Level 3 sentence (D-051) | true for tyre AVERAGES; per groove the worst is 1.2-1.4 mm (`docs/IDEAS.md:404-405`), the ten scans are single bursts, R01's caliper value is uncertain | keep the sentence (decision), answer "per tyre, three tyres" if asked |
| S13 | `docs/DEVPOST.md:77` | "All the numbers … re-run with one command per level": N2 and N5 need a key and vary between runs (75-79/80, 8-9/9) | "the grader runs every level with one command" |
| S14 | `.env.example`, `docs/ENTREGA.md:15,55,79-81` | the example is from 28 Nov and ENTREGA's own step is still open (content not read: `.env*` is off limits to me) | Isaac checks it lists `GEMINI_API_KEY` with no value; tick the step |
| S15 | `docs/ENTREGA.md:20` (D-045, copy without `data/rodi/`) | such a copy still carries Rodi-derived material (`app/public/reconstruccion/{angel,…}`, `docs/img/n5_3d_*.png`), git history has `data/rodi/`, and it breaks the Level 5 example and the no-key cache | give the jury read access to the private repo instead of an export |
| S16 | `docs/CONTRATOS.md` | lags behind the code, all additive: `seguridad` also `media-alta` / `media-baja` (`nivel5/api.py:412`); Face ID `calibracion.distancia_mm / repetibilidad_mm / incertidumbre_mm`, `estrias[].dispersion_mm / angulo_grados`, `vistas`, `vistas_dispersion_mm`, `capturas_validas`, `frames`; comparar `desaparecidos`; Level 4 `redaccion` | add them as optional (orq's file) |


Code items of the same rank (each needs a web rebuild; none is needed if the operator knows the way round):

| # | Where | Scenario | Fix · way round |
|---|---|---|---|
| S17 | `app/src/App.tsx:392-396`, `:425-428` | "Tornar a escanejar" is practically unreachable: the wheel auto-advances 700 ms after the scan button is tapped, so a `repetir` answer always arrives after that wheel's screen is gone, and going back bounces forward again | add `\|\| n.repetirEscaneo` to the guard at `:393` · on stage a refused scan shows its reason and "Falta" in the review: type the millimetres there |
| S18 | `app/src/i18n.ts:213-251` vs `nivel3/profundidad_xr.py:787` (and `:746,759,764,783`) | every good Face ID scan shows a Spanish sentence on the Catalan screens | add the patterns to `AVISOS_CA` · none needed |
| S19 | `app/src/jsonVista.tsx:43-47,76,116`; `app/src/App.tsx:753-754`; `tof-ios/Sources/Shell.swift:285,356` | inside the iPhone app's web view "Descarregar" / "Tot en un fitxer" (a download of a blob), "Imprimir" and "Obrir enllaç" probably do nothing (UNVERIFIED on a device) | use "Copiar" / "Compartir"; show print and the customer link from Safari |

**The iPhone app (integrated, run 46238975509), read as a stranger's code: no blocker.** A fix costs a build and
one of the few installs left, so these are rules for whoever holds the phone:

| # | Where | Scenario | Rule on stage |
|---|---|---|---|
| U1 | `tof-ios/Sources/App.swift:765-776, 872-885, 420-427, 486-490` | the save / upload completions ignore the capture token: ✕ during "Enviant…", then the next wheel → the old upload finishing closes the new scan (or "Tornar a enviar" posts the old file to the new wheel) | never press ✕ while "Enviant…" is on screen; wait for "Enviat" or the error |
| U2 | `tof-ios/Sources/Shell.swift:241, 262` vs `:330-351` | a `rodidepth://` link arriving from Safari while a page dialog (`confirm`) is open dismisses the dialog without answering it — WebKit raises an exception (crash) | answer any dialog before leaving the app; do not mix Safari and the app on the same phone during the demo |
| U3 | `tof-ios/Sources/Shell.swift:72, 192` | shaking the phone may stop opening the server panel after typing in any field (no first responder afterwards) | relaunch the app and shake at once, or open `rodidepth://servidor?url=…` from Safari |
| U4 | `tof-ios/Sources/Shell.swift:293-297, 311-319` | a dead tunnel that still answers with a Cloudflare error page counts as "loaded": the server panel does not come up by itself (a name that no longer resolves, today's case, does bring it up) | same as U3 |
| U5 | `tof-ios/project.yml:20-25` | long-press on an image → "Save to Photos" kills the app (no `NSPhotoLibraryAddUsageDescription`) | do not use that menu |

## 3. AFTER (code is frozen; none of these stops the demo)
- `eval/corregir.py`: the exit code is 0 even when elements failed or none was found (run: 2 of 5 failing → 0;
  0 elements → 0). A script that checks `$?` cannot tell.
- `backend/main.py:468`: the error path of `/api/n5/comparar` returns `{"nuevos", "avisos"}` without `agravados` /
  `ya_estaban`; `app/src/salida.tsx:49` then throws and falls back to the local comparison (degraded, not broken).
- `nivel3/profundidad_xr.py:787` says "orientativa (±1 mm)" while the app shows `incertidumbre_mm` next to the
  number (two different ± on one card); `:738` says "más de 1 mm" for a 0.6 mm threshold; the ToF message still
  offers "la foto del testigo de desgaste".
- `backend/main.py:286`: an unreadable scan answers `metodo_usado: "truedepth"`, the real path `"tof"`.
- `requirements.txt`: `pillow-heif` is missing while `eval/corregir.py:43` accepts `.heic` (Level 3 answers null
  + "instala pillow-heif").
- Level 4: a depth given as the string `"5,7"` is ignored without a warning; a negative depth passes through.
- `README.md:119` "three cars … all VGGT-1B-Commercial": the app ships reconstructions of which angel and bea are
  `VGGT-1B, CC-BY-NC` (their `pines_reconstruccion.json`) — UNVERIFIED which text is stale.
- Level 5 precision is quoted as 21/25 (`eval/DRY_RUN.md:115`) and 20/24 (`nivel5/README.md`): two scorings of
  different runs; pick one.
- Guided scan and "one iPhone app" are listed as future in `docs/DEVPOST.md:85-86` and the deck although both are
  built (an under-claim).

- Web app: the scan token lives only in memory (`app/src/capturaN3.tsx:68`, `app/src/api.ts:217`): a page reload
  while scanning drops the wheel and orphans the uploaded scan; a cancelled scan leaves the wheel "pending" for
  5 minutes (rescanning works). `app/src/salida.tsx:115` lets the delivery video be recorded with no entry sheet,
  so every damage comes out "new" — type the plate and use the same browser / app for entry and exit (sheets are
  per browser). `app/src/fondoN5.ts:27-38`: an exception inside the success handler leaves the spinner forever.
  The backend builds `modelo3d` per analysis (`backend/main.py:361`) and the app never reads it.
- `backend/main.py:287` (unreadable scan) still says "usa la foto del testigo de desgaste" (D-047); run: a garbage
  upload answers all-null with that sentence and no `repetir` flag.
- iPhone app: `stopRunning()` is called on the delegates' own queue (`tof-ios/Sources/App.swift:150-153`; never
  run on a device — if it blocked, a second in-app scan would get no frames; the Safari flow never stops the
  session); no "no frames" watchdog (a failed camera set-up only writes to the hidden log, tap the grey figures
  line); the colour-frame path has never run on a device (off without an install: open the reception as
  `<server>/?rodidepth=foto%3D0`); the guiding sounds follow the silent switch (ring on, volume up); the 60-frame
  fallback burst is ~17 MB against 5-6 MB for a guided scan (`?rodidepth=rafaga%3D24` shrinks it).

## 4. Checked and fine
- **Grader path, run on the clean export, fresh virtualenv, no key:** Level 1 (5 lines incl. junk and a blank),
  Level 2 (two real photos + a broken file: local OCR answers, the broken one gets a readable warning), Level 3
  (ToF `.json`, odd JSON), Level 4 (good, empty, odd, a list, broken JSON: the two bad ones carry `error` and the
  rest go on), Level 5 (no key → "not available" in 13 s; after the cache import the five videos answer in full:
  0 / 0 / 5 / 15 / 4 damages). One JSON per element + `_resumen.json` written; works from another working
  directory; `import backend.main` works; `pip install -r requirements.txt` exits 0 on Python 3.14.
- **Secrets:** no key pattern in tracked files nor in history (`AIza…`, `sk-ant-`, `ghp_`, `xox*`, private keys);
  `.env` is ignored and was never committed.
- **Licence (D-045):** `LICENSE`, `README.md:5-6`, `docs/DEVPOST.md:95-96`, `docs/PITCH.md:40` agree; no
  open-source wording for our code; `app/package.json` is `private` with no licence field.
- **Decisions respected in the public texts:** no "82 %", no "0.5 mm", no "sub-millimetre" outside the "do not
  say" lists; the 3D car is called a similar model (D-043).
- **Repo contents:** largest tracked file 19.8 MB; no caches, `node_modules` or build output tracked.
- **Contracts:** Level 1 and Level 4 run offline against the contract with odd inputs: 0 exceptions, 0 contract
  problems; Level 5 enums are forced into the documented sets; the Face ID answer keeps `repetir` ⇒ confidence
  ≤ 0.2 and `avisos[0]` = `repetir_motivo`; `relieve` has the documented shape.
- **Backend, the Face ID hand-over, run in-process on the clean export (no key):** `/api/salud` reports the five
  levels; a real scan POSTed to `/api/escaneo/<token>` is measured in 5.7 s and the poll returns the depths, the
  position, `relieve` and the uncertainty; a second upload to the same token replaces the first (scan again
  works); an unknown token answers "esperando", a bad one 400, no file 422, garbage a valid all-null answer;
  nothing is left in `data/subidas/`.
- **Backend by reading:** uploads are kept until their job ends; the shared job and drop-box tables are under one
  lock and bounded; a failing level gives a JSON 500 for that call only and never takes the reception down;
  polling loops in the app are bounded (5 and 10 minutes) and ignore stale answers; relative paths and CORS work
  behind the tunnel; the 90 MB video cap is applied before the upload; `tsc --noEmit` is clean; ca / es keys are
  complete; `?v3d=0` turns the 3D off; a missing `relieve` / `estrias` is caught by the error boundary.
- **iPhone app by reading:** session set-up order and locking, depth conversion (row stride, finite and range
  checks before the cast), array indexing, JSON without NaN, the cold start from a link (either callback order),
  every `decidePolicyFor` path calling its handler once, the ✕ during the countdown, the guided-to-burst fallback
  and the first-frame anchoring, memory of a 60-frame save (~150-200 MB), the upload timeout (an idle timeout: a
  slow upload survives), the Info.plist usage strings, no retain cycle that keeps the camera on. No data race
  that bites: the capture state is touched on the depth queue only, the configuration on the main thread only.
- **Checked in CI before the freeze, not on a phone:** the integrated app's build, 65 command-line checks of the
  link parser and the capture gate, and the in-app round trip against a stand-in server in the simulator.

## 5. What was NOT checked
- Nothing was observed on a real iPhone: the integrated app has never run on one (Isaac is installing it now).
- The 3D reveal (B4) was read, not watched in a browser. Which build the demo server serves could not be checked:
  its address was dead (B2).
- No run with an API key (grader "with key", Level 2 cloud path, Level 5 on a new video): no model calls were made
  during the review. The `.env.example` content was not read.
- The deck was checked as text (`docs/presentacion/index.html`), not as rendered slides.
