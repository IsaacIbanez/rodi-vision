# Local first — what runs on the laptop and what needs the internet (D-032, T-070)

> Rodi likes local models. Every level runs **on the laptop by default**; an external API (Gemini) is
> only a **fallback** when the local result is missing or low-confidence, and the answer **says so**.
> Offline check: 2026-11-28 20:10, Nil's laptop, backend in memory, **no API key and network cut**
> (dead proxy), real levels.

## Per level
| Level | Local (default) | External fallback (when) | Labelled in the answer | Offline result (no key, no network) |
|---|---|---|---|---|
| N1 code text | Rules parser (`nivel1`) | none | — | ✅ 200, instant: `205/55 R16 91V DOT 1221` read |
| N2 sidewall photo | Local OCR (RapidOCR, CPU) + N1 parser | Gemini Flash-Lite only if the local read is missing or confidence < 0.7; capped 20 s (`RODI_N2_TOPE_LLM_S`) | `motor_usado` (`local` / `local+barato`), `coste_estimado_eur` | ✅ 200 in **44 s** (real Didac photo, CPU OCR), `motor_usado: local`, size read |
| N3 tread depth | **ToF depth JSON** (`capturas_xr`, `metodo_usado: tof`) or **wear-indicator photo** (`metodo_usado: testigo`), OpenCV/NumPy | Gemini only to locate the TWI lines when OpenCV cannot (`testigo._lineas_llm`); off with `RODI_N3_SIN_LLM=1` | `metodo_usado` | ✅ TWI photo 0.5 s → centre 4.2 mm; ToF JSON 2.6 s → 6.0 / 4.5 / 3.0 mm |
| N4 report | Rules + **local ca/es templates** (T-069) | LLM wording only with `RODI_N4_LLM=1` (2 s cap) | `redaccion` (`plantilla` / `llm`) | ✅ 200, instant, `redaccion: plantilla` |
| N5 360° video (paused, D-015) | — (no local detector yet) | Gemini video model | — | ⚠️ 200 in 1.2 s with "No se pudo analizar el vídeo (LLMNoDisponible): repite la grabación o anota los daños a mano" → the mechanic fills the damage sheet by hand |
| Backend | FastAPI on the laptop | — | `GET /api/salud` → `"gemini": true/false` | ✅ 200, `gemini: false` |

## For the demo / jury
- **"It runs on the laptop and works without internet."** N1, N2, N3 and N4 work offline; the AI is a
  labelled backup (`motor_usado`, `metodo_usado`, `redaccion`).
- **Only N5 needs the internet** (paused level): offline it degrades to the manual damage sheet, never a 500.
- Offline N2 is slower on whole-wheel photos (local OCR on CPU, ~45 s here); close-up sidewall photos
  (30-40 cm, D-022 guide) are much faster.
- Plan B if everything fails: `?demo=1` (recorded real answers, `app/src/demo/README.md`).

## Not local-first yet
- **N5** (`nivel5/api.py`): Gemini only. Paused (D-015); if resumed, look at a local detector first (D-032).
  Owner informed.

See also `docs/ROBUSTEZ.md` (84 failure cases, 0 errors 500).
