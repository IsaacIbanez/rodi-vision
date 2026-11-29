# nivel2/

- **Owner / affinity:** `n12` (local OCR: `n3`). Board rule (D-018): edit only the paths of your task.
- **What lives here:** reading the tyre sidewall from a photo. Local-first (D-032): the local OCR
  (`ocr_local.py`, RapidOCR 3.x on CPU) first; the cloud vision LLM (Gemini Flash-Lite) only as a capped fallback
  (`RODI_N2_TOPE_LLM_S`, 20 s); every read is validated by the level-1 parser.
- **Contract:** `nivel2.api.leer_flanco(ruta_imagen, motor="auto") -> dict` (engines `local | barato | auto |
  completo`; extra keys `motor_usado`, `coste_estimado_eur`, `tiempo_s`, `acuerdo`, `dot_completo`, `dot_fecha`).
- **Files:** `api.py` (engines + vote) · `preproceso.py` (crop, CLAHE, polar unwrap) · `ocr_local.py` +
  `postproceso.py` (n3) · `evaluar.py` (accuracy per field/engine, `--validar` for labels) · `sintetico.py`
  (synthetic bench) · `aumentar.py` (n3, augmentation).
- **Second passes (T-185):** with the cloud model in use, what the normal reads do not settle is read again on
  full-resolution tiles, one extra call each: the DOT date on the unwrapped sidewall (`preproceso.teselas_dot`,
  `api._dot_read`) and the size / load+speed on pieces of the whole photo (`preproceso.teselas_foto`,
  `api._tile_read`). `RODI_N2_DOT=0` switches both off. Extra keys: `pase_dot`, `pase_teselas`, `dot_motivo`.
- **Numbers:** `docs/ROBUSTEZ.md` → 14 real whole-wheel photos: default `auto` 77/80 (96 %) with the second passes
  (65/80 without), offline 52/80 (65 %).
