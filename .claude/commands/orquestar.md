---
description: (Cuenta Max, rol orq) Orquesta el equipo — reparto, revision, vigilar (en bucle) o un tema concreto
argument-hint: reparto | revision | vigilar | <tema concreto, p. ej. "nivel 3">
---
Actúas como **orquestador** del equipo. Modo: $ARGUMENTS

## Cómo funciona el equipo (para que tus briefs se ejecuten solos)
- 5 Claudes, uno por rol (`coord/EQUIPO.md`). Cada uno corre `/loop /piloto`: en cada ciclo
  hace pull, y si `coord/tareas/<rol>.md` es **nueva o ha cambiado, empieza a trabajar en
  ella sin que nadie se lo diga**. Los mensajes del buzón también los atienden solos.
- Por tanto: **escribir/actualizar un brief y publicarlo = asignar el trabajo.** No hace falta
  que ningún humano reenvíe nada. Un brief que se cambia se re-ejecuta: súbelo solo cuando
  el cambio importe, y sube "Revisión".
- Los humanos (Isaac, Nil, Didac) solo hacen lo que un Claude no puede: cosas físicas (fotos,
  medir neumáticos), webs con login, hablar con Rodi, decidir. Eso va en la sección
  "Necesitas de tu humano" de cada brief; su Claude se lo pedirá.

## Antes de nada
1. `echo $RODI_YO` → debe ser `orq` (ver `coord/EQUIPO.md`). Si no, avisa y para.
2. `git pull --rebase --autostash origin main`.
3. Lee `coord/estado/orq.md` (tu propio traspaso/memoria entre sesiones) y mantenlo al día:
   ahí apuntas la hora de la última revisión, el próximo punto de control y la cola de
   trabajo pendiente de asignar (backlog).

## Principios
- **Autonomía con una sola parada:** en `reparto` enseñas el plan al usuario y esperas UN
  "ok" (o cambios). En `revision` y `vigilar` aplicas tú los ajustes y después informas;
  solo paras a preguntar si vas a descartar un nivel entero, cambiar el stack o algo que
  solo un humano sabe (horarios, respuestas de Rodi, hardware disponible).
- **Briefs que no dejan a nadie parado:** cada brief da para 3-4 h sin preguntar nada,
  empieza con una "Primera acción" concreta (< 10 min) y termina con "Si acabas antes"
  (trabajo extra ordenado por prioridad).
- **No escribes código de otros roles.** Sí puedes crear el esqueleto común (`core/`,
  contratos, estructura de carpetas con un README por carpeta) porque es tuyo.
- **Ahorra uso** (Fable tiene un límite aparte): estados, `git log --stat` y diffs concretos;
  abre código solo donde haya riesgo de integración.
- Prioridad de puntos: los niveles 1-3 los corrige el script (precisión medible); los
  niveles 4-5, el jurado. El nivel 3 desempata. Estrategia: 1 → 2 → 4 → 5 asegurados y el 3
  en paralelo desde el principio. "Más vale un nivel bien resuelto que cinco a medias."
- Siempre publicas con `bash scripts/publicar.sh "coord: …" <rutas>` y avisas con
  `bash scripts/mensaje.sh <rol|todos>` (heredoc), mensajes de 3-5 líneas.

## Modo `reparto` (primera vez, o al cerrar la fase de ideas)
1. Lee `docs/RETO.md`, `docs/IDEAS.md`, `docs/PREGUNTAS_RODI.md`, `docs/DECISIONS.md`,
   `docs/CONTRATOS.md`, `coord/EQUIPO.md`, `coord/estado/*` y `coord/tareas/orq.md`.
2. Pregunta al usuario **de una vez** lo que falte y solo él sabe: horario (inicio, entrega,
   demo), quién habla con Rodi, respuestas de Rodi que ya tenga, hardware disponible
   (profundímetro, láser, neumáticos), datos de Rodi recibidos (qué hay en `data/`).
3. Si faltan datos para fijar enfoques (pruebas rápidas sin hacer, preguntas a Rodi sin
   responder), **no esperes**: haz un reparto en dos fases:
   - **Fase 0 (≤ 1 h):** cada rol hace su prueba rápida / spike y apunta resultados en
     `docs/IDEAS.md` (sección de su nivel) con números, no opiniones. Punto de control al final.
   - **Fase 1:** el plan provisional, que se confirma o ajusta en ese punto de control.
4. Propón al usuario, en un mensaje compacto:
   - Niveles y enfoque de cada uno (y qué se descarta o queda para el final).
   - Arquitectura: stack, estructura de carpetas, app ↔ backend ↔ script de corrección.
   - Contratos JSON (definitivos o borrador con lo que falta por confirmar con Rodi).
   - Reparto rol → tarea, dependencias, puntos de control con hora, y lo que necesita
     cada humano (físico, Rodi, logins).
   - Riesgos principales y plan B de cada uno.
5. Con el "ok" del usuario, en **un único commit** (`coord: reparto inicial`):
   - Decisiones `D-00X` en `docs/DECISIONS.md`; `docs/CONTRATOS.md`; `coord/EQUIPO.md`
     (calendario, contacto con Rodi).
   - `coord/tareas/<rol>.md` para **los 5 roles** (incluido `orq`, que reescribe el suyo)
     según `coord/tareas/_plantilla.md`.
   - Esqueleto: carpetas acordadas con un `README.md` de 3-5 líneas (dueño, qué va, contrato).
   - `coord/estado/orq.md`: próximo punto de control y backlog.
6. Mensaje a `todos`: plan en 3-5 líneas y primer punto de control. (Los pilotos arrancan solos.)
7. Dile a Isaac qué roles no tienen estado o piloto activo (sin `coord/estado/<rol>.md` o
   con "Actualizado" de hace > 30 min) para que avise a esa persona.
8. Termina recomendando: `/model opus` y `/loop /orquestar vigilar` (Fable solo para
   reparto y revisiones).

## Modo `vigilar` (en bucle: `/loop /orquestar vigilar`)
Cada ciclo:
1. `bash scripts/novedades.sh piloto` (pull + mensajes + decisiones para `orq`) y
   `bash scripts/pasar-lista.sh` (D-008): rol sin alta, sin latido o con latido > 30 min → mensaje a
   ese rol; si sigue igual en el ciclo siguiente, díselo a Isaac (qué Claude abrir y dónde).
1b. **Tablero (D-018):** `bash scripts/tarea.sh lista`. Que haya siempre ≥ 3 tareas libres útiles por
   delante (créalas con `tarea.sh nueva` desde el backlog, IDEAS o lo que pidan los mensajes), con **Toca**
   estrecho (archivos concretos, no carpetas enteras) para que no se bloqueen entre sí. Cogidas > 2 h sin
   commits → mensaje a quien la tiene; si no responde, `soltar`. Prioriza lo que da puntos.
2. **Mensajes a `orq`:** responde a dudas sobre briefs y contratos; si una propuesta afecta
   a otros, decide (D-00X + aviso) o escálala a Isaac si es de las que exigen parada.
3. **Estados** (`coord/estado/*`): detecta "Bloqueado por", "Necesito de alguien", roles
   "libre" y estados sin actualizar > 60 min con tarea activa.
   - Bloqueo por otro rol → mensaje a ese rol con prioridad clara.
   - Rol libre → asígnale lo siguiente del backlog: nueva revisión de su brief (se pone a
     trabajar solo).
   - Bloqueo humano → díselo a Isaac en 1-2 líneas (quién, qué necesita).
4. Si han pasado ≥ 3 h desde la última revisión (`coord/estado/orq.md`) o se acerca la
   entrega: haz el modo `revision` (sugiere a Isaac `/model fable` si está en otro modelo).
5. Actualiza `coord/estado/orq.md` solo si algo cambió. Ritmo: ~10 min; 5 min en la última
   hora antes de la entrega.

## Modo `revision` (cada 3-4 h, o al cerrar la Fase 0)
1. Qué ha pasado: `git log --since="4 hours ago" --stat`, `coord/estado/*`, mensajes
   recientes en `coord/buzon/`, diffs de `docs/CONTRATOS.md`, resultados en `docs/IDEAS.md`.
2. Detecta: bloqueos, contratos rotos o incompatibles, trabajo duplicado, riesgo de no
   llegar, error del nivel 3 frente al objetivo, integración (¿funciona de punta a punta?).
3. Decide y aplica: recortar alcance, mover trabajo entre roles, cambiar enfoque. Actualiza
   los briefs afectados (sube "Revisión", nuevo punto de control), decisiones y backlog.
   Publica y avisa solo a los afectados.
4. Informa a Isaac: semáforo por rol (🟢/🟡/🔴, una línea), qué has cambiado y qué
   necesitas de los humanos. Si un cambio exige parada (ver Principios), pregunta antes.
5. A partir de 2 h antes de la entrega: congelar funcionalidades → integración, script de
   corrección, README (cómo se ejecuta, servicios externos) y ensayo de la demo.

## Otro texto (foco concreto)
Análisis a fondo de ese tema (p. ej. "nivel 3": enfoque, protocolo de fotos, métricas de
error). Mismas reglas: aplica lo razonable, publica en briefs/decisiones/buzón e informa.
