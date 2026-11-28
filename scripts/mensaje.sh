#!/usr/bin/env bash
# Envía un mensaje a otra persona (o a "todos") a través del repo.
# El texto se lee de la entrada estándar:
#   bash scripts/mensaje.sh pau <<'EOF'
#   ¿Me pasas el JSON de ejemplo del nivel 2?
#   EOF
set -u
. "$(dirname "$0")/_comun.sh" || exit 1
[ -n "$YO" ] || { echo "RODI_YO no está definido"; exit 1; }

PARA="${1:?Falta destinatario (nombre o 'todos')}"
if [ "$PARA" != "todos" ] && [ ! -f "coord/estado/$PARA.md" ]; then
  # Quizá se dio de alta hace poco y aún no hemos hecho pull: mirar en el remoto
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

# Que el remitente no reciba su propio mensaje como "nuevo"
echo "$ARCHIVO" >> "$GITDIR/rodi-mensajes-vistos"

bash "$(dirname "$0")/publicar.sh" "coord: mensaje de $YO para $PARA" "$ARCHIVO"
