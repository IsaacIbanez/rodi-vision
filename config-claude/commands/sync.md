---
description: Trae lo último del equipo y resume lo que te afecta
allowed-tools: Bash(git pull:*), Bash(git status:*), Bash(git log:*), Bash(bash scripts/novedades.sh:*), Read
---
Sincroniza con el equipo:

1. Ejecuta `git pull --rebase --autostash origin main`. Si hay conflicto, para y explícaselo
   al usuario (qué archivos, de quién son según `coord/EQUIPO.md`). No lo resuelvas a ciegas.
2. Ejecuta `bash scripts/novedades.sh completo`.
3. Mira `git log --oneline -15` para ver qué ha subido cada uno.
4. Resume al usuario en pocas líneas, en este orden:
   - Si su tarea (`coord/tareas/<RODI_YO>.md`) es nueva o ha cambiado, qué cambia.
   - Mensajes para él/ella o para todos (y si piden respuesta).
   - Decisiones nuevas y si cambian lo que está haciendo.
   - Qué está haciendo el resto, solo lo que le afecte (dependencias, bloqueos, contratos).
   - Una sugerencia concreta de siguiente paso.
