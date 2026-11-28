# Decisiones (append-only)

> Una decisión por bloque, la más nueva abajo. No se borran: si cambia, se añade otra que
> la sustituye ("Sustituye a D-003"). Las decisiones mandan sobre `IDEAS.md`.

## D-001 · Coordinación a través del repo
- **Fecha:** 2026-11-28
- **Quién:** equipo
- **Contexto:** 6 personas con 6 cuentas de Claude que no se ven entre sí.
- **Decisión:** el repo es la única fuente de verdad. Comunicación con `/sync`, `/estado`,
  `/mensaje`, `/decision`. Trunk-based en `main`.
- **Afecta a:** todos

## D-002 · Permisos completos para todos los Claudes
- **Fecha:** 2026-11-28
- **Quién:** Isaac
- **Contexto:** hackathon con 6 Claudes; pedir permiso en cada comando frena a todos.
- **Opciones:** A) reglas `allow` concretas + modo auto / B) permisos completos
- **Decisión:** B. `.claude/settings.json` pone `defaultMode = bypassPermissions` y permite
  todas las herramientas. Se mantienen las `deny`: leer `.env`, `git push --force`,
  `git reset --hard`. Las reglas de CLAUDE.md siguen valiendo (no tocar código ajeno sin
  avisar, no leer `.env`, nada de secretos en commits).
- **Afecta a:** todos (se aplica al hacer `git pull` y reiniciar Claude)

## D-003 · 5 Claudes: Didac lleva solo `app` y el nivel 5 pasa a `n12`
- **Fecha:** 2026-11-28
- **Quién:** Isaac
- **Contexto:** Didac solo tiene una cuenta de Claude; el rol `n5` se queda sin dueño.
- **Opciones:** A) `n12` lleva los niveles 1, 2 y 5 / B) `app` lleva también el 5
- **Decisión:** A. Mismo tipo de trabajo (LLM de visión sobre imagen/vídeo), `n12` es el
  Claude que va solo y el 5 va al final (1 → 2 → 4 → 5). `app` (Didac) se centra en app,
  nivel 4 y demo, que necesitan a alguien en directo. Se elimina el rol `n5`.
- **Afecta a:** `n12` (añade `nivel5/`), `app`, `coord/EQUIPO.md`, `scripts/nuevo-puesto.ps1`

## D-004 · Piloto automático: publicar un brief = asignarlo
- **Fecha:** 2026-11-28
- **Quién:** Isaac
- **Contexto:** no queremos que los humanos reenvíen tareas ni mensajes entre Claudes.
- **Opciones:** A) cada humano dice "empieza con mi tarea" / B) cada Claude se autogestiona
- **Decisión:** B. Cada Claude corre `/loop /piloto`: hace pull, se da de alta, empieza solo
  su `coord/tareas/<rol>.md` cuando es nueva o cambia, atiende el buzón y publica su estado.
  `orq` corre `/loop /orquestar vigilar`: reasigna a quien queda libre, desbloquea y hace la
  revisión cada 3 h; solo para a preguntar al humano en el reparto y en cambios gordos
  (descartar un nivel, cambiar stack). Los briefs llevan "Primera acción", "Necesitas de tu
  humano" y "Si acabas antes".
- **Afecta a:** todos. Cada persona escribe `/loop /piloto` una vez por sesión en cada Claude.

<!-- Plantilla:
## D-00X · Título corto
- **Fecha:**
- **Quién:**
- **Contexto:** por qué hay que decidir
- **Opciones:** A / B / C
- **Decisión:**
- **Afecta a:**
-->
