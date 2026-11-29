# Delivery checklist (T-118, refreshed in T-204) — HackEPS 2026, Rodi challenge

Delivery: **2026-11-29 11:00** — this private repo + `README.md`. Audit run on 2026-11-28 ~23:00 by `n12` on Isaac's
laptop (Windows 11, Python 3.14.3, Node 20+), commit `258f6e7`. Re-run the checks below on the final `main`
(T-120 does the grader dry run again at ~09:00).

## Final checklist — 10:30 (T-204; owners proposed by n12, orq confirms)
What the challenge asks (`docs/RETO.md` "Entregables"): repo + README (how to run, which services/AI APIs),
grading script (images in → one JSON per element), a mobile prototype that really works, live demo 5-10 min + 3 min
of questions with backup video/screenshots.

| # | Step | Who | Check |
|---|---|---|---|
| 1 | Last fixes merged; nobody pushes code after 10:30 (docs only) | orq → todos | `git log origin/main -1` = the commit written in step 6 |
| 2 | `.env.example` lists every variable (HUMANOS T28: prepared file in n12's scratchpad) | Isaac | `git log -1 -- .env.example` is from today |
| 3 | Fresh clone + README install + `pytest` + offline grading of the 5 levels on the final `main` | n12 (T-120 run 2 / T-204) | table "Re-audit after the freeze" below, all ✅ |
| 4 | Secret scan + big-file check on the final `main` (commands below) | n12 | 0 hits, no file > 50 MB |
| 5 | Demo server on Didac's laptop restarted on the final `main`, phone URL opens, one whole car through the tunnel | app + Didac | `docs/DEMO.md` timings; `/api/salud` → 5 levels `"real"` |
| 6 | Write the delivered commit hash here and in the Devpost text | orq | — |
| 7 | Access for the jury: the repo stays **private** (D-011, D-045) — add the jury/organiser GitHub accounts as read-only collaborators, or hand in a copy **without `data/rodi/`** | Isaac | the jury can open the README |
| 8 | Paste `docs/DEVPOST.md` into the submission form (title, tagline, sections, team, "proprietary, all rights reserved") | Isaac | numbers = deck = README |
| 9 | Backup for the demo: deck `docs/presentacion/index.html` opens offline; screenshots `docs/img/`; N5 demo cache bundle (works with no key) | Nil + n12 | open the deck on the presenting laptop |
| 10 | Pitch rehearsal with `docs/PITCH.md` (3 min) + demo script `docs/DEMO.md` | humans | — |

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
| *added since T-118 (T-204 re-audit):* `RODI_PESADOS`, `RODI_MAX_MODELOS3D` | `1`, `40` | backend: heavy jobs at once, 3D sheets kept in memory |
| `RODI_N2_PARALELO`, `RODI_N2_GRACIA_S`, `RODI_N2_DOT`, `RODI_N2_LADO_LLM`, `RODI_N2_LADO_RECORTE` | `1`, `3`, `1`, `4000`, `4000` | N2 parallel reads (T-194), DOT second pass (T-185), full-res crop (T-181) |
| `RODI_N5_HILOS`, `RODI_N5_LOTE`, `RODI_N5_PLAZO_S`, `RODI_N5_MEJORA` | `4`, `6`, `90`, `0` | N5 parallel calls, frames per call, frame-pass time cap, dark-frame enhancement |
| `RODI_SFM_SOLAPE`, `RODI_VGGT_CKPT` | `12`, empty | offline 3D reconstruction only (`nivel5/modelo3d/reconstruccion/`) |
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
0. ✅ FIXED (T-121): N2 on a fresh install (Python ≥ 3.13) — `requirements.txt` now has
   `onnxruntime>=1.18; python_version >= "3.13"`; fresh clone + `pip install -r` → N2 local read OK and full
   `pytest` 376 passed in 57 s. New `nivel2/test_ocr_instalado.py` fails if the local OCR cannot run.
1. **pip on Windows long paths** (README/requirements → `app`/`orq`): `anthropic` (optional) has very deep file
   paths. Fix options: clone into a short folder (e.g. `C:\rodi`), enable Windows long paths, or move `anthropic`
   to an optional requirements file. Add one line to README "Install".
2. `.env.example` update (Isaac allows `n12` to edit `.env*`, or copies the prepared file).
3. README: add N3 to the Gemini bullet, add `tof-ios/`, `tof-android/` and GitHub Actions (`app`).
4. ✅ Done in T-121 (`nivel2/test_ocr_instalado.py`).

## Re-audit after the freeze (T-204, n12, 2026-11-29 07:40-07:58, Isaac's laptop, Python 3.14.3)
Commits checked: everything since the T-118 audit (`258f6e7`), ~1050 commits; fresh clone at `07a26a8`.

| Check | Result |
|---|---|
| Secret scan of every added line since T-118 (same patterns as §1, all branches) | ✅ 0 hits |
| Biggest blob in the whole history | ✅ 19.8 MB (`data/propio/nivel5/xsara_entrada.mp4`); nothing > 20 MB; packed repo 257 MB (was 96 MB: new videos, depth scans, 3D assets) |
| Tracked files that `.gitignore` ignores | ✅ none |
| `.env.example` vs variables the code reads | 🟡 14 new variables since T-118 (table in §3); the file itself still needs Isaac (HUMANOS T28) |
| README "Services we use" vs code | ✅ the T-118 gaps are fixed (N3 in the Gemini bullet, GitHub Actions + RodiDepth, VGGT, three.js, CC0 meshes) |
| Fresh clone (short folder) → `venv` → `pip install -r requirements.txt` | ✅ 13 s + 144 s |
| `npm ci && npm run build` | ✅ 14 s |
| `pytest` (fast suite) | ✅ after T-207 (fresh clone `3fb58a9`, 08:20): **743 passed, 0 failed** in 330 s, peak RAM 680 MB. First run (`07a26a8`): 🟡 **738 passed, 4 failed** in 172 s: 3 × `nivel5/proyeccion/test_proyeccion.py` → `ModuleNotFoundError: scipy` (not in `requirements.txt`; only the offline 3D projection tool uses it, the backend does not import it) → board task T-207; 1 × `core/test_llm.py::test_cache_evita_segunda_llamada` because this run exported `RODI_LLM_CACHE=0` (test environment, not a bug) |
| `scripts\demo.ps1 -NoTunnel` | ✅ `/api/salud` → 5 levels `"real"`, `"gemini": false`; `/` → 200 |
| Offline grading, no key (`eval.corregir`, inputs of `eval/DRY_RUN.md`) | ✅ N1 17/17 valid · N2 14/14 valid, **52/80 (65 %)**, 4/14 perfect, 9.1 s/photo · N3 11/11 + 2/2 · N4 1/1 (DI cambiar · DD correcto · TI ilegal · TD planificar) · N5 5/5 valid, `no_disponible (sin_clave)` + D-037 warning. 0 errors. |
| N2 with the cheap model (n12's clone, `7a3bbdb`, cold cache, one run) | ✅ **75/80 (94 %)**, 10/14 perfect, DOT 7/10, 18.3 s/photo (sent to orq for the deck number) |
