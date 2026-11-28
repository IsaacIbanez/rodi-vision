# orq

- **Actualizado:** 2026-11-28 13:25
- **Ahora:** sistema de piloto automático listo (D-004); traspaso a Fable para el primer `/orquestar reparto`.
- **Siguiente:** `/orquestar reparto` (Fable, en este clon `rodi-vision`) y luego `/loop /orquestar vigilar` (Opus).
- **Bloqueado por:** nada.
- **Necesito de alguien:** Isaac → horario HackEPS (inicio, entrega, demo), quién habla con Rodi, hardware disponible.
- **Ofrezco / ya está listo:** permisos completos (D-002), 5 Claudes (D-003), piloto automático (D-004).

## Memoria del orquestador
- **Última revisión:** ninguna todavía.
- **Próximo punto de control:** lo fija el reparto.
- **Backlog sin asignar:** lo crea el reparto.

## Traspaso para Fable (orq) — leer antes del reparto
`coord/tareas/orq.md` es el brief antiguo y está **desfasado** (6 Claudes, `n5`, "empieza con mi
tarea"): **reescríbelo** en el reparto como el resto de briefs.
- Somos **5 Claudes** (D-003): `orq` + `n12` (Isaac), `n3data` + `n3` (Nil), `app` (Didac).
  `n12` lleva niveles 1, 2 y **5**. No existe `n5`.
- **Piloto automático** (D-004): cada Claude corre `/loop /piloto` y se pone solo con su brief
  en cuanto lo publicas. No pidas a nadie que reenvíe nada. Ver `.claude/commands/piloto.md` y
  la plantilla nueva `coord/tareas/_plantilla.md` (Primera acción / Necesitas de tu humano /
  Si acabas antes).
- Setup: Isaac y Nil tienen sus 2 Claudes; Didac está montando el suyo (1 solo, sin script).
  GitHub: `DidacDEV` aceptó; `nmrch` (Nil) seguía pendiente a las 13:10. Aún nadie más ha
  publicado estado: el piloto los da de alta solo al arrancar.

Huecos (no bloquean: usa la Fase 0 del modo reparto):
- **Calendario** (`coord/EQUIPO.md`): vacío → pregúntalo primero.
- **Preguntas a Rodi** (`docs/PREGUNTAS_RODI.md`): ninguna respondida. Críticas: #1 formato del
  script/JSON, #2 accesorio en nivel 3, #4 evaluación del nivel 5, #6 si podemos mandar sus
  datos a APIs externas.
- **Pruebas rápidas** sin hacer → Fase 0 (≤ 1 h): `n12` parser N1 + fotos de flanco a un LLM
  de visión, y un vídeo 360° a Gemini; `n3`/`n3data` N3 con moneda/regla/luz rasante vs.
  profundímetro (Nil hace las fotos y mide); `app` esqueleto de app móvil con cámara;
  `orq` esqueleto común y contratos.
- **API keys** (punto 5 del brief antiguo): sin hacer; las necesitarán `n12`, `n3` y `app`.
  Isaac crea una organización en la Claude Console vinculada al Max y una key por persona;
  van solo en `.env`. Mételo en "Necesitas de tu humano" del brief de `orq`.
