# Rodi Vision — HackEPS 2026 (equipo de 6 personas, 6 Claudes)

Este repo es el **cerebro compartido** del equipo. Cada persona trabaja con su propio Claude
(5 cuentas Pro + 1 Max). Los Claudes NO se ven entre sí: se comunican SOLO a través de
este repo. Si algo no está escrito aquí y subido (push), para el resto del equipo no existe.

## Quién soy
Tu persona es la variable de entorno `RODI_YO` (ejecuta `echo $RODI_YO`). Si está vacía,
pídele al usuario que cree `.claude/settings.local.json` (ver README, "Setup").

## Estado del proyecto
**Fase actual: IDEACIÓN.** Aún no se programa. No crees código de producto hasta que
`docs/DECISIONS.md` tenga decidida la arquitectura (stack, estructura de carpetas, contratos).

## Dónde está cada cosa (léelo bajo demanda, no todo de golpe)
- `docs/RETO.md` — resumen del reto y de cómo puntúa. **Fuente de verdad sobre el reto.**
- `docs/IDEAS.md` — lluvia de ideas por nivel, abierta.
- `docs/PREGUNTAS_RODI.md` — dudas para el equipo de Rodi y sus respuestas.
- `docs/DECISIONS.md` — decisiones tomadas (append-only). **Manda sobre IDEAS.md.**
- `docs/CONTRATOS.md` — interfaces entre módulos (JSON de cada nivel). Cambiarlo afecta a otros.
- `coord/EQUIPO.md` — quién lleva qué.
- `coord/estado/<persona>.md` — en qué está cada uno ahora mismo.
- `coord/buzon/<persona>/` y `coord/buzon/todos/` — mensajes entre personas/Claudes.

## Reglas de coordinación (obligatorias)
1. **Antes de empezar una tarea**: `/sync`. Al terminarla o al bloquearte: `/estado`.
2. **Solo editas tu propio** `coord/estado/$RODI_YO.md`. Nunca el de otro.
3. Para pedir algo a otro o avisar: `/mensaje <persona|todos> <texto>`. No edites su código
   sin avisar.
4. Una decisión que afecte a más de una persona → `/decision`. Nada de decisiones "habladas"
   que no queden escritas.
5. Cambiar `docs/CONTRATOS.md` exige `/decision` + mensaje a `todos`.
6. Si el hook de inicio o de prompt te enseña mensajes nuevos o decisiones nuevas,
   **díselo al usuario al principio de tu respuesta**, en una o dos líneas.

## Git (trunk-based, estilo hackathon)
- Todo el mundo trabaja en `main`, con commits pequeños y frecuentes.
- Siempre `git pull --rebase --autostash` antes de `git push`. **Nunca** `push --force`.
- Commits de coordinación con prefijo `coord:`; los demás con el nivel: `n1:`, `n2:`… `app:`.
- Cada persona toca sobre todo **su carpeta** (ver `coord/EQUIPO.md`) para evitar conflictos.
- Si hay conflicto en un archivo que no es tuyo: no lo resuelvas a ciegas, avisa al dueño.

## Datos y secretos (importante)
- Los datos de Rodi **no se pueden publicar**: van en `data/` (ignorado por git) y se comparten
  fuera del repo. El repo debe ser **privado**.
- Las API keys van en `.env` (ignorado). Nunca las escribas en el código, en commits ni en mensajes.
- No leas `.env`: usa las variables de entorno.

## Ahorro de uso (5 de las 6 cuentas son Pro)
- Lee los docs bajo demanda, no todos al empezar. Respuestas concisas.
- Para tareas rutinarias basta con Sonnet; reserva Opus para lo difícil.
- Fable solo está en la cuenta Max: resérvalo para problemas atascados (sobre todo el nivel 3).
