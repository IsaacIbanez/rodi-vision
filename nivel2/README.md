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
- **Numbers:** `docs/IDEAS.md` → Nivel 2 (14 real photos: auto 84 %, cheap 82 %, local 52 %, DOT included).
