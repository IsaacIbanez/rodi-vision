---
description: Actualiza y publica tu estado para que el equipo sepa en qué estás
argument-hint: [qué estás haciendo / bloqueos] (opcional)
allowed-tools: Bash(echo:*), Bash(bash scripts/publicar.sh:*), Read, Edit, Write
---
Actualiza el estado de esta persona para el resto del equipo.

1. Averigua quién eres con `echo $RODI_YO`. El archivo es `coord/estado/<RODI_YO>.md`
   (si no existe, créalo copiando `coord/estado/_plantilla.md`).
2. Rellénalo a partir de lo que se ha hecho en esta conversación y de esto: $ARGUMENTS
   Mantén el formato de la plantilla (líneas `- **Campo:** valor`), breve y concreto.
   Pon la hora actual en "Actualizado". Solo puedes editar TU archivo de estado.
3. Publica con: `bash scripts/publicar.sh "coord: estado de <RODI_YO>" coord/estado/<RODI_YO>.md`
4. Si en "Necesito de alguien" hay algo dirigido a una persona concreta, propón al usuario
   enviarle también un `/mensaje`.
