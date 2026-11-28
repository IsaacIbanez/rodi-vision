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

<!-- Plantilla:
## D-00X · Título corto
- **Fecha:**
- **Quién:**
- **Contexto:** por qué hay que decidir
- **Opciones:** A / B / C
- **Decisión:**
- **Afecta a:**
-->
