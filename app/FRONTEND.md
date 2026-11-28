# FRONTEND — map of the app for whoever polishes it

> By `n12` (v2, 2026-11-28 19:30, T-077). v1 (16:30) described a coin-based N3: **coins are gone (D-030)**.
> Owner of `app/`: role `app`. Board rule (D-018): edit only the paths of your task; message the owner
> before changing behaviour. Repo text in English (D-028); **UI text stays ca/es** in `src/i18n.ts`.
> Status: works end to end against the real backend and in mock mode; `npm run build` must stay green.

## Run it in 30 s
```bash
cd app && npm install
npm run dev:mock      # NO backend: simulated answers with the REAL shape of each level (best for design work)
npm run dev           # with the backend on :8000  →  (repo root) uvicorn backend.main:app --port 8000
npm run build         # tsc --noEmit + vite build
```
- Phone: `npx -y cloudflared tunnel --url http://localhost:5173` (camera and WebXR need https).
- `?demo=1` at the end of the URL: full reception offline with **real recorded answers** (`src/demo/`);
  `?demo=0` turns it off. This is plan B for the demo (docs/DEMO.md).
- Mobile web app (max ~560 px): test it in the browser's phone emulator.

## Screens
Receptionist flow (`src/App.tsx`, component `Asistente`, state `paso`):

| # | Step (`paso.k`) | Component | What it does | Level |
|---|---|---|---|---|
| 0 | `inicio` | inline in `Asistente` | plate, start, go to exit check / measure one tyre | — |
| 1-4 | `captura` (DI, DD, TI, TD) | `PasoCaptura` → `CapturaN3` | sidewall photo → N2 in the background; tread: **ToF depth scan**, or as fallback **one side photo of the wear indicator** (TWI = 1.6 mm, the app asks which groove); auto-advance | N2, N3 |
| 5 | `revision` | `PasoRevision` → `TarjetaNeum` / `Editor` | the 4 tyres, ⏳ while processing, manual edit (N1 validates live) | N1 |
| 6 | `video` | `PasoVideo` (+ `Grabadora`) | 360° walk-around → N5 (paused, D-015): editable damage sheet | N5 |
| 7 | `informe` | `PasoInforme` → `VistaInforme` | client report, QR/link, print | N4 |
| — | settings | `PantallaAjustes` | language, N2 engine selector (D-019: engine shown on demand, not by default) | — |
| — | exit mode | `salida.tsx` | second video → compare with the entry sheet | N5 |
| — | measure mode | `medidaN3.tsx` | measure a single tyre (stand demo, D-013) | N3 |
| — | ToF test page | `/escaneo.html` → `escaneo.tsx` + `escaneo/profundidad.ts` | WebXR Depth Sensing on Chrome Android: live depth stats, captures the ToF dataset | N3 |
| — | shared link | `App` → `VistaInforme` | if the URL carries a report (`enlace.ts`), only show it | — |

Header: brand (tap = back to start, D-019), language, **timer** (target < 3 min), reset button.

## Files
| File | Purpose |
|---|---|
| `src/api.ts` | **only** access to the backend + mocks (`VITE_MOCK=1`); per-request timeouts; offline fallback for N1/N4 |
| `src/types.ts` | contract types (`docs/CONTRATOS.md`), incl. optional N2/N5 extras |
| `src/App.tsx` | steps, cards, editor, report; reusable `Foto`, `Avisos`, `MotorInsignia`, `Anotada` |
| `src/capturaN3.tsx` | N3 capture: ToF scan, fallback wear-indicator photo (`EjemploTestigo` illustration) |
| `src/escaneo.tsx`, `src/escaneo/` | ToF / WebXR depth tool and dataset capture (see `src/escaneo/README.md`) |
| `src/ui/` | design system from Claude Design: tokens (`tokens.css`, `rv.css`), `Estructura`, `Icono`, `Semaforo` |
| `src/demo/` | `?demo=1` offline mode with recorded real answers |
| `src/ficha.tsx` | car silhouette with numbered damages (`Coche`) and list (`ListaDanos`), positioned by `pieza` |
| `src/grabadora.tsx` | in-app 360° recording (720p, 2.5 Mbit/s, max 40 s) |
| `src/calidad.ts` | on-phone photo quality check (dark / burnt / blurry → "repeat") |
| `src/reglas.ts` | Rodi's traffic light (illegal < 1.6 · change < 3 · plan ≤ 4 · ok) |
| `src/i18n.ts` | UI text CA (default) / ES via `t('key')`; TS forces both languages to have the same keys |
| `src/sesion.ts` | progress in localStorage (Android reloads the tab when the camera opens) |
| `src/fichas.ts`, `src/salida.tsx` | stored entry sheet and entry/exit comparison |
| `src/enlace.ts` | report compressed into the URL + QR |

## Data the backend ALREADY returns that the UI barely shows (opportunities)
- **N2** (`DatosNeumatico`): `motor_usado` (`local` = laptop, offline, 0 €; D-032 local-first), `tiempo_s`,
  `coste_estimado_eur`, `dot_completo`, `dot_fecha`, `acuerdo` per group (`unanime|mayoria|uno|empate|nada` →
  which field to double-check), `marca_modelo`, `xl`/`runflat`/`ms`.
- **N3** (`Profundidad`): `anotada`/`anotadas` (image of how it was measured), `explicacion`, method used
  (ToF or wear indicator); grooves without a measurement come back `null` with a "repeat" warning.
- **N5** (`RespuestaN5`, D-012; paused): per damage `zona`, `seguridad`, `donde_se_ve`; root `matricula`,
  `vehiculo`, `recorrido`. Rodi's official sheets use **# · Zone · Damage · Confidence · Where it's seen**.

## Known gaps
1. Long waits show little progress: N2 is ~2-7 s per photo (local OCR first, cloud only as capped fallback);
   D-017 says upload and keep going, with ⏳/✅ per step.
2. Warnings arrive as long sentences: give them hierarchy (blocking vs. informative).
3. The webfont comes from Google Fonts: offline at the stand it falls back to the system font.
4. `ListaDanos` does not show zone / confidence / where-seen; the silhouette does not distinguish severity.

## Rules so you don't break anything
- Do not rename **JSON fields** or routes in `api.ts`: they are the contract with the backend.
- Every visible string goes through `t()` in **both** languages.
- The app must keep working if the backend fails (visible errors + manual entry).
- Never say "LiDAR": it is the phone's **ToF depth sensor** (D-031). No coins anywhere (D-030).
- Big buttons and a < 3 min flow: that is what Rodi values in the demo.
- `npm run build` green before every commit (`bash scripts/publicar.sh "app: …" app/...`).

## Demo checklist (run after each change)
- [ ] `dev:mock`: full reception from start to report, in CA and ES, no console errors
- [ ] A "doubtful" sidewall read (the mock returns one every 4) is visible and fixable in `revision`
- [ ] N3: ToF scan path and the wear-indicator fallback both reach the review card with mm or a clear "repeat"
- [ ] 360° walk-around (🧪 sample data in mock): silhouette + list
- [ ] Report: traffic light, recommendations, QR that opens on another phone, print
- [ ] `?demo=1`: whole flow offline
- [ ] With the real backend: `/api/salud` → every level "real"
