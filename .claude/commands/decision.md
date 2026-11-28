---
description: Registra una decisión del equipo en docs/DECISIONS.md y avisa a todos
argument-hint: <qué se ha decidido>
allowed-tools: Bash(git pull:*), Bash(echo:*), Bash(bash scripts/publicar.sh:*), Bash(bash scripts/mensaje.sh:*), Read, Edit
---
Registra una decisión: $ARGUMENTS

1. `git pull --rebase --autostash origin main` para tener la última versión de `docs/DECISIONS.md`.
2. Redacta el bloque con la plantilla del final del archivo y el siguiente número libre
   (D-00X). Rellena Contexto, Opciones, Decisión y "Afecta a" con lo hablado en la
   conversación. Si sustituye a otra decisión, dilo ("Sustituye a D-00Y").
3. **Enséñale el bloque al usuario y espera su confirmación antes de publicar.** Una
   decisión mal escrita confunde a 5 Claudes más.
4. Añádelo AL FINAL del archivo (antes del comentario de plantilla) y publica:
   `bash scripts/publicar.sh "coord: D-00X <título>" docs/DECISIONS.md`
5. Si afecta a `docs/CONTRATOS.md`, actualízalo también en el mismo commit.
6. Avisa con `bash scripts/mensaje.sh todos` (heredoc) en 2-3 líneas: qué se decide y a quién afecta.
