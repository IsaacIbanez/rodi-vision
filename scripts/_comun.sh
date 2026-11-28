#!/usr/bin/env bash
# Funciones compartidas por los scripts de coordinación. Compatible con bash 3.2 (macOS).

RAIZ="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
cd "$RAIZ" || exit 0
GITDIR="$(git rev-parse --absolute-git-dir)"
YO="${RODI_YO:-}"
export GIT_TERMINAL_PROMPT=0

# Ejecuta un comando con límite de tiempo si existe `timeout` (Linux) o `gtimeout` (macOS + coreutils).
con_limite() {
  local seg="$1"; shift
  if command -v timeout >/dev/null 2>&1; then timeout "$seg" "$@"
  elif command -v gtimeout >/dev/null 2>&1; then gtimeout "$seg" "$@"
  else "$@"; fi
}

# Referencia desde la que leer lo que han subido los demás.
ref_remota() {
  if git rev-parse --verify --quiet origin/main >/dev/null; then echo origin/main; else echo HEAD; fi
}

fetch_silencioso() {
  git remote get-url origin >/dev/null 2>&1 || return 0
  con_limite 10 git fetch --quiet --no-write-fetch-head origin main:refs/remotes/origin/main >/dev/null 2>&1 || true
}

# Lista los mensajes (en REF) dirigidos a mí o a todos, que no he enviado yo.
mensajes_para_mi() {
  local ref="$1"
  git ls-tree -r --name-only "$ref" -- "coord/buzon/$YO" "coord/buzon/todos" 2>/dev/null \
    | grep -E '\.md$' | grep -v '/README\.md$' | grep -v -- "-de-${YO}\.md$" || true
}

VISTOS="$GITDIR/rodi-mensajes-vistos"
DEC_VISTAS="$GITDIR/rodi-decisiones-vistas"
touch "$VISTOS" 2>/dev/null || true

# Imprime mensajes nuevos (no vistos) y los marca como vistos. Devuelve 0 si había alguno.
imprimir_mensajes_nuevos() {
  local ref="$1" hubo=1 f
  while IFS= read -r f; do
    [ -z "$f" ] && continue
    grep -qxF "$f" "$VISTOS" 2>/dev/null && continue
    if [ "$hubo" -ne 0 ]; then echo "## 📬 Mensajes nuevos para ${YO}"; hubo=0; fi
    echo "--- ${f}"
    git show "$ref:$f" 2>/dev/null | head -40
    echo "$f" >> "$VISTOS"
  done <<EOF
$(mensajes_para_mi "$ref")
EOF
  return $hubo
}

TAREA_VISTA="$GITDIR/rodi-tarea-vista"

# Imprime mi tarea (coord/tareas/$YO.md).
#   modo "siempre": la imprime si existe (y la marca como vista).
#   modo "si-cambia": solo si es nueva o ha cambiado desde la última vez.
# Devuelve 0 si ha impreso algo.
imprimir_tarea() {
  local ref="$1" modo="$2" hash antes
  hash="$(git rev-parse --quiet --verify "$ref:coord/tareas/$YO.md" 2>/dev/null)" || {
    [ "$modo" = "siempre" ] && echo "## 📋 Tu tarea: ninguna asignada todavía (coord/tareas/$YO.md)."
    return 1; }
  antes="$(cat "$TAREA_VISTA" 2>/dev/null)"
  echo "$hash" > "$TAREA_VISTA"
  if [ "$modo" = "si-cambia" ] && [ "$hash" = "$antes" ]; then return 1; fi
  if [ "$modo" = "si-cambia" ]; then
    echo "## 📋 Tu tarea es nueva o ha cambiado (coord/tareas/$YO.md)"
  else
    echo "## 📋 Tu tarea (coord/tareas/$YO.md)"
  fi
  git show "$ref:coord/tareas/$YO.md" | head -80
  return 0
}

# Imprime las líneas añadidas a DECISIONS.md desde la última vez. Devuelve 0 si había.
imprimir_decisiones_nuevas() {
  local ref="$1" total antes
  total="$(git show "$ref:docs/DECISIONS.md" 2>/dev/null | wc -l | tr -d ' ')"
  [ -z "$total" ] && return 1
  antes="$(cat "$DEC_VISTAS" 2>/dev/null || echo 0)"
  echo "$total" > "$DEC_VISTAS"
  if [ "$antes" -eq 0 ] || [ "$total" -le "$antes" ]; then return 1; fi
  echo "## 🧭 Decisiones nuevas en docs/DECISIONS.md"
  git show "$ref:docs/DECISIONS.md" | tail -n "+$((antes + 1))"
  return 0
}

TAREA_PILOTO="$GITDIR/rodi-tarea-piloto"

# Para /piloto: imprime la tarea indicando si es NUEVA/CAMBIADA respecto al último ciclo
# del piloto (marca propia, independiente de la del hook). Devuelve 0 si es nueva/cambiada.
imprimir_tarea_piloto() {
  local ref="$1" hash antes
  hash="$(git rev-parse --quiet --verify "$ref:coord/tareas/$YO.md" 2>/dev/null)" || {
    echo "TAREA: ninguna asignada todavía (coord/tareas/$YO.md no existe)."; return 1; }
  antes="$(cat "$TAREA_PILOTO" 2>/dev/null)"
  echo "$hash" > "$TAREA_PILOTO"
  if [ "$hash" = "$antes" ]; then
    echo "TAREA: sin cambios desde el último ciclo (coord/tareas/$YO.md). Sigue con ella si no está hecha."
    return 1
  fi
  echo "TAREA: NUEVA O CAMBIADA → empieza/reajusta tu trabajo ya (coord/tareas/$YO.md):"
  git show "$ref:coord/tareas/$YO.md" | head -120
  return 0
}

# ¿Tengo archivo de estado publicado?
tengo_estado() {
  git cat-file -e "$1:coord/estado/$YO.md" 2>/dev/null
}

# Trae main y rebasa sin depender de FETCH_HEAD (dos fetch a la vez lo duplican y `git pull --rebase`
# falla con "Cannot rebase onto multiple branches").
traer_main() {
  git fetch --quiet --no-write-fetch-head origin main:refs/remotes/origin/main 2>/dev/null || return 1
  git rebase --quiet --autostash refs/remotes/origin/main >/dev/null 2>&1 || { git rebase --abort >/dev/null 2>&1; return 1; }
}
