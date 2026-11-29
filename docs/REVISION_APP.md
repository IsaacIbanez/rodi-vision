# Read-only review of the app's reception flow (T-152, n3data, 2026-11-29 ~01:45)

Scope: `app/src/` — App.tsx, api.ts, sesion.ts, fondoN5.ts, grabadora.tsx, salida.tsx, ficha.tsx, enlace.ts
(capturaN3/medidaN3/visorTof only skimmed). Nothing changed in `app/`. Severity = impact on a live reception on a
phone over the tunnel.

## Findings (real bugs → one board task each)
| # | Sev. | Where | What breaks | How to reproduce on a phone |
|---|---|---|---|---|
| 1 | **high** | `App.tsx:131-146` (`lanzarFlanco`, `lanzarBanda`) + `nueva()` `:152-157` | Tyre reads are fire-and-forget promises with no cancellation: after **"Nova recepció"/reset** a late `/api/n2` or `/api/n3` answer of the previous car is written into the new car's wheel (`cambiar(pos, …)`). Level 5 has `olvidarN5` for exactly this; the tyres do not. | Take DI sidewall + tread photos, tap reset while "llegint…" is shown, start a new reception: DI fills with the old car's size/depth. |
| 2 | medium | same lines | **Retake race**: retaking the sidewall/tread of a wheel while the first answer is pending → whichever answer arrives LAST wins, which can be the old photo (e.g. local OCR of the far photo arrives after the close-up's). No per-wheel request token. | Take a far sidewall photo, immediately retake it close; on a slow server the first answer can land second. |
| 3 | medium (high on Nil's laptop) | `api.ts:16,123,145,186` | **Timeouts vs. the server queue**: the app waits 90 s for N2/N3 and 240 s for N5, synchronously. Since T-144 the backend runs heavy jobs **one at a time**; on a slow server (Nil's laptop: ~65 s per local sidewall read) the 3rd-4th photo of a reception waits > 90 s → "error de xarxa" although the server is fine. Through the Cloudflare quick tunnel, responses slower than ~100 s are also cut (524). The backend already supports `asincrono=1` + `GET /api/trabajo/{id}` (D-017) but the app never uses it. | Run the demo server on a slow laptop, shoot 4 sidewalls quickly: the last ones fail with a network error. |
| 4 | low | `salida.tsx:26-45` | Exit comparison is computed **once** when "Comparar" is pressed; if the exit video was still analysing ("continue without waiting"), the verdict stays "sense veredicte" and is never recomputed when the analysis arrives. | Exit flow: record, press Comparar before the ~45 s analysis ends. |

## Checked, nothing to fix (or by design)
- **Reload / back / tab killed by the camera:** the reception is persisted in sessionStorage (`sesion.ts`) and restored; wheels whose request was in flight are reset so the photo is retaken (`restaurarNeums`) — correct. Only the Level 5 job lives in memory (`fondoN5.ts`), so a reload during the 45 s wait drops it silently (the 360° screen just shows no "searching" state) — low, the user can re-record; noted, no task.
- **Back button:** history entries per screen (`App.tsx:100-122`) — fine.
- **Polling leaks:** there is no polling (N5 is one long request); `useSegundos` and the 500 ms clock clear their intervals — fine.
- **Double taps:** a second tap on a photo button opens the camera again and starts a second request → covered by #2.
- **New answers of tonight:** `estado: null` (T-141) → `n?.estado &&` guards in the report; `analisis` ≠ completo (D-037) → handled in `fondoN5`, `PasoVideo`, `PasoInforme`, `salida` ("sense veredicte"); `repetir` (T-150/T-151) → `AvisosRepetir`; `estimacion_ia_mm` (T-127) is simply not shown (allowed: "show greyed or ignore"); `modelo3d` (T-156) not used yet (T-157).
- **QR / link (`enlace.ts`):** the report travels in the URL hash, photos stripped. Measured with jordi's 16 damages + a full report with long Face ID warnings: 1.4 KB of URL, well under the QR limit (~2.9 KB at level L). Offline the link still opens IF the page is cached; it is tied to the tunnel's origin, so links die when the quick tunnel URL changes (known limit of a free tunnel).
- **Large videos:** the 90 MB cap is checked before upload (`PasoVideo`) and the in-app recorder is 720p ~2.5 Mbit/s (≈ 10 MB / 30 s). There is no upload progress (fetch cannot report it); the "buscant… N s" counter includes the upload — acceptable.
