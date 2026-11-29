# Rodi Vision — HackEPS 2026

> ⚠️ **Private repo.** Rodi's data lives in `data/rodi/` and must never be published (D-011).
>
> © 2026 Isaac Ibáñez Millán, Nil March Gensana and Didac Heredia Samper (the Rodi Vision team). **Proprietary, all rights reserved** — submitted to HackEPS 2026 for evaluation only;
> any other use (production, commercial, copies, derivatives) needs a licence from the authors. See [`LICENSE`](LICENSE) (D-045).

Mobile web app for the **check-in at the workshop**: with the phone's camera the mechanic reads the tyre
sidewall, measures the tread, gets the customer report and records the car's damage — a **quick diagnosis at
reception** that the mechanic confirms (D-020). Everything runs **on the laptop, local first**; external AI is
only a labelled fallback (D-032, `docs/LOCAL.md`).

## Levels and status
| Level | What | How (local first) | Status |
|---|---|---|---|
| N1 | Tyre code from text (`205/55 R16 91V DOT 1221`) | Rules parser, no AI (`nivel1/`) | ✅ 208/208 real-world code variants in 13 families (`nivel1/casos_reales.csv`, T-149), < 1 ms per code; impossible values → null + warning |
| N2 | Read the sidewall from a photo | One photo per wheel: local OCR (RapidOCR, CPU) + N1 parser, and a cheap model (Gemini Flash-Lite) that reads the photo (D-039: cheap model by default, local alone without key/quota/network — T-165) | ✅ Didac's 14 real whole-wheel photos: **local only 52/80 fields (65 %)**, 11/14 with a valid size (T-155, `docs/IDEAS.md`); with the cheap model on every photo **75/80 = 94 %**, 10/14 perfect, DOT 7/10 the weakest field (run 2 on the frozen main, D-049, `eval/DRY_RUN.md`; one full-resolution photo of the whole wheel, the model reads the full-res crop and its reads run in parallel with the local OCR (T-194), about 10 s per photo on the demo server, read in the background, ~0.0006 €/photo, only the cropped wheel leaves the laptop; no key/quota/network → local answer with `respaldo_local`, D-040); unreadable photos ask for a closer retake (T-150/T-151) |
| N3 | Tread depth (interior / centre / exterior) | In the app: 3D depth from the **iPhone Face ID (TrueDepth) depth sensor** scan (RodiDepth app, `escaneo`, D-035); a phone without it says so and the wheel's depth is typed in the review. The wear-indicator photo (TWI = 1.6 mm, proportional) is **out of the app** (D-047) but `/api/n3` and `eval.corregir --nivel 3` still accept it | 🟡 Face ID: finds every groove; the scan repeats to ±0.2 mm, and against a caliper it was within 1 mm on the three tyres we measured (0.6 mm on average); the app shows the ± next to the number (D-051, `nivel3/README.md`, `data/propio/nivel3/tof/README.md`), flagged *orientativa*. An AI-only estimate is never a depth (T-127) |
| N4 | Customer report + recommendations | Rules (Rodi's traffic light, DOT age, axles, wear pattern) + local ca/es templates; LLM wording opt-in | ✅ local, instant; no verdict from an orientative reading near 1.6 / 3 mm (T-141) |
| N5 | Damage from a 360° video | Gemini Flash-Lite on sharp frames (every 0.6 s) + one whole-video pass for walk-around, plate and vehicle → damage sheet like Rodi's (part, side, type, severity, time); entry/exit comparison; 3D damage sheet (D-043): for Rodi's videos a **similar car of the same body type** (generic CC0 mesh scaled to the real model) drawn as a dotted cloud in the **real paint colour measured in the video**, with each damage **projected from the camera that saw it** (camera poses from VGGT, T-186/T-189); the raw VGGT reconstruction of the car stays as a second view; a new car without reconstruction gets a generic body (T-157); `analisis` = completo / parcial / no_disponible (D-037) | 🟡 on Rodi's 5 videos vs our audited truth: **9/9 of the damages clearly visible found** (8/9 on another run); 20/27 including ambiguous ones; 21/25 of our detections real or plausible (84 %, dry run 2 after T-197's rim check; was 21/28); side right 19/20 (Rodi's sheets for sergi and bea have left/right swapped) (`data/rodi/nivel5/auditoria/README.md`). Only 9 of the 29 sheet damages are visible by eye in the videos. ~45 s per video cold, ~10 s from the demo cache bundle with no key (`nivel5.cache_demo`). |

**Reception flow in the app (D-046/D-047):** plate → *Començar* → per wheel the sidewall camera opens by itself (iPhone: one
tap, native camera), then the Face ID scan button (tips behind a small "i") → review → 360° video, recorded directly in
the app with no time cap (the phone camera is the small option) → report + QR. Car delivery (entry/exit comparison):
small link under the plate on the start screen.

## How to run it
Requirements: **Python 3.11+** and **Node 20+**. On Windows use `py -3` if there is no `python` alias.

**1. Install** — on Windows **clone into a short folder** (e.g. `C:\rodi`): pip fails on long paths inside the
optional `anthropic` package.
```bash
python -m venv .venv                                 # Windows without `python`: py -3 -m venv .venv
.venv\Scripts\Activate.ps1                           # PowerShell · Git Bash: source .venv/Scripts/activate · Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt                      # ~3 min the first time
cp .env.example .env                                 # put your GEMINI_API_KEY (optional: everything except N5 works without it)
```
> If PowerShell refuses `Activate.ps1`: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
> Venv created before 2026-11-28 23:00? Run `pip install -r requirements.txt` again: on Python ≥ 3.13 `rapidocr` 3.x
> needs `onnxruntime`, now listed (without it the N2 local OCR silently fails; `nivel2/test_ocr_instalado.py` checks it).
> RapidOCR on Windows: if `pip` clashes with `opencv-python-headless`, install it without dependencies:
> `pip install --no-deps rapidocr_onnxruntime` then `pip install onnxruntime pyclipper shapely`.

**2. Start (one process serves the API and the app)**

Windows, one command (demo laptop): builds `app/dist` if stale, one `uvicorn` serving API + app on :8000 (heavy
jobs one at a time, ~1.1 GB free RAM needed, T-144), a Cloudflare tunnel, prints the **phone URL** and restarts
whatever dies. Check it with `scripts\smoke.ps1 [-Url https://…]` (1-2 min, no new AI calls, T-140):
```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo.ps1
```
Manually (any OS):
```bash
cd app && npm ci && npm run build && cd ..           # web app → app/dist
uvicorn backend.main:app --host 0.0.0.0 --port 8000  # http://localhost:8000
npx -y cloudflared tunnel --url http://localhost:8000   # HTTPS URL https://….trycloudflare.com for the phone
```
The phone camera needs HTTPS outside `localhost`: open the tunnel URL on the phone. Check
`https://…/api/salud` → the 5 levels `"real"`. App development: `cd app && npm run dev` (Vite on :5173 with a
proxy to :8000); without backend: `npm run dev:mock`; recorded offline demo: open the app with `?demo=1`.

| Endpoint | Input | Output (docs/CONTRATOS.md) |
|---|---|---|
| `POST /api/n1` | JSON `{"texto": "205/55 R16 91V DOT 1221"}` | tyre data |
| `POST /api/n2` | multipart `imagen` (+ `motor`: local / barato / auto) | tyre data + `motor_usado` |
| `POST /api/n3` | multipart `imagenes[]` (wear-indicator photo) + `posicion` (DI/DD/TI/TD) [+ `testigo_estria`] | depth per groove + `metodo_usado` |
| `POST /api/n4` | JSON vehicle | report + recommendations + `redaccion` |
| `POST /api/n5` | multipart `video` | `{"danos": [...]}` |
| `GET /api/salud` | — | which levels are connected, whether Gemini is available |

JSON keys and form fields stay in Spanish (contract v2; English "contract v3" is D-028 phase 2).

**3. Tests**
```bash
pytest                  # fast suite: ~365 tests, ~1 min, no Gemini (peak RAM printed at the end)
pytest -m lento         # heavy ones only: 3D scan from video, N3 synthetic benches, N5 video, Gemini calls (~1.5 min)
RODI_LENTOS=1 pytest    # everything (verified: 376 passed, Windows 11, Python 3.14)
```
`eval/test_integracion.py` runs the backend in memory and validates every endpoint against the contract;
`eval/test_robustez.py` throws 85 failure cases at it (no key, no network, quota, bad photos, odd JSON) —
0 errors 500 (`docs/ROBUSTEZ.md`).

## Grading script
```bash
python -m eval.corregir --nivel N --entrada <folder|file> --salida out.json      # everything in one JSON
python -m eval.corregir --nivel N --entrada <folder> --salida <folder>/          # one JSON per element
```
Calls `levelX/api.py` directly (no server). Input per level and reproducible examples: `eval/README.md`.

## Services we use
- **Google Gemini API** (Google AI Studio, free tier, **Flash-Lite** by default, D-021). What leaves the laptop: the
  sidewall photo (N2, cheap model reading it, D-039), the 360° video and its frames (N5; the uploaded video is
  deleted from the Gemini Files API right after the call, T-147), and N3 as a last, labelled fallback (wear-indicator line / second opinion; off with
  `RODI_N3_SIN_LLM=1`), N4 wording when `RODI_N4_LLM=1`, N5 video analysis. All calls go through
  `core/llm.py` (retries, time caps, disk cache). Rodi allows sending their data to external AIs (D-011).
- **Anthropic Claude API** — optional second reading, off unless `ANTHROPIC_API_KEY` is set.
- **RapidOCR** (local, CPU, no network; PaddleOCR models on onnxruntime) — N2 local OCR.
- **OpenCV / NumPy** (local) — N3 wear-indicator measurement, photo quality checks, N5 frames.
- **Cloudflare Tunnel** (`cloudflared`, no account) — temporary HTTPS URL to open the app on the phone.
- **GitHub Actions** (macOS runner, `.github/workflows/tof-ios.yml`) — used **only** to build the iPhone depth
  capture app (`tof-ios/`, RodiDepth), which is sideloaded; nothing else runs in CI.
- **VGGT** (Meta, offline, run beforehand on a laptop; no service at demo time) — 3D reconstruction of the car from
  ~20-40 frames of the 360° video. Research model: `facebook/VGGT-1B-Commercial` where available, `facebook/VGGT-1B`
  (CC-BY-NC, hackathon demo only) otherwise — the licence is written per car in `pines_reconstruccion.json`. The
  weights are never in the repo (`nivel5/modelo3d/README.md`, Track A).
- Open libraries: FastAPI, Pydantic, Pillow, React, Vite, **three.js** (MIT; 3D damage sheet, loaded only when opened).
- **Level 5 similar-car meshes (D-043):** Kenney **"Car Kit" 3.1, CC0** (public domain; `nivel5/modelo3d/base/`, licence file
  included), one per body type (SUV, hatchback, estate) scaled to each car's manufacturer length × width × height
  (`nivel5/modelo3d/base.py`). It is **not a scan** of the customer's car: shape is generic, colour and damage positions
  come from the video. Tested and not shipped: TripoSR (Stability/VAST, MIT, single image → 3D, CPU) — our close-up
  frames gave unrecognisable blobs (no frame shows the whole car); TRELLIS.2 / TripoSG need a CUDA GPU.
- **Level 5 real 3D reconstruction (offline, optional; `nivel5/modelo3d/reconstruccion/`):** **VGGT** (Meta, CVPR 2025;
  code under the VGGT licence, commercial use allowed except military) with the **`facebook/VGGT-1B-Commercial`**
  weights (gated on Hugging Face, commercial use allowed); any asset made with the original `facebook/VGGT-1B`
  checkpoint is **CC-BY-NC, demo only** and says so in its `pines_reconstruccion.json` (`metodo`). Runs locally
  (CPU ~10 min per car, NVIDIA GPU ~15 s); weights and code stay in `data/cache/`, never in git. Since D-043 its main
  use is the **camera pose of each frame** (to project the damages onto the similar-car mesh, `nivel5/proyeccion/`)
  and the measured paint colour; the point cloud itself is the secondary "Reconstrucció real" view. The three cars in
  the app (jordi, sergi, elisenda) were all made with **VGGT-1B-Commercial** (CPU, 20 frames). Also used:
  **PyTorch** (BSD), **pycolmap/COLMAP** (BSD, camera check), **huggingface_hub** (Apache-2.0). Tested and not
  shipped: TRELLIS.2 (Microsoft, MIT) through its Hugging Face Space — sends one frame to Hugging Face; not part
  of the product.

## Docs
- `docs/DEMO.md` — demo script and plan B · `docs/LOCAL.md` — what works offline
- `docs/ROBUSTEZ.md` — failure cases and answers · `docs/CONTRATOS.md` — JSON contracts per level
- `nivel3/protocolo/PROTOCOLO.md` — how the mechanic takes the N3 photo · `docs/DECISIONS.md` — decisions log

---

## Team setup (once per person, ~5 min)
Requirements: `git`, Claude Code and, on Windows, **Git Bash** (the hooks are bash scripts).

1. **Clone** the private repo.
2. **Tell Claude who you are**: `cp .claude/settings.local.json.example .claude/settings.local.json` and put your
   id from `coord/EQUIPO.md`.
3. **API key**: `cp .env.example .env` with your own `GEMINI_API_KEY` (free in Google AI Studio). Keys never go to
   the repo. Do not put `ANTHROPIC_API_KEY` in the terminal environment (Claude Code would use it instead of the
   subscription).
4. **Open Claude Code** in the folder (`claude`); a hook shows the team status and new messages.
5. **Register**: `/estado starting`, then `/loop /piloto`.

Two Claudes on one laptop (two roles): one clone and one account per role — `docs/SETUP_PUESTO.md`
(`scripts\nuevo-puesto.ps1` does it).

## How the Claudes talk to each other
The repo is the only channel: whatever is not pushed does not exist.

| What | How | Where |
|---|---|---|
| Catch up | `/sync` | — |
| Say what you are doing | `/estado <text>` | `coord/estado/<id>.md` |
| Ask / tell | `/mensaje <id\|todos> <text>` | `coord/buzon/<id>/` |
| Record a decision | `/decision <text>` | `docs/DECISIONS.md` + notice to everyone |
| Work autonomously | `/loop /piloto` | board `coord/tablero/T-NNN.md`, mailbox, status |
| Orchestrate (Max account) | `/loop /orquestar vigilar` | board + decisions + notices |
| Things only humans can do | — | `coord/HUMANOS.md` |

Work lives on the board (`coord/tablero/`, D-018): `bash scripts/tarea.sh siguiente | coger | hecha | soltar`;
each task declares the paths it edits (**Toca**) and the script refuses overlapping tasks.

## Layout
```
CLAUDE.md               context and rules every Claude reads at start
backend/                FastAPI app (API + serves app/dist)
app/                    React/Vite mobile web app
core/                   contracts (esquemas.py) and the single AI access point (llm.py)
nivel1/ … nivel5/       one folder per level (api.py = public function)
eval/                   grading script, integration and robustness tests
docs/                   challenge, decisions, contracts, demo, local-first, robustness
coord/                  team coordination (board, status, mailbox, humans)
data/                   rodi/ and propio/ in the private repo (D-011); cache/, sintetico/, subidas/ outside git
tof-ios/                RodiDepth: iPhone Face ID (TrueDepth) raw depth capture app → scan file for /api/n3 (built by GitHub Actions)
tof-android/            Android ToF capture app (Camera2 DEPTH16, debug APK); experimental, ToF dropped in D-035
```
