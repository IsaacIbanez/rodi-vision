# Delivery checklist (T-118) — HackEPS 2026, Rodi challenge

Delivery: **2026-11-29 11:00** — this private repo + `README.md`. Audit run on 2026-11-28 ~23:00 by `n12` on Isaac's
laptop (Windows 11, Python 3.14.3, Node 20+), commit `258f6e7`. Re-run the checks below on the final `main`
(T-120 does the grader dry run again at ~09:00).

## What is delivered
| Item | Where | How to verify |
|---|---|---|
| Levels 1-5 (`nivelX/api.py`, one public function each) | `nivel1/` … `nivel5/` | `pytest` (fast suite) and `python -m eval.corregir --nivel N …` |
| Backend (API + serves the built app) | `backend/main.py` | `GET /api/salud` → 5 levels `"real"` |
| Mobile web app (reception flow) | `app/` | `scripts\demo.ps1` → phone URL |
| Grading script | `eval/corregir.py`, `eval/README.md` | one command per level (below) |
| Docs | `README.md`, `docs/DEMO.md`, `docs/LOCAL.md`, `docs/ROBUSTEZ.md`, `docs/CONTRATOS.md`, `docs/DECISIONS.md` | — |
| Rodi's data + ours (private repo, D-011) | `data/rodi/`, `data/propio/` | — |
| Experimental depth-capture apps (D-035) | `tof-ios/` (built by GitHub Actions), `tof-android/` | not needed to run levels 1-5 |

## 1. Secrets in the whole git history — ✅ clean
- Scanned every added line of all **1280 commits on all branches** (`git log --all -p`) for: Google `AIza…` keys,
  `sk-ant-…` / `sk-…` keys, GitHub tokens (`ghp_…`), Cloudflare tunnel tokens, private keys, AWS keys, and
  `GEMINI_API_KEY=` / `ANTHROPIC_API_KEY=` / `GOOGLE_API_KEY=` / `*SECRET*=` / `*PASSWORD=` / `APPLE_ID=` with a value.
- Result: **0 hits** (the only match is the pattern text inside the T-118 task itself). `.env` was never committed;
  only `.env.example` files, without values. Nothing to rotate. Result sent to `orq`.
- How to re-check: the scan prints only pattern + file + commit, never a value (script in the T-118 notes of `n12`).

## 2. Size and hygiene — ✅ (with `.gitignore` tightened)
- No tracked file > 20 MB in `HEAD`; no blob > 40 MB anywhere in history; packed repo **96 MB**. Biggest files are
  Rodi's videos in `data/rodi/nivel5/` (≤ 16 MB each).
- No `node_modules/`, `app/dist/`, `__pycache__/`, `data/cache/`, `data/subidas/` or `.pyc` tracked
  (`git ls-files -ci --exclude-standard` is empty).
- `.gitignore` now also ignores `.pytest_cache/`, `*.log` (e.g. `data/cache/demo/*.log` of `demo.ps1`),
  `Thumbs.db`, `.claude/scheduled_tasks.lock` and the capture apps' build output (`build/`, `*.ipa`,
  `*.xcodeproj/`, `xcuserdata/`, `DerivedData/`, `Payload/`). No tracked file became ignored.
- Kept on purpose: `tof-android/tofcap.apk` (20 KB debug build, so the capture app can be installed without a
  toolchain) and the challenge PDF in `docs/`.

## 3. `.env.example` — ⏳ complete list ready, file not yet updated
Every environment variable the code reads (found with `git grep` over `*.py *.ts *.tsx *.ps1 *.sh`):

| Variable | Default | What |
|---|---|---|
| `GEMINI_API_KEY` (alias `GOOGLE_API_KEY`) | empty | Gemini; without it N5 returns no damages + warning, N2 uses local OCR only |
| `ANTHROPIC_API_KEY` | empty | optional second reading |
| `GEMINI_MODEL` / `GEMINI_RESERVA` | `gemini-3.5-flash-lite` / `gemini-3.1-flash-lite,gemini-3.6-flash` | main model / fallbacks |
| `ANTHROPIC_MODEL` | `claude-sonnet-5-5` | — |
| `RODI_LLM_CACHE` / `RODI_LLM_REINTENTOS` | `1` / `4` | disk cache of LLM answers / retries |
| `RODI_BLOQUEAR_DATOS_RODI` | `0` | `1` = never send `data/rodi/` files to an external API |
| `RODI_HILOS` | `4` | backend worker threads for async jobs |
| `RODI_OCR` | first available | `rapid` / `easy` / `tesseract` |
| `RODI_MODELO_BARATO`, `RODI_N2_TOPE_LLM_S`, `RODI_N2_CONFIRM` | flash-lite, `20`, `0` | N2 cloud fallback |
| `RODI_N3_METODO`, `RODI_N3_COMBO`, `RODI_N3_PLANTILLA`, `RODI_N3_SIN_LLM`, `RODI_N3_MAX_MM`, `RODI_N3_GROSOR_MM`, `RODI_N3_K_RASANTE`, `RODI_N3_CSV` | `auto`, `moneda,rasante,llm`, `1`, `0`, `9.0`, `0`, `1.0`, empty | N3 tuning |
| `RODI_N4_LLM`, `RODI_N4_LLM_TIMEOUT`, `RODI_N4_MODELO` | `0`, `2`, flash-lite | N4 LLM wording (opt-in) |
| `RODI_N5_MODO`, `RODI_N5_SIN_VERIFICAR` | `frames`, `0` | N5 analysis mode / second look |
| `RODI_LENTOS` | `0` | `1` = plain `pytest` also runs the heavy tests |
| `VITE_API_URL`, `VITE_BACKEND`, `VITE_MOCK` | empty, `http://localhost:8000`, empty | web app build/dev |

**Open:** the Claude Code permissions on Isaac's laptop block reading/editing `.env*` files, so `n12` could not
compare or rewrite `.env.example`. A complete commented version (keys empty, every optional variable commented
out with its default) is ready; Isaac either allows the edit or copies it in.

## 4. README services vs code — 🟡 two gaps sent to `app` (README owner)
External services the code can call, checked against "Services we use":
- ✅ **Google Gemini API** (`core/llm.py`, the only AI access point) — listed. **Gap:** N3 also calls it when a
  key is present (`RODI_N3_COMBO` includes `llm`; `nivel3/testigo.py` falls back to Gemini to find the indicator
  lines; off with `RODI_N3_SIN_LLM=1`). README lists only N2/N4/N5.
- ✅ **Anthropic Claude API** — listed (optional).
- ✅ **RapidOCR** "local, no network" — correct: its ONNX models ship inside the wheel (no download at runtime).
- ✅ **Cloudflare Tunnel** (`cloudflared` / `npx cloudflared`) — listed.
- **Gap:** **GitHub Actions** (macOS runner) builds the iOS capture app (`.github/workflows/tof-ios.yml`), and
  `tof-ios/` / `tof-android/` are not in the README layout.
- Nothing listed that the code no longer uses (no WebXR/ARCore service claimed in "Services we use").

## 5. Fresh clone following only the README — 🟡 works, one install trap
Clone of `origin/main` into an empty temp folder, then exactly the README commands:

| Step | Result |
|---|---|
| `git clone` | ✅ 13 s |
| `python -m venv .venv` + activate | ✅ 12 s |
| `pip install -r requirements.txt` | ❌ in a **long folder path**: `OSError … No such file or directory … anthropic\types\beta\organization\claude_code\managed_settings\…_param.py` + pip hint "Windows Long Path support". pip stops, so the packages after it (RapidOCR) are missing. In a short folder: ✅ pip OK (that file path is ~200 chars there; a deep folder pushes it past Windows' 260). |
| `cp .env.example .env` (no key) | ✅ |
| `cd app && npm ci && npm run build` | ✅ 9 s |
| `pytest` | ✅ **375 passed, 13 deselected in 47 s**, peak RAM 485 MB (note: the fast suite passes even with RapidOCR missing, because N2 OCR is mocked in tests) |
| `scripts\demo.ps1 -NoTunnel` | ✅ `/api/salud` → 5 levels `"real"`, `"gemini": false`; `/` → 200 |
| Level 1 `corregir` (eval/README example) | ✅ 3 elements, 0 errors |
| Level 2 | ✅ runs, 0 errors — but without RapidOCR (failed install) it reads nothing: "OCR local falló (ImportError)". **Even with pip OK it still fails**: `ImportError: onnxruntime is not installed` — on Python ≥ 3.13 `requirements.txt` installs `rapidocr>=3.0`, which does NOT pull `onnxruntime` (the older `rapidocr_onnxruntime` did). After `pip install onnxruntime`: ✅ 185/60 R18, DOT 47/2025, `motor_usado: local`, 3 s. Our laptops had onnxruntime installed by hand, so nobody saw it. |
| Level 3 | ✅ 3 elements, 0 errors, 0.9 s/element |
| Level 4 | ✅ 1 element, 0 errors |
| Level 5 (no key) | ✅ no crash: `{"danos": [], "avisos": ["No se pudo analizar el vídeo (LLMNoDisponible)…"]}`. With a key: ~34 s/video (T-106) |

## Open issues (owner)
0. **BLOCKER for N2 on a fresh install (Python ≥ 3.13):** add `onnxruntime>=1.18; python_version >= "3.13"` to
   `requirements.txt` (fix verified above). Task created for it; `n12` does it as soon as it is free.
1. **pip on Windows long paths** (README/requirements → `app`/`orq`): `anthropic` (optional) has very deep file
   paths. Fix options: clone into a short folder (e.g. `C:\rodi`), enable Windows long paths, or move `anthropic`
   to an optional requirements file. Add one line to README "Install".
2. `.env.example` update (Isaac allows `n12` to edit `.env*`, or copies the prepared file).
3. README: add N3 to the Gemini bullet, add `tof-ios/`, `tof-android/` and GitHub Actions (`app`).
4. Suggestion: a smoke test that fails if no local OCR engine can actually run, so a broken install is visible
   in `pytest` (today the fast suite passes with OCR broken: 375 passed in the fresh clone).
