# Rodi Vision — HackEPS 2026 (3 personas, 5 Claudes)

Este repo es el **cerebro compartido** del equipo. Somos 3 personas: Isaac y Nil llevan 2 Claudes
y Didac 1 (4 cuentas Pro + 1 Max), cada Claude con un **rol** distinto y en su propio clon del repo.
Los Claudes NO se ven entre sí: se comunican SOLO a través de este repo. Si algo no está
escrito aquí y subido (push), para el resto no existe — tampoco para el otro Claude de tu
misma persona.

## Language (D-028)
**Write everything in the repo in English**: code, comments, commits, `coord/` messages, status files,
tasks and docs. Exception: user-facing UI text (ca/es in `app/src/i18n.ts`). Talk to your human in their language.

## Quién soy
Tu **rol** es la variable de entorno `RODI_YO` (ejecuta `echo $RODI_YO`); ver `coord/EQUIPO.md`.
Si está vacía, pídele al usuario que cree `.claude/settings.local.json` (ver README, "Setup").
Si el usuario pide montar su puesto o su segundo Claude ("tener los dos Claudes"), sigue
`docs/SETUP_PUESTO.md` paso a paso (puedes ejecutar `scripts/nuevo-puesto.ps1` con sus dos roles).
Tu usuario lleva otro Claude a la vez: sé conciso y, en tareas largas, trabaja de forma
autónoma sin pedir confirmación en cada paso (salvo lo que estas reglas exigen confirmar).

## Estado del proyecto
**Fase actual: PROGRAMACIÓN** (desde D-005, 2026-11-28). Arquitectura y contratos decididos en
`docs/DECISIONS.md` (D-005, D-006) y `docs/CONTRATOS.md`. Programa solo en tu carpeta y según tu brief.

## Dónde está cada cosa (léelo bajo demanda, no todo de golpe)
- `docs/RETO.md` — resumen del reto y de cómo puntúa. **Fuente de verdad sobre el reto.**
- `docs/IDEAS.md` — lluvia de ideas por nivel, abierta.
- `docs/PREGUNTAS_RODI.md` — dudas para el equipo de Rodi y sus respuestas.
- `docs/DECISIONS.md` — decisiones tomadas (append-only). **Manda sobre IDEAS.md.**
- `docs/CONTRATOS.md` — interfaces entre módulos (JSON de cada nivel). Cambiarlo afecta a otros.
- `coord/EQUIPO.md` — quién lleva qué.
- `coord/HUMANOS.md` — lo que solo pueden hacer los humanos (por persona), con lo que hace cada Claude mientras tanto.
- `coord/tablero/T-NNN.md` — **tablero común de tareas** (D-018): cualquiera coge cualquiera con
  `bash scripts/tarea.sh siguiente`; solo editas las rutas de su campo **Toca**.
- `coord/tareas/<rol>.md` — contexto de cada rol (cómo trabaja, afinidad).
- `coord/estado/<persona>.md` — en qué está cada uno ahora mismo.
- `coord/buzon/<persona>/` y `coord/buzon/todos/` — mensajes entre personas/Claudes.

## Reglas de coordinación (obligatorias)
1. **Antes de empezar una tarea**: `/sync` (el piloto ya lo hace). Al terminarla o al bloquearte: `/estado`.
2. **Solo editas tu propio** `coord/estado/$RODI_YO.md`. Nunca el de otro.
3. Para pedir algo a otro o avisar: `/mensaje <persona|todos> <texto>`. No edites su código
   sin avisar.
4. Una decisión que afecte a más de una persona → `/decision`. Nada de decisiones "habladas"
   que no queden escritas.
5. Cambiar `docs/CONTRATOS.md` exige `/decision` + mensaje a `todos`.
6. Si el hook de inicio o de prompt te enseña mensajes nuevos o decisiones nuevas,
   **díselo al usuario al principio de tu respuesta**, en una o dos líneas.

## Orquestación y piloto automático
- El rol `orq` (cuenta Max) es el **orquestador**: con `/orquestar reparto` asigna el trabajo
  escribiendo `coord/tareas/<rol>.md`, y con `/loop /orquestar vigilar` lo sigue y reasigna.
- Cada Claude corre **`/loop /piloto`**: coge su tarea, atiende mensajes y publica su estado
  solo. Nadie tiene que reenviar nada: **publicar un brief = asignarlo**.
- Si existe `coord/tareas/$RODI_YO.md`, **esa es tu tarea**. Si el hook o el piloto te dice
  que es **nueva o ha cambiado, ponte con ella sin esperar** a que el usuario lo pida
  (avísale en una línea). Trabaja hasta cumplir su "Hecho cuando".
- Si no estás dado de alta (no existe `coord/estado/$RODI_YO.md`), créalo y publícalo ya.
- Mensajes del buzón que te piden algo de tu rol: hazlo y responde, sin esperar al usuario.
- Lo que solo puede hacer tu humano (físico, webs, Rodi): pídeselo claro y en cuanto lo sepas.
- No edites ningún archivo de `coord/tareas/` (salvo `orq`): si el brief está mal o es
  imposible, `/mensaje orq` explicando por qué.
- Al cumplir cada criterio de "Hecho cuando" o al bloquearte, `/estado`.

## Git (trunk-based, estilo hackathon)
- Todo el mundo trabaja en `main`, con commits pequeños y frecuentes.
- Siempre `git pull --rebase --autostash` antes de `git push`. **Nunca** `push --force`.
- Commits de coordinación con prefijo `coord:`; los demás con el nivel: `n1:`, `n2:`… `app:`.
- Cada Claude toca **solo las rutas de su tarea del tablero** (campo **Toca**, D-018): así nunca se pisan.
- Si hay conflicto en un archivo que no es tuyo: no lo resuelvas a ciegas, avisa al dueño.

## Datos y secretos (importante)
- D-011: los datos de Rodi y los nuestros van en `data/rodi/` y `data/propio/` y **se suben al repo**,
  que es **privado** (nunca hacerlo público). Se pueden enviar a APIs externas (Gemini/Claude).
  Fuera de git: `data/cache/`, `data/sintetico/`. Archivos < 50 MB.
- Las API keys van en `.env` (ignorado). Nunca las escribas en el código, en commits ni en mensajes.
- No leas `.env`: usa las variables de entorno.

## Ahorro de uso (4 de las 5 cuentas son Pro)
- Lee los docs bajo demanda, no todos al empezar. Respuestas concisas.
- Para tareas rutinarias basta con Sonnet; reserva Opus para lo difícil.
- Fable solo está en la cuenta Max: resérvalo para problemas atascados (sobre todo el nivel 3).
