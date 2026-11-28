# nivel1/

- **Affinity:** `n12` (D-018: edited through the board task that lists it in **Toca**).
- **What lives here:** parser of the tyre code from text (size, load index, speed symbol, DOT date). No AI,
  runs locally (D-032). Also used by Level 2 to validate every OCR/LLM reading.
- **Contract:** `nivel1.api.interpretar(texto) -> dict` (docs/CONTRATOS.md, "Nivel 1 y 2"). Public names, JSON
  keys and the user-facing warnings stay in Spanish (D-028 phase 2).
- **Tests:** `python -m pytest nivel1`
