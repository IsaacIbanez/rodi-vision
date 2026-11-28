# orq

- **Actualizado:** 2026-11-28 14:05
- **Latido:** 2026-11-28 15:01 · piloto activo · rol orq · clon rodi-vision · equipo MSI
- **Ahora:** Publicados `core/esquemas.py`, `eval/corregir.py`, `requirements.txt`, `core/llm.py` (Gemini/Claude, reintentos, caché, guarda D-006) y `backend/main.py` (/api/n1-n5 + /api/salud, simulado si falta nivelX.api). 24 tests ok.
- **Siguiente:** revisión de Fase 0 a las 14:30; luego README raíz y tests de integración con los JSON de ejemplo.
- **Bloqueado por:** nada.
- **Necesito de alguien:** Isaac → `GEMINI_API_KEY` en `.env`; arrancar `n12` y `app` (sin alta todavía); hora de la demo.
- **Ofrezco / ya está listo:** backend `uvicorn backend.main:app --host 0.0.0.0 --port 8000` (app ya puede integrar), `core.llm.pedir_json/pedir_texto`, `python -m eval.corregir`, contratos v2.

## Memoria del orquestador
- **Última revisión:** 2026-11-28 14:30 (cierre Fase 0, D-009).
- **Próximo punto de control:** 16:00 (¿hay dataset N3? si no, plan B de referencia) · 17:30 revisión.
  publicar briefs de Fase 1). Después 17:30 y cada 3 h.
- **Entrega:** 2026-11-29 11:00 (Isaac: de momento sin congelado de funcionalidades).
- **Sin confirmar:** hora de la demo; hardware de la sala; si hay datos de
  Rodi en `data/rodi/`; las 7 preguntas a Rodi (críticas: #1, #2, #6).
- **Roles sin dar de alta al publicar el reparto:** n12, n3, n3data, app (ningún estado aún).
- **Backlog sin asignar (por rol, en orden; al quedar libre → revisión nueva de su brief):**
  - `n12`: N2 robusto (recorte del flanco, CLAHE, voto de 2 lecturas, ≥ 90 % campos) → N5 base
    `nivel5.api.detectar` con Gemini (vídeo) → deduplicar daños y lado por timestamp → matrícula por OCR.
  - `n3`: con dataset real, elegir método y bajar a ≤ 1,0 mm → ≤ 0,5 mm; combinar métodos por
    confianza; localizar zonas automáticamente; control de calidad → "repite la foto".
  - `n3data`: ≥ 10 neumáticos con rango 2-8 mm, conjunto de validación aparte; plantilla ArUco
    si hay impresora; fotos malas a propósito; PROTOCOLO.md final para el recepcionista.
  - `app`: ficha N5 (silueta + daños) → comparar entrada/salida (extra de Rodi) → pulido de UX
    (< 3 min, cronómetro) → guion DEMO.md + vídeo de reserva.
  - (idea Isaac) N5: modelo 3D del coche desde el vídeo (COLMAP / Gaussian Splatting) + ficha 3D en la app; spike cuando se retome el N5.
  - `orq`: README raíz (ejecución + servicios), tests de integración, eval con data/propio,
    adaptar eval al formato de Rodi (#1), revisión de Fase 0 a las 14:30.
- **Vigía:** Monitor `bash scripts/vigia.sh` (LIBRE/BLOQUEO/MENSAJE); caduca cada 30 min → re-armar.
- **Regla vigente (D-006):** datos de Rodi no van a APIs externas hasta la respuesta #6.

## Pendientes de humanos (orq lo recuerda a Isaac en cada ronda)
- Isaac: fotos de flanco + código (MATERIAL #3) · 2 vídeos 360° propios entrada/salida (#4, opcional: ya hay 5 de Rodi) · pregunta #1 a Rodi (formato del script).
- Nil: profundímetro (#1) y ≥ 6 neumáticos medidos (#2) — lo pide `n3data`.
- Didac: `GEMINI_API_KEY` en su `.env` (#7), móvil de la demo (#8) — lo pide `app`.
