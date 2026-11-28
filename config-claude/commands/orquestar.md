---
description: (Cuenta Max) Orquesta el equipo — reparto inicial, revisión periódica o foco concreto
argument-hint: reparto | revision | <tema concreto, p. ej. "nivel 3">
allowed-tools: Bash(git pull:*), Bash(git log:*), Bash(git diff:*), Bash(git show:*), Bash(echo:*), Bash(date:*), Bash(bash scripts/publicar.sh:*), Bash(bash scripts/mensaje.sh:*), Read, Edit, Write, Glob, Grep
---
Actúas como **orquestador** del equipo. Modo: $ARGUMENTS

## Antes de nada
1. `echo $RODI_YO` y comprueba en `coord/EQUIPO.md` que esa persona es la de la cuenta Max /
   orquestador. Si no lo es, avisa al usuario y para.
2. `git pull --rebase --autostash origin main`.

## Principios
- **El humano decide.** Tú propones; no publicas nada hasta que el usuario lo confirme.
- **Autonomía:** cada brief debe permitir trabajar 3-4 h sin preguntarte nada.
- **No microgestiones** ni escribas código de otros. Hablas solo mediante `coord/tareas/`,
  `docs/DECISIONS.md`, `docs/CONTRATOS.md` y el buzón.
- **Ahorra uso** (Fable tiene un límite aparte): lee estados, `git log --stat` y diffs
  concretos; abre código solo donde haya riesgo de integración.
- Prioridad de puntos: los niveles 1-3 los corrige el script (precisión medible); los
  niveles 4-5, el jurado. El nivel 3 desempata. "Más vale un nivel bien resuelto que cinco a medias."
- Si no consta la hora de entrega/demo en `coord/EQUIPO.md`, pregúntala y apúntala.

## Modo `reparto` (al cerrar la fase de ideas)
1. Lee `docs/RETO.md`, `docs/IDEAS.md`, `docs/PREGUNTAS_RODI.md` (respondidas),
   `docs/DECISIONS.md`, `docs/CONTRATOS.md`, `coord/EQUIPO.md` y `coord/estado/`.
2. Propón al usuario, en un mensaje compacto:
   - Qué niveles se atacan y con qué enfoque (y cuáles se descartan o quedan para el final).
   - Arquitectura: stack, estructura de carpetas, cómo se conecta app ↔ backend ↔ script.
   - Contratos JSON definitivos (o cambios a los borradores).
   - Reparto persona → tarea, con dependencias, y horario de puntos de control.
   - Riesgos principales y plan B de cada uno.
3. Ajusta con lo que diga el usuario. Cuando lo confirme:
   - Añade las decisiones en `docs/DECISIONS.md` (D-00X) y actualiza `docs/CONTRATOS.md`
     y `coord/EQUIPO.md`.
   - Escribe `coord/tareas/<id>.md` para cada persona (incluido el orquestador) siguiendo
     `coord/tareas/_plantilla.md`.
   - Publica todo en un commit: `bash scripts/publicar.sh "coord: reparto inicial" <rutas…>`
   - Avisa: `bash scripts/mensaje.sh todos` (heredoc) — 3-5 líneas: plan, primer punto de
     control y "decidle a vuestro Claude: empieza con mi tarea".

## Modo `revision` (cada 3-4 h)
1. Mira qué ha pasado desde el último punto de control: `git log --since="4 hours ago" --stat`,
   `coord/estado/*`, mensajes recientes en `coord/buzon/` y diffs de `docs/CONTRATOS.md`.
2. Detecta: personas bloqueadas o sin estado reciente, contratos rotos o incompatibles,
   trabajo duplicado, riesgo de no llegar, y cómo va el error del nivel 3.
3. Informa al usuario: semáforo por persona (🟢/🟡/🔴, una línea cada uno), problemas y
   propuestas (recortar alcance, mover a alguien, cambiar enfoque). Espera confirmación.
4. Aplica solo lo confirmado: actualiza las tareas afectadas (sube "Revisión" y pon el
   próximo punto de control), decisiones nuevas si las hay, y `/mensaje` a los afectados.
   Publica con `scripts/publicar.sh` indicando las rutas.

## Otro texto (foco concreto)
Trátalo como un análisis a fondo de ese tema (p. ej. "nivel 3": revisar el enfoque, el
protocolo de fotos y las métricas de error). Mismas reglas: propón, espera confirmación y
publica en tareas/decisiones/buzón.
