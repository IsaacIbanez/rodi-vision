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
  con_limite 10 git fetch --quiet origin main >/dev/null 2>&1 || true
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
