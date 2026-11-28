# nivel4/

- **Affinity:** `app` (D-018: anyone can take a board task that touches this folder).
- **What lives here:** rules engine for the customer report (traffic light, DOT age, axles, groove wear
  pattern, unreliable measurements) and the customer-facing wording (template + optional LLM rewrite).
- **Contract:** `nivel4.api.informe(vehiculo) -> dict` (docs/CONTRATOS.md → "Nivel 4"). Public names and
  JSON keys stay in Spanish until "contract v3" (D-028 phase 2).
- **User-facing texts** (`TXT`) stay in Spanish/Catalan (D-028).
- **Local first (D-032):** `resumen_cliente` comes from the local templates; LLM wording only with
  `RODI_N4_LLM=1` (+ `GEMINI_API_KEY`). The answer says which one: `redaccion` = `plantilla` | `llm`.
- **Tests:** `python -m pytest nivel4`
