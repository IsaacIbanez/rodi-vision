#!/usr/bin/env bash
# Lo llaman los hooks de Claude Code y /sync. Lo que imprime entra en el contexto de Claude.
#   inicio   → al abrir sesión: quién soy, estado del equipo, mensajes y decisiones nuevas.
#   prompt   → en cada prompt (como mucho 1 fetch cada 3 min): solo si hay novedades.
#   completo → igual que inicio pero sin limitar nada (lo usa /sync tras el pull).
#   piloto   → un ciclo de /piloto: pull, alta pendiente, tarea (nueva o no), mensajes y decisiones.
# Nunca debe romper la sesión: sale siempre con 0.

MODO="${1:-inicio}"
. "$(dirname "$0")/_comun.sh" || exit 0

if [ -z "$YO" ]; then
  [ "$MODO" = "prompt" ] && exit 0
  echo "⚠️ RODI_YO no está definido. Pide al usuario que cree .claude/settings.local.json"
  echo "   (copia de .claude/settings.local.json.example con su nombre) y reinicie Claude Code."
  exit 0
fi

if [ "$MODO" = "prompt" ]; then
  MARCA="$GITDIR/rodi-ultimo-fetch"
  ahora="$(date +%s)"; ultimo="$(cat "$MARCA" 2>/dev/null || echo 0)"
  [ $((ahora - ultimo)) -lt 180 ] && exit 0
  echo "$ahora" > "$MARCA"
  fetch_silencioso
  REF="$(ref_remota)"
  { imprimir_tarea "$REF" si-cambia; t=$?; imprimir_mensajes_nuevos "$REF"; m=$?; imprimir_decisiones_nuevas "$REF"; d=$?; } > "$GITDIR/rodi-salida" 2>/dev/null
  if [ "${t:-1}" -eq 0 ] || [ "${m:-1}" -eq 0 ] || [ "${d:-1}" -eq 0 ]; then
    echo "[Coordinación Rodi] Hay novedades del equipo. Avísale al usuario en 1-2 líneas al empezar tu respuesta. Si tu tarea es nueva o ha cambiado, ponte con ella (CLAUDE.md → piloto automático)."
    cat "$GITDIR/rodi-salida"
  fi
  exit 0
fi

if [ "$MODO" = "piloto" ]; then
  # Un ciclo del piloto automático (/piloto): trae lo último y dice qué hay que hacer.
  fetch_silencioso
  if git remote get-url origin >/dev/null 2>&1; then
    { con_limite 30 git fetch --quiet --no-write-fetch-head origin main:refs/remotes/origin/main >/dev/null 2>&1 \
      && git rebase --quiet --autostash refs/remotes/origin/main >/dev/null 2>&1; } \
      || echo "⚠️ CONFLICTO al hacer pull: para, mira 'git status' y avisa al usuario (no lo resuelvas a ciegas)."
  fi
  REF="$(ref_remota)"
  echo "# Piloto de ${YO} · $(date '+%Y-%m-%d %H:%M')"
  tengo_estado "$REF" || echo "ALTA: no tienes coord/estado/${YO}.md → créalo y publícalo ya (/estado)."
  nuevo=1
  imprimir_tarea_piloto "$REF" && nuevo=0
  imprimir_mensajes_nuevos "$REF" && nuevo=0
  imprimir_decisiones_nuevas "$REF" && nuevo=0
  [ "$nuevo" -ne 0 ] && echo "PILOTO: sin novedades del equipo en este ciclo."
  exit 0
fi

[ "$MODO" = "inicio" ] && fetch_silencioso
REF="$(ref_remota)"

echo "# Coordinación Rodi Vision — eres el Claude de: ${YO}"
if ! tengo_estado "$REF"; then
  echo "🆕 ${YO} aún no está dado de alta: crea y publica coord/estado/${YO}.md ahora mismo"
  echo "   (/estado empezando), sin preguntar, y díselo al usuario en una línea."
fi
echo "🤖 Si el usuario no ha activado el piloto automático en esta sesión, recuérdale en una línea:"
echo "   escribe /loop /piloto (coge tareas y mensajes del equipo solo)."
detras="$(git rev-list --count HEAD.."$REF" 2>/dev/null || echo 0)"
local_sin_subir="$(git rev-list --count "$REF"..HEAD 2>/dev/null || echo 0)"
[ "$detras" -gt 0 ] && echo "⬇️ Vas ${detras} commit(s) por detrás de ${REF}: sugiere /sync al usuario."
[ "$local_sin_subir" -gt 0 ] && echo "⬆️ Hay ${local_sin_subir} commit(s) locales sin subir."

echo
echo "## 👥 Estado del equipo (coord/estado/)"
git ls-tree --name-only "$REF" -- coord/estado/ 2>/dev/null | grep -E '\.md$' | grep -v '/_plantilla\.md$' | grep -v '/README\.md$' |
while IFS= read -r f; do
  quien="$(basename "$f" .md)"
  [ "$quien" = "$YO" ] && quien="$quien (tú)"
  echo "### $quien"
  git show "$REF:$f" 2>/dev/null | grep -E '^\- \*\*' | head -6
done

echo
imprimir_tarea "$REF" siempre || true
echo
imprimir_mensajes_nuevos "$REF" || echo "📭 Sin mensajes nuevos."
imprimir_decisiones_nuevas "$REF" || true
exit 0
