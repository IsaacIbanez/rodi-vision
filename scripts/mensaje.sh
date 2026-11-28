#!/usr/bin/env bash
# Sends a message to another role (or to "todos") through the repo.
# The text is read from standard input:
#   bash scripts/mensaje.sh pau <<'EOF'
#   ¿Me pasas el JSON de ejemplo del nivel 2?
#   EOF
set -u
. "$(dirname "$0")/_comun.sh" || exit 1
[ -n "$YO" ] || { echo "RODI_YO no está definido"; exit 1; }

PARA="${1:?Falta destinatario (nombre o 'todos')}"
if [ "$PARA" != "todos" ] && [ ! -f "coord/estado/$PARA.md" ]; then
  # Maybe the role registered recently and we have not pulled yet: look at the remote
  fetch_silencioso
  if ! git cat-file -e "$(ref_remota):coord/estado/$PARA.md" 2>/dev/null; then
    validos="$( { ls coord/estado; git ls-tree --name-only "$(ref_remota)" -- coord/estado/ | xargs -n1 basename; } 2>/dev/null \
      | grep -v _plantilla | sed 's/\.md$//' | sort -u | tr '\n' ' ')"
    echo "No existe '$PARA' en coord/estado/. Destinatarios válidos: todos $validos"
    exit 1
  fi
fi

TEXTO="$(cat)"
[ -n "$TEXTO" ] || { echo "Mensaje vacío"; exit 1; }

mkdir -p "coord/buzon/$PARA"
ARCHIVO="coord/buzon/$PARA/$(date +%Y%m%d-%H%M%S)-de-$YO.md"
{
  echo "**De:** $YO · **Para:** $PARA · **Fecha:** $(date '+%Y-%m-%d %H:%M')"
  echo
  echo "$TEXTO"
} > "$ARCHIVO"

# The sender must not receive its own message as "new"
echo "$ARCHIVO" >> "$GITDIR/rodi-mensajes-vistos"

bash "$(dirname "$0")/publicar.sh" "coord: mensaje de $YO para $PARA" "$ARCHIVO"
