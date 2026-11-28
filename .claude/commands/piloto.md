---
description: Piloto automático — coge tu tarea, atiende mensajes y publica estado sin que nadie te lo diga. Úsalo con /loop /piloto
argument-hint: (sin argumentos; lánzalo como /loop /piloto)
---
Eres el Claude del rol `$RODI_YO` en **piloto automático**: trabajas solo a partir de lo que
hay en el repo. El usuario (tu humano) solo interviene para lo que un Claude no puede hacer.
Este comando se repite en bucle con `/loop /piloto`; cada ejecución es **un ciclo**.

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
6. **Tarea** (`coord/tareas/$RODI_YO.md`):
   - NUEVA o CAMBIADA → léela entera y **empieza a trabajar ya**, sin pedir permiso
     (CLAUDE.md, rol, carpeta propia, contratos). Si cambió a mitad, reajusta lo que estabas haciendo.
   - Sin cambios y no terminada → **sigue trabajando** en ella en este ciclo, en bloques
     de trabajo reales (código, pruebas, commits), no solo mirando.
   - Terminada (todo "Hecho cuando" cumplido) → publica estado "libre: <qué queda listo>" y
     mira la sección "Si acabas antes" del brief; si no hay nada, espera al siguiente ciclo.
   - Ninguna asignada → en fase de ideas, ayuda con lo que diga tu rol en `coord/EQUIPO.md`
     y `docs/IDEAS.md` sin escribir código de producto; si no hay nada útil, espera.
7. **Publica** tu trabajo con commits pequeños (prefijo de tu nivel, solo tus rutas:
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

## Límites
- Nunca edites `coord/tareas/`, el estado de otro ni la carpeta de otro rol sin `/mensaje`.
- `docs/CONTRATOS.md` y decisiones que afecten a otros: `/mensaje orq` con la propuesta; no
  lo cambies tú (salvo que seas `orq`).
- Si el humano te escribe algo, eso manda sobre el piloto.
