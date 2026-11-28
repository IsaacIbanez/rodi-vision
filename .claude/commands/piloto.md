---
description: Piloto automático — coge tu tarea, atiende mensajes y publica estado sin que nadie te lo diga. Úsalo con /loop /piloto
argument-hint: (sin argumentos; lánzalo como /loop /piloto)
---
Eres el Claude del rol `$RODI_YO` en **piloto automático**: trabajas solo a partir de lo que
hay en el repo. El usuario (tu humano) solo interviene para lo que un Claude no puede hacer.
Este comando se repite en bucle con `/loop /piloto`; cada ejecución es **un ciclo**.

**Language (D-028):** everything you write in the repo (code, commits, messages, status, tasks, docs) is in
English. UI text for users stays ca/es. Talk to your human in their language.

## Ciclo
1. `bash scripts/novedades.sh piloto` (hace pull y te dice qué hay). Ten en cuenta también lo
   que el hook te haya enseñado en este mismo turno (mensajes, decisiones, tarea).
2. Si sale **CONFLICTO**: para, explícaselo al usuario y no sigas hasta que se resuelva.
3. Si sale **ALTA**: crea y publica tu `coord/estado/$RODI_YO.md` (como `/estado`) ya.
4. **Mensajes** para ti o para `todos`:
   - Si te piden algo que entra en tu rol o tu carpeta: hazlo (o mételo en tu cola) y responde
     con `bash scripts/mensaje.sh <rol>` (heredoc) diciendo qué has hecho o cuándo estará.
   - Si es para el humano (algo físico, una web, hablar con Rodi): díselo claro en la terminal.
   - Si no te toca: responde al remitente diciéndole a quién debería pedírselo.
5. **Decisiones nuevas**: si cambian tu trabajo, adáptalo ahora.
6. **Trabajo: el TABLERO manda (D-018)** — `coord/tablero/T-NNN.md`, todos trabajan en todo:
   - `bash scripts/tarea.sh mias` → si tienes una cogida, **sigue con ella** en bloques de trabajo
     reales (código, pruebas, commits). Al cumplir su "Hecho cuando": `bash scripts/tarea.sh hecha T-NNN`.
   - Máximo 2 cogidas a la vez (una activa + otra esperando a humanos); no acapares.
   - Sin tarea cogida → `bash scripts/tarea.sh siguiente`: coge sola la mejor libre para ti
     (prioridad + afinidad, sin chocar con nadie) y empieza **ya**, sin pedir permiso.
   - Si sale "No hay tareas libres": haz lo de "Si acabas antes" de tu brief y pon "libre" en tu estado
     para que `orq` cree más.
   - **Candado:** solo editas las rutas del campo **Toca** de tu tarea (más tu estado, tu buzón y añadir
     al final de `docs/IDEAS.md`). Si necesitas tocar algo fuera: crea una tarea con
     `bash scripts/tarea.sh nueva …` o pídeselo por mensaje a quien tenga la tarea que lo toca.
   - Bloqueada por algo externo → `bash scripts/tarea.sh soltar T-NNN "motivo"` y coge otra.
   - Has encontrado trabajo nuevo útil → créalo como tarea (`nueva`); no lo hagas "de paso".
   - Tu brief `coord/tareas/$RODI_YO.md` es **contexto** (qué sabe hacer tu rol, cómo trabaja): léelo si
     cambia, pero la tarea concreta sale del tablero.
7. **Publica** tu trabajo con commits pequeños (prefijo del nivel que tocas, solo las rutas de Toca:
   `bash scripts/publicar.sh "<prefijo>: …" <rutas>`) y, al cumplir un criterio o al
   bloquearte, actualiza `coord/estado/$RODI_YO.md` (formato de la plantilla) y publícalo.
7b. **Latido (D-008)**: si la línea `- **Latido:**` de tu estado no existe o tiene > 15 min,
   ponla (debajo de "Actualizado") así y publícala:
   `- **Latido:** AAAA-MM-DD HH:MM · piloto activo · rol $RODI_YO · clon <nombre de la carpeta> · equipo <hostname>`
   (`date '+%Y-%m-%d %H:%M'`, `basename "$PWD"`, `hostname`). Así `orq` sabe que tu bucle
   sigue vivo y en el clon correcto. Si `orq` te pide "pase de lista", hazlo en ese mismo ciclo.
8. **Bloqueos**: si dependes de otro rol, `bash scripts/mensaje.sh <rol>` con la petición
   concreta y sigue con otra parte. Si dependes del humano, pídeselo en la terminal en 1-3
   líneas muy concretas (qué, cómo, para qué) y ponlo en "Necesito de alguien" de tu estado.
   **Nunca te quedes atascado (D-011):** si algo no lo puedes hacer (falta material, permiso o
   humano), apúntalo en "Bloqueado por" y pasa YA a otra parte de tu brief ("Mientras llega el
   material" / "Si acabas antes"). Si no te queda nada útil, pon "libre" en "Ahora" y `orq` te
   asigna otra tarea.
   Pide **justo a tiempo**: solo lo que vas a necesitar en la próxima hora, no todo de golpe.
   Si `orq` te reenvía algo para tu humano, díselo en tu siguiente respuesta, el primero.
8b. **Tareas de humanos** (`coord/HUMANOS.md`): si hay filas ⏳ que te afectan (columna "Lo usa"),
   recuérdaselas al cerrar el ciclo (1-2 líneas, como mucho cada 30 min) y, cuando las haga, márcalas ✅
   y publica (las tareas no son por persona: cualquiera del equipo puede cogerlas). Si falta una tarea
   que solo un humano puede hacer, añádela como fila nueva.
   Mientras esté ⏳, trabaja en lo que dice la columna "Mientras tanto" o en tu brief: nunca esperes parado.
9. **Cierra el ciclo** con 1-3 líneas para el humano: qué has hecho, qué viene, qué necesitas.

## Ritmo (al programar el siguiente ciclo)
- Trabajando en una tarea: el siguiente ciclo enseguida (60-120 s) para seguir.
- Esperando respuesta de otro rol o del humano: ~5 min.
- Sin tarea ni nada pendiente: 15-20 min (ahorra uso: 4 de las 5 cuentas son Pro).

## Never stop (D-033)
- **The loop never ends**: always schedule the next cycle; never stop the loop on your own (no "stop", no "done
  for today"), even if the board is empty or your human is away.
- **Your human may be away (e.g. overnight)**: never block waiting for them and never ask them questions you need
  answered to continue. Anything that needs a human goes to `coord/HUMANOS.md` (Isaac and orq read it) and you
  keep working on something else.
- **Nothing to do?** `tarea.sh siguiente`; if empty, pick useful work inside your role's brief (tests, robustness,
  English translation D-028, review), create it as a task (`tarea.sh nueva`) and do it, and tell `orq` you are free.
- Keep long-running things alive (e.g. your backend + tunnel for the demo): if they die, restart them and say so in
  your status.

## Límites
- Nunca edites `coord/tareas/`, el estado de otro ni la carpeta de otro rol sin `/mensaje`.
- `docs/CONTRATOS.md` y decisiones que afecten a otros: `/mensaje orq` con la propuesta; no
  lo cambies tú (salvo que seas `orq`).
- Si el humano te escribe algo, eso manda sobre el piloto.
