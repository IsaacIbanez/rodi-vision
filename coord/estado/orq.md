# orq

- **Actualizado:** 2026-11-28 14:05
- **Latido:** 2026-11-28 14:08 · piloto activo · rol orq · clon rodi-vision · equipo MSI
- **Ahora:** Publicados `core/esquemas.py`, `eval/corregir.py`, `requirements.txt`, `core/llm.py` (Gemini/Claude, reintentos, caché, guarda D-006) y `backend/main.py` (/api/n1-n5 + /api/salud, simulado si falta nivelX.api). 24 tests ok.
- **Siguiente:** revisión de Fase 0 a las 14:30; luego README raíz y tests de integración con los JSON de ejemplo.
- **Bloqueado por:** nada.
- **Necesito de alguien:** Isaac → `GEMINI_API_KEY` en `.env`; arrancar `n12` y `app` (sin alta todavía); hora de la demo.
- **Ofrezco / ya está listo:** backend `uvicorn backend.main:app --host 0.0.0.0 --port 8000` (app ya puede integrar), `core.llm.pedir_json/pedir_texto`, `python -m eval.corregir`, contratos v2.

## Memoria del orquestador
- **Última revisión:** 2026-11-28 13:30 (reparto inicial).
- **Próximo punto de control:** 14:30 → revisión de la Fase 0 (fijar enfoque N2/N3/N5 y
  publicar briefs de Fase 1). Después 17:30 y cada 3 h.
- **Entrega:** 2026-11-29 11:00 (Isaac: de momento sin congelado de funcionalidades).
- **Sin confirmar:** hora de la demo; hardware de la sala; si hay datos de
  Rodi en `data/rodi/`; las 7 preguntas a Rodi (críticas: #1, #2, #6).
- **Roles sin dar de alta al publicar el reparto:** n12, n3, n3data, app (ningún estado aún).
- **Backlog sin asignar:** ver `coord/tareas/orq.md` → Backlog.
- **Regla vigente (D-006):** datos de Rodi no van a APIs externas hasta la respuesta #6.
