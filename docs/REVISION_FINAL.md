# Final review (T-213, D-053) — `tof`, 2026-11-29 09:31-10:15

Reviewed: `origin/main` as it was at 09:31 (tag `entrega-2026-11-29-0915` + n12's docs commit). Findings only:
nothing was changed except this file. How it was done: the grader path was RUN on a clean export of the tree
(`git archive`, no caches) with a fresh virtualenv built from `requirements.txt` (Python 3.14, no API key); the
rest was read by four independent reviewers (backend + web app, the iPhone app, every public number against its
source, delivery + contracts) and every item ranked BLOCKER below was re-checked by hand. Items marked
UNVERIFIED could not be confirmed in the time.

**Status 09:45: grader path, public numbers, delivery and contracts are in; the backend + web app and the iPhone
app reviews are still running and will be added below before 10:15.**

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
