# tof

- **Actualizado:** 2026-11-29 08:51
- **Latido:** 2026-11-29 08:51 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** **T-209** (integrated iPhone app, D-050): BUILT AND CHECKED, not named for install yet — run
  46238460724 green (65/65 checks, 12 simulator screenshots, in-app round trip against a stand-in server: the page
  in the web view opens the scan, the scan uploads a well-formed file, the page gets it back). The reception web
  flow runs inside the app, the scan opens over it and closes back to the same page; server address asked on
  first start / shake / rodidepth://servidor?url=; Safari links still work. NOT checked: the real web app inside
  the web view on a phone. **RodiDepth 3** (run 46236243281, HUMANOS T33) is the candidate Isaac installs first.
  **T-182**: A+B done (error budget, D-051 sentence); optional `relieve` field published (64x96 height map of
  the scanned tread + groove rows, for the 3D view of T-208). "Scan again" path published (`repetir` +
  `repetir_motivo`; 0 refusals on the 10 real scans). Near-vs-far scan experiment written as HUMANOS T35
  (settings travel in the page URL `?rodidepth=...`, no install).
- **Siguiente:** measure Isaac's scans the moment they arrive (views independent? repeat within 0.2? refusals?)
  and tell orq what to scan next; T-182 C-E server side (width-dependent gain leave-one-tyre-out, "scan again"
  path, known-step check, docs/DEMO.md); name the second install candidate after the first install's feedback;
  daylight Xsara lap when HUMANOS T34 lands (T-197 released until then); T-198 last.
- **Bloqueado por:** nothing. The mean-error target of T-182 needs per-groove caliper truth (HUMANOS T31 b).
- **Necesito de alguien:** Isaac — install RodiDepth 3 and run the 5-line script (HUMANOS T33); daylight lap
  (T34); caliper per groove (T31 b). app — rebuild the web (app/src/api.ts), pull + restart the demo servers,
  copy uploaded scans to data/propio/nivel3/tof/demo/.
- **Ofrezco / ya está listo:** `relieve` in the Level 3 answer (shape sent to orq and app). RodiDepth link
  parameters (tof-ios/README.md; `RODIDEPTH_AJUSTES` in app/src/api.ts). Level 5: `detectar`, `comparar`,
  `nivel5/protocolo/puntuar_propio.py`, demo cache bundle. Level 2: `leer_flanco` second passes. Level 3 Face ID:
  `medir_archivo` (+ `vistas`, `incertidumbre_mm`, `relieve`), `combinar_medidas`, `--scans`, `--twi`.
