# Pre-delivery code review (T-143, n3) — 2026-11-29 ~01:00

Read-only review of tonight's diffs (since 2026-11-28 21:30) written by others, before the delivery at 11:00.
No LLM calls; nothing outside this file was changed. Severity: **high** = can break the demo or the grading,
**medium** = wrong behaviour in a realistic case, **low** = needs hostile/unusual input.

## Files reviewed

| file | commits | result |
|---|---|---|
| `core/llm.py` | 6f14497 (T-124, orq) | 2 findings (#2, #3); thread-safety with the T-114 pool OK (dict ops under the GIL, a race on `_agotado` only re-checks a model); cache is read BEFORE the key/quota check (OK, the demo bundle works with no key) |
| `backend/main.py` | 023d66a (T-099), earlier | nothing new tonight after 21:30; upload/err paths OK (`_compute` never raises, `_Uploads` deletes on exit, async job deletes in `finally`); 1 hardening note (#5) |
| `nivel5/postproceso.py`, `nivel5/cache_demo.py` (n3data), `nivel5/api.py` (parts not by n3) | T-108, T-128, T-129, T-131 | 1 finding (#1, shared with n3's own file); `cache_demo.record()` patches `core.llm` globals but only runs as a CLI (never inside the server) — OK |
| `nivel3/profundidad_xr.py` (read-only, tof) | T-063, T-081, T-082 | crash paths are caught by `backend._truedepth_fn` (never a 500); 1 hardening note (#4) |
| `eval/corregir.py` | f8408cb (T-136), 9314d91, 6065ac8 | nothing found (N5 "not fully analysed" summary is right per D-037) |
| `eval/smoke.py`, `scripts/smoke.ps1/.sh`, `scripts/demo.ps1` | 838e485 (T-140), db8c989 (T-105) | nothing found: smoke uses only `sergi.mp4` from the bundle and local N2; demo.ps1 sets the CWD to the repo root (which hides #1) |

## Findings

### #1 · medium · Level 5 frames are written relative to the current directory — task T-145 (n3 / n3data)
- `nivel5/api.py:36` `DIR_FRAMES = Path("data/cache/nivel5")` and `nivel5/postproceso.py:20`
  `FRAMES_DIR = Path("data/cache/nivel5")` are **relative to the process CWD**, while the backend serves
  `/frames` from the absolute `ROOT/data/cache/nivel5` (`backend/main.py:372`) and the demo bundle imports frames
  into the absolute `ROOT/data/cache/nivel5` (`nivel5/cache_demo.py:34`).
- Effect when the server (or `eval.corregir`) is started from any other folder: (a) the damage pictures are saved
  in `<cwd>/data/cache/nivel5/...` → the app gets 404 on every `frame` (no damage photos in the sheet/report);
  (b) the imported bundle frames are not found → frames are re-sampled, and if the JPEG bytes differ the cached
  answers miss → cold LLM calls (quota) instead of the ~10 s cached answer.
- Repro: `cd backend && set PYTHONPATH=.. && py -m uvicorn main:app` (or `cd eval && py -m ...`) then POST a video
  to `/api/n5`; the `frame` URLs 404 and `data/cache/nivel5` under the repo root gets nothing.
- Hidden tonight because `scripts/demo.ps1` does `Set-Location $Root`.
- Fix: `Path(__file__).resolve().parents[1] / "data" / "cache" / "nivel5"` in both files.

### #2 · medium · `files.get` while Gemini processes a video escapes the retry/fallback logic — task T-146 (orq)
- `core/llm.py` `_gemini()`: the polling loop `archivo = cliente.files.get(name=archivo.name)` is **not** wrapped
  in `_con_reintentos` nor converted to `LLMError`. A transient 5xx/429 there raises the raw SDK exception, which
  `pedir_texto()` does not catch (it only catches `LLMCuotaAgotada` / `LLMError`), so: no retry, **no fallback
  to the reserve model**, and `_cuota_larga()` never marks a per-day quota on that path.
- Repro (no network needed): monkeypatch the client so `files.upload` returns an object with `state.name ==
  "PROCESSING"` and `files.get` raises `Exception("503 UNAVAILABLE")` → `pedir_texto(..., video=...)` raises the
  raw exception instead of trying `gemini-3.1-flash-lite`.
- Impact: callers catch `Exception` (N5 never 500s), but the N5 whole-video pass (plate, walk-around) is lost
  instead of retried on the reserve model.
- Fix: `archivo = _con_reintentos(lambda: cliente.files.get(name=archivo.name))`.

### #3 · low · uploaded videos are never deleted from the Gemini Files API — task T-147 (orq)
- `core/llm.py` `_gemini()` uploads the video (`cliente.files.upload`) and never calls `cliente.files.delete`.
  Customer videos (with the number plate) stay on Google's side up to the 48 h expiry; each model attempt also
  re-uploads the same video. D-011 allows sending Rodi's data, but keeping customers' videos there is "data out
  without need" for a real workshop.
- Fix: `try: … finally: cliente.files.delete(name=archivo.name)` (ignore errors).

### #4 · low (hostile input only) · scan decompression has no size limit — no task (note for tof)
- `nivel3/profundidad_xr.py:53-58`: `zlib.decompress(raw)` / `gzip.open(...).read` of an uploaded `.json.zz`/`.gz`
  (up to `MAX_MB` = 200 MB) has no output limit; a crafted file can expand to GBs → `MemoryError` (caught → null
  depths) or the OS kills the single demo uvicorn worker. Not reachable with the real tof-ios files.
- Hardening: `zlib.decompressobj(-15).decompress(raw, 500 * 2**20)` and refuse if `unconsumed_tail` is not empty.

### #5 · low (hostile input only) · upload size checked after writing — no task (note for n12/app)
- `backend/main.py:164-167` writes the whole upload to disk before checking `MAX_MB`, and `/api/n3`
  `capturas_xr` is read whole into memory (`main.py:305`). Only matters with hostile uploads; the demo is local.

## Summary
3 real bugs with a task each (T-145 Level 5 frames path → n3/n3data, T-146 and T-147 → orq for `core/llm.py`),
2 hardening notes without a task. Nothing found that can break the scripted demo (`demo.ps1` + bundle) as it is.
