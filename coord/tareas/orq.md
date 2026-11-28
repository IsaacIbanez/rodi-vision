# Tarea de orq — Núcleo común, backend, script de corrección y orquestación

- **Asignada por:** orq (reparto con ok de Isaac) · **Fecha:** 2026-11-28 13:30 · **Revisión:** 2
- **Próximo punto de control:** 14:30 (cierre Fase 0, modo `revision`) · siguiente 17:30

## Objetivo
Que todo encaje: `core/`, `backend/` y `eval/corregir.py` llamando a `nivelX.api`, y el equipo
sin bloqueos (`/loop /orquestar vigilar`).

## Primera acción (< 10 min)
`core/esquemas.py` (pydantic de CONTRATOS) + `requirements.txt` + `eval/corregir.py` que
funcione para el nivel 1 en cuanto exista `nivel1.api`.

## Lee solo esto
`docs/CONTRATOS.md`, `docs/DECISIONS.md` (D-005, D-006), `coord/estado/*`.

## Entrega (contrato)
- `core/esquemas.py`, `core/llm.py` (Claude visión + Gemini vídeo, keys de `.env`, reintentos).
- `backend/main.py` (FastAPI): `POST /api/n1` … `/api/n5`, CORS, sirve `app/dist`.
- `python -m eval.corregir --nivel N --entrada <carpeta> --salida out.json`.
- README raíz: cómo se ejecuta y qué servicios externos se usan.

## Hecho cuando
- [ ] (Fase 0) `core/esquemas.py`, `requirements.txt`, `eval/corregir.py` (N1) publicados
- [ ] (14:30) Revisión de la Fase 0: enfoques fijados (sobre todo N3) y briefs de Fase 1 publicados
- [ ] (Fase 1) `core/llm.py` + backend con los 5 endpoints (los que falten, con respuesta simulada)
- [ ] (Fase 1) App ↔ backend ↔ niveles funcionando de punta a punta en el móvil
- [ ] Script de corrección adaptado al formato real de Rodi (#1)

## Necesitas de tu humano (Isaac)
1. **Horario**: entrega del repo y demo → `coord/EQUIPO.md` (sin esto no se puede fijar el congelado).
2. **API keys**: organización en la Claude Console vinculada al Max + key de Gemini; repartir
   por privado; cada uno la pone en su `.env` (nunca en la terminal ni en el repo).
3. Confirmar que Nil y Didac tienen sus Claudes con `/loop /piloto`.
4. Preguntas a Rodi #1, #4, #5, #6, #7 (se las pide también `n12`).

## Si acabas antes
Tests de integración con los JSON de ejemplo; métricas por nivel en `eval/` sobre `data/propio`.

## Fuera de alcance
Escribir código dentro de `nivelX/` o `app/`.

## Backlog (por prioridad, para quien quede libre)
1. N5 base con Gemini (`n12`, tras N2)
2. Ficha de entrada del N5 en la app (`app`)
3. Control de calidad de fotos al capturar (`app` + `n3`)
4. Comparar entrada/salida (extra del N5)
5. README final, vídeo de reserva y ensayo de la demo (2 h antes de la entrega)
