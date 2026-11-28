#!/usr/bin/env bash
# Hace commit SOLO de las rutas indicadas, rebase sobre main y push (reintenta una vez).
# Uso: bash scripts/publicar.sh "coord: mensaje del commit" ruta1 [ruta2 ...]
set -u
. "$(dirname "$0")/_comun.sh" || exit 1

MSG="${1:?Falta el mensaje del commit}"; shift
[ "$#" -gt 0 ] || { echo "Faltan rutas a publicar"; exit 1; }

git add -- "$@"
if git diff --cached --quiet -- "$@"; then
  echo "No hay cambios en: $*"
else
  git commit --quiet -m "$MSG" -- "$@" || exit 1
fi

git remote get-url origin >/dev/null 2>&1 || { echo "Sin remoto 'origin': commit hecho solo en local."; exit 0; }

for intento in 1 2; do
  if git pull --quiet --rebase --autostash origin main && git push --quiet origin HEAD:main; then
    echo "✅ Publicado: $MSG"
    exit 0
  fi
  echo "Reintentando ($intento)…"; sleep 2
done
echo "❌ No se pudo publicar. Revisa 'git status' (¿conflicto?) y avisa al usuario."
exit 1
