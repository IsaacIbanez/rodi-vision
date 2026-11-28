---
description: Envía un mensaje a otra persona del equipo (o a todos) a través del repo
argument-hint: <persona|todos> <mensaje>
allowed-tools: Bash(bash scripts/mensaje.sh:*), Bash(ls:*), Read
---
Envía un mensaje del equipo. Argumentos: $ARGUMENTS

1. La primera palabra es el destinatario: un nombre de `coord/estado/` (sin `.md`) o `todos`.
   El resto es el contenido. Si falta algo, pregúntalo.
2. Si el contenido es escueto, redáctalo para que el Claude de la otra persona lo entienda
   sin contexto: qué se pide, por qué, para cuándo y qué archivos/contratos afecta. Máximo
   ~10 líneas. Sin secretos ni API keys.
3. Envíalo con un heredoc (no cambies el delimitador):
   ```
   bash scripts/mensaje.sh <destinatario> <<'FIN_MENSAJE'
   <texto>
   FIN_MENSAJE
   ```
4. Confirma al usuario en una línea a quién se ha enviado.
