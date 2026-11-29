# Grader dry run (T-120)

What Rodi will do: clone `main`, follow the README, run `python -m eval.corregir --nivel N …` (commands of
`eval/README.md`). We do it on everything we have, **online** (with `GEMINI_API_KEY`, LLM disk cache off:
`RODI_LLM_CACHE=0`, so every call is real) and **offline** (fresh clone, fresh venv, no key → D-032: every level
must still return a valid JSON). "Contract-valid" = no `error` and no `avisos_contrato` after `core.esquemas.validar`.

**Run 1:** 2026-11-28 23:10-23:45, commit `8e8fcd9`, Isaac's laptop (Windows 11, Python 3.14.3).
Online = n12's clone; offline = a fresh clone in a short temp folder with a fresh `.venv` (`pip install -r
requirements.txt` after T-121). **Run 2:** ~09:00 on 2026-11-29 on the final `main` (column to add).

## Inputs and commands
| Level | Input | Command |
|---|---|---|
| 1 | `codigos.txt`: the 3 lines of `eval/README.md` + the 14 real codes of `data/propio/nivel2/etiquetas.csv` | `--nivel 1 --entrada codigos.txt --salida out/n1/` |
| 2 | `data/propio/nivel2/` (14 real sidewall photos, Didac) | `--nivel 2 --entrada data/propio/nivel2 --salida out/n2/` |
| 3 | `data/propio/nivel3/nil/` (11 wear-indicator photos, no caliper truth yet) and `data/propio/nivel3/tof/` (2 depth-capture JSON) | `--nivel 3 --entrada data/propio/nivel3/nil --salida out/n3nil/` (same for `tof`) |
| 4 | `car1.json` of `eval/README.md` | `--nivel 4 --entrada n4 --salida out/n4/` |
| 5 | `data/rodi/nivel5/` (Rodi's 5 videos) | `--nivel 5 --entrada data/rodi/nivel5 --salida out/n5/` |

## Run 1 results
| Level | Elements | Contract-valid | Errors | Time (mean / element) | Engine | Accuracy (where we have truth) |
|---|---|---|---|---|---|---|
| 1 online / offline | 17 / 17 | 17 / 17 | 0 / 0 | < 0.01 s | rules (no AI) | 14/14 real codes parsed; the junk line "this is not a tyre" → warning, no crash |
| 2 **offline** | 14 | 14 | 0 | 10.5 s | local OCR (12 also tried the cloud: no key → local kept) | **42/80 fields (52 %), 3/14 photos perfect** (truth `etiquetas.csv`) |
| 2 online | 14 | 14 | 0 | 27.1 s | `local+barato`: the cloud answer took > 20 s on 12/14 photos (rate limit, `RODI_N2_TOPE_LLM_S`) → local reading kept | 42/80 (52 %) — same as offline, see "Findings" 1 |
| 3 `nil/` online / offline | 11 / 11 | 11 / 11 | 0 / 0 | 0.2 s | wear indicator (`testigo`) | no truth yet (`medidas.csv` has no `mm_real`); 1 photo (F04) gives 9.9 mm, see "Findings" 2 |
| 3 `tof/` online / offline | 2 / 2 | 2 / 2 | 0 / 0 | 1.2 s | `tof` (old ARCore captures) | all null + honest warning (grooves not resolvable, D-035) |
| 4 online / offline | 1 / 1 | 1 / 1 | 0 / 0 | < 0.01 s | rules + local template | DI cambiar · DD correcto · TI ilegal · TD planificar (as in `eval/README.md`) |
| 5 **offline** | 5 | 5 | 0 | 0.1 s | none (no key) | `{"danos": [], "avisos": ["No se pudo analizar el vídeo (LLMNoDisponible)…"]}` — valid JSON, no crash |
| 5 online | — | — | — | — | Gemini | **stopped** at 23:30 (orq: free-tier daily quota exhausted, no cold-cache bulk runs). Reference with cache, T-106: angel + bea valid, ~34 s/video cold; audited score in `data/rodi/nivel5/auditoria/README.md` |

Offline, every level answered with a valid JSON and a clear warning where it could not work (D-032 ✅).

**N2 like-for-like re-run (01:15, commit e18d262, after n3data's T-132 + n12's T-149, offline, Isaac's laptop):**
`eval.corregir --nivel 2 --entrada data/propio/nivel2` → **42/80 fields (52 %), 3/14 perfect, 6.1 s/photo** — same
as run 1. T-132's gain (31 → 38/80) was measured on Nil's laptop; here the local OCR (Python 3.14, rapidocr 3.10 +
onnxruntime 1.32) already read those fields, so the two laptops converge around 40/80 with local OCR only. The rest
needs close-ups (5/14 photos unreadable by any OCR) or the cloud confirmation (`RODI_N2_CONFIRM=1`, ~86 % with quota).

## Findings
1. **Gemini rate limit makes `auto` = local.** In the online run, 12/14 sidewall photos waited 20 s for the cloud
   and fell back to the local reading ("La IA en la nube tarda más de 20 s (límite de peticiones)…"), so N2 scored
   52 % instead of the 86 % (`auto`) measured earlier on the same photos (`docs/DEMO.md`). The key is shared by
   several Claudes tonight and the N5 run was using it at the same time. For the demo: **dedicated key, nobody
   else using it** (already in `docs/DEMO.md` "Material"). N2 online re-run alone: not done (quota rule of 23:21); with T-124 (orq) an exhausted daily quota now fails over
   to the reserve model at once instead of burning ~30 s of retries.
2. **N3 `nil/F04.jpg` → 9.9 mm** with `RODI_N3_MAX_MM=9.0` ("depths above this are not credible"): the cap does
   not apply on the wear-indicator path. Reported to the N3 owner (`tof`, D-036).
3. Fresh install had N2 local OCR broken on Python ≥ 3.13 (missing `onnxruntime`) — fixed in T-121 before this run
   (`docs/ENTREGA.md`).

## How to repeat (run 2)
**Quota rule (orq, 23:21):** no cold-cache bulk runs on the free tier. Run 2 is **offline** (fresh clone, no key)
unless a billed demo key exists (HUMANOS T15); online only with the LLM cache ON.
From a fresh clone of the final `main` with a fresh venv:
```bash
unset GEMINI_API_KEY GOOGLE_API_KEY          # offline run (default for run 2)
python -m eval.corregir --nivel 1 --entrada codigos.txt --salida out/n1/
python -m eval.corregir --nivel 2 --entrada data/propio/nivel2 --salida out/n2/
python -m eval.corregir --nivel 3 --entrada data/propio/nivel3/nil --salida out/n3nil/
python -m eval.corregir --nivel 3 --entrada data/propio/nivel3/tof --salida out/n3tof/
python -m eval.corregir --nivel 4 --entrada n4 --salida out/n4/
python -m eval.corregir --nivel 5 --entrada data/rodi/nivel5 --salida out/n5/
```
N2 accuracy = fields of `nivel1.interpretar(codigo)` vs the output (same fields as `nivel2/evaluar.py`);
N5 score = copy `out/n5/<video>.json` to `data/rodi/nivel5/auditoria/<video>_dry.json` in a scratch clone and run
`python data/rodi/nivel5/auditoria/puntuar.py dry`.

## Run 1.5 results (pre-freeze, T-190)
Run by `app` on 2026-11-29 05:05-05:25, `main` at 5a2b1a5, Didac's laptop (Win 11, Python 3.14); pasted here by
`orq` from app's message (the file was locked by T-120). Offline = fresh clone in a temp folder, no key (existing
Python env, not a fresh venv). Cheap model = Didac's key, LLM cache ON (quota rule), N2 + N5 only (N1/N3/N4 make no
LLM call by default). Outputs stayed on Didac's laptop (not pushed).

| Level | Run 1 | Run 1.5 offline | Run 1.5 cheap model |
|---|---|---|---|
| 1 | 17/17 valid | 17/17 valid, 0 errors, 7 warnings = real (codes without DOT, junk line, 10-year tyre) | = offline |
| 2 | 42/80 (52 %), 3/14 perfect | 14/14 valid · 52/80 (65 %), 4/14 perfect, DOT 4/10, 9.3 s/photo, engine local | 14/14 valid · 64/80 (80 %), 7/14 perfect, DOT 6/10, 27.3 s/photo, engine local+barato on 14/14 |
| 3 nil / tof | 11/11, 2/2 valid | 11/11, 2/2 valid, 0 errors | = offline |
| 4 | DI cambiar · DD correcto · TI ilegal · TD planificar | same, redaccion=plantilla | = offline |
| 5 | offline valid; online stopped (quota) | 5/5 valid, analisis=no_disponible (sin_clave) + D-037 warning | 5/5 valid, analisis=completo, 3-6 s/video (cache), plates read; puntuar.py: 9/9 strict (100 %), 20/27 lenient, 21/28 real detections, side 19/20 |

Regressions: none in validity or accuracy (no invalid JSON, no error, offline D-032 holds). Findings:
- N2 cheap model 64/80 here vs 66/80 in D-042: 2 fields, within the run-to-run variation; the number to quote stays.
- N2 latency 27.3 s/photo here vs 11.1 s in T-181: every photo did 4 reads (A+B+C after disagreement), each sending
  the full-res 4000 px crop → T-194.
- This run is from before T-185's DOT-only second pass (tof, 05:12): run 2 (~09:00) must include it.

## Run 2 — Level 2 first (T-120/T-204, n12, 2026-11-29 07:15-07:58, Isaac's laptop, Python 3.14.3)
orq asked for the N2 number ahead of the rest of run 2 (nivel2/ frozen: T-185 + T-194 in main). Rest of run 2 at ~09:00.

| Run | Commit | Result | Speed |
|---|---|---|---|
| Cheap model (Isaac's key, **cold cache: every call real**, `RODI_N2_PARALELO=1`, one run) | `7a3bbdb` | 14/14 valid, 0 errors, engine `local+barato` 14/14 · **75/80 = 94 %**, 10/14 perfect · width 14/14, profile 14/14, rim 14/14, load index 13/14, speed 13/14, **DOT 7/10** | **18.3 s/photo** (grader: 14 photos one after the other, cold cache, T-185 second passes on unsettled photos; 1/14 hit the 20 s rate-limit cap and kept the local field) |
| Offline, fresh clone, no key | `f408ddd` / `07a26a8` | 14/14 valid · **52/80 = 65 %**, 4/14 perfect (= run 1.5) | 11.8 / 9.1 s/photo |

Quoted number (D-049, replaces D-042): **"94 % of the fields with the cheap model, 65 % with no internet"**; speed in the
deck/pitch = "about 10 s per photo on the demo server, read in the background while the next wheel is photographed"
(T-194, one photo at a time on a warm server); the 18.3 s above is the sequential cold-cache grader run. tof's earlier
run of the same code gave 77/80 (96 %): the lower, independently repeated figure is the one quoted.

## Run 2 — full (T-120, n12, 2026-11-29 08:41-08:52, Isaac's laptop, Windows 11, Python 3.14.3)
Offline = fresh clone (short folder, its own `.venv`, `pip install -r requirements.txt`), no key, `fa43b2b`.
With key = n12's clone, `4538604`, Isaac's Gemini key, **LLM disk cache ON** (quota rule): answers already in the
cache (from tonight's runs, including other people's runs on the same photos/videos) are reused, so the with-key N2
score here is an upper bound — the quoted cold-cache figure is the one in "Run 2 — Level 2 first" (D-049).

| Level | Run 1.5 offline / cheap model | Run 2 offline (no key) | Run 2 with key (cache ON) |
|---|---|---|---|
| 1 | 17/17 valid | 17/17 valid, 0 errors, 7 real warnings (codes without DOT, junk line, 10-year tyre); 14/14 labelled codes parsed | = offline |
| 2 | 52/80 (65 %) / 64/80 (80 %) | 14/14 valid · **52/80 (65 %)**, 4/14 perfect (width 11, profile 11, rim 10, load 7, speed 9 of 14; DOT 4/10) · 11.8 s/photo, engine `local` | 14/14 valid · **79/80 (99 %)**, 13/14 perfect (only miss: didac_14 DOT not read) · 9.9 s/photo, `local+barato` 14/14. Cold cache, same code: 75/80 (94 %), 18.3 s/photo |
| 3 nil / tof | 11/11, 2/2 valid | 11/11, 2/2 valid, 0 errors (wear-indicator path still accepted, D-047; tof captures → null + honest warning) | = offline |
| 4 | DI cambiar · DD correcto · TI ilegal · TD planificar | same, `redaccion=plantilla` | = offline |
| 5 | 5/5 valid no_disponible / 9/9 strict, 20/27, 21/28, side 19/20 | 5/5 valid, `analisis=no_disponible (sin_clave)` + D-037 warning, 8-17 s/video | 5/5 valid, `analisis=completo`, plates read 5/5, 5-36 s/video (cache) · `puntuar.py`: **9/9 strict (100 %)**, **20/27 lenient (74 %)**, **21/25 real/plausible detections (84 %, was 21/28 = 75 %: tof's T-197 rim check removed 3 false ones)**, side 19/20 |

**Regressions vs run 1.5: none.** 0 invalid JSON, 0 errors in 10 grader runs; offline (D-032) holds on every level.
Gains: N2 offline unchanged, N2 with the cheap model 80 % → 94 % cold (T-181/T-185/T-194); N5 precision 75 % → 84 %
with the same recall. `pytest` on the fresh clone after T-207: 743 passed, 0 failed (`docs/ENTREGA.md`).
