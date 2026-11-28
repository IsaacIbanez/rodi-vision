#!/usr/bin/env bash
# Tablero común de tareas (D-018). Cualquier Claude puede coger cualquier tarea libre; el "candado" es el
# campo **Toca** (rutas): no puede haber dos tareas cogidas que toquen las mismas rutas.
#
#   bash scripts/tarea.sh lista                 # todas las tareas no hechas
#   bash scripts/tarea.sh mias                  # las que tengo cogidas
#   bash scripts/tarea.sh siguiente             # coge la mejor tarea libre para mí (prioridad + afinidad)
#   bash scripts/tarea.sh coger T-003           # coge una concreta
#   bash scripts/tarea.sh soltar T-003 ["motivo"]   # la devuelve al tablero (p. ej. bloqueada)
#   bash scripts/tarea.sh hecha T-003           # la marca hecha
#   bash scripts/tarea.sh nueva "Título" <prio 1-3> "<afinidad>" "<rutas que toca>" ["T-001 T-002"]
#       (afinidad "solo diseno" = reservada; "n3, n12" = preferente, cualquiera puede)
#       → crea Y PUBLICA coord/tablero/T-NNN.md (número reservado); luego edita "Qué" y "Hecho cuando" y publícalo.
set -u
. "$(dirname "$0")/_comun.sh" || exit 1
DIR=coord/tablero
mkdir -p "$DIR"

campo() { grep -m1 -- "- \*\*$2:\*\*" "$1" 2>/dev/null | sed "s/.*\*\*$2:\*\* *//"; }
poner() { # archivo campo valor (sin Python: en algunos Windows `python` es el alias de la Store)
  local f="$1" c="$2" v="$3"
  grep -q -- "- \*\*$c:\*\*" "$f" || return 1
  sed -i "s|^- \*\*$c:\*\*.*|- **$c:** $v|" "$f"
  [ "$(campo "$f" "$c")" = "$v" ] || { echo "❌ No se pudo escribir $c en $f" >&2; return 1; }
}
rutas() { campo "$1" Toca | tr ',' '\n' | sed 's/`//g; s/^ *//; s/ *$//; s#/\*\*$##; s#/\*$##; s#/$##' | grep -v '^$' | grep -v '^—$'; }
solapan() { # a b → 0 si una ruta es prefijo de la otra
  local a="$1" b="$2"
  [ "$a" = "$b" ] && return 0
  case "$a/" in "$b/"*) return 0;; esac
  case "$b/" in "$a/"*) return 0;; esac
  return 1
}
choque() { # archivo-tarea → imprime la tarea cogida con la que choca (si hay)
  local t="$1" otra r1 r2
  for otra in "$DIR"/T-*.md; do
    [ "$otra" = "$t" ] && continue
    [ "$(campo "$otra" Estado)" = "cogida" ] || continue
    while read -r r1; do
      while read -r r2; do
        solapan "$r1" "$r2" && { echo "$(basename "$otra" .md) ($(campo "$otra" Quién): $r2)"; return 0; }
      done < <(rutas "$otra")
    done < <(rutas "$t")
  done
  return 1
}
deps_ok() {
  local d
  for d in $(campo "$1" "Depende de" | tr ',' ' ' | grep -oE 'T-[0-9]+'); do
    [ "$(campo "$DIR/$d.md" Estado)" = "hecha" ] || return 1
  done
  return 0
}
reservada_para_otro() { # Afinidad "solo diseno, app" → solo esos roles pueden cogerla
  local a; a=$(campo "$1" Afinidad)
  case "$a" in solo*) echo "$a" | grep -qw -- "$YO" && return 1; return 0;; esac
  return 1
}
sincronizar() { traer_main; }
publicar_tarea() { # archivo mensaje → push atómico; si otro llegó antes, deshace y devuelve 1
  local f="$1" msg="$2"
  git add -- "$f" && git commit --quiet -m "$msg" -- "$f" || return 1
  if git push --quiet origin HEAD:main 2>/dev/null; then return 0; fi
  # Alguien publicó antes: deshacer mi commit (sin tocar nada más) y traer lo suyo.
  git reset --quiet --soft HEAD~1 && git restore --staged -- "$f" && git checkout -- "$f"
  sincronizar
  return 1
}

cmd="${1:-lista}"; shift || true
case "$cmd" in
  lista|mias)
    sincronizar
    printf '%-6s %-8s %-8s %-4s %-14s %s\n' ID ESTADO QUIÉN PRIO AFINIDAD TÍTULO
    for f in "$DIR"/T-*.md; do
      [ -f "$f" ] || continue
      e=$(campo "$f" Estado); q=$(campo "$f" Quién)
      [ "$e" = "hecha" ] && continue
      [ "$cmd" = "mias" ] && [ "$q" != "$YO" ] && continue
      extra=""; [ "$e" = "libre" ] && ! deps_ok "$f" && extra=" (espera dependencias)"
      printf '%-6s %-8s %-8s %-4s %-14s %s%s\n' "$(basename "$f" .md)" "$e" "${q:-—}" "$(campo "$f" Prioridad | cut -c1)" \
        "$(campo "$f" Afinidad | cut -c1-14)" "$(head -1 "$f" | sed 's/^# T-[0-9]* · //')" "$extra"
    done ;;
  coger)
    id="${1:?Falta el id (T-NNN)}"; f="$DIR/$id.md"
    for intento in 1 2; do
      sincronizar
      [ -f "$f" ] || { echo "No existe $id"; exit 1; }
      e=$(campo "$f" Estado)
      [ "$e" = "libre" ] || { echo "❌ $id no está libre (estado: $e, $(campo "$f" Quién))"; exit 1; }
      deps_ok "$f" || { echo "❌ $id espera dependencias: $(campo "$f" "Depende de")"; exit 1; }
      reservada_para_otro "$f" && { echo "❌ $id está reservada: $(campo "$f" Afinidad)"; exit 1; }
      mias=$(grep -l -- "- \*\*Quién:\*\* $YO\$" "$DIR"/T-*.md 2>/dev/null | xargs -r grep -l -- "- \*\*Estado:\*\* cogida" | wc -l)
      [ "$mias" -ge 2 ] && [ "${RODI_FORZAR:-}" != "1" ] && { echo "❌ Ya tienes $mias tareas cogidas (máx. 2, D-018): acaba o suelta una antes."; exit 1; }
      if c=$(choque "$f"); then echo "❌ $id choca con $c: elige otra"; exit 1; fi
      poner "$f" Estado cogida && poner "$f" Quién "$YO" && poner "$f" Desde "$(date '+%Y-%m-%d %H:%M')"         || { git checkout -- "$f"; echo "❌ No se pudo marcar $id (no se ha publicado nada)"; exit 1; }
      if publicar_tarea "$f" "coord: $YO coge $id"; then echo "✅ $id es tuya. Toca solo: $(campo "$f" Toca)"; exit 0; fi
      echo "Otro Claude publicó a la vez; reintento…"
    done
    echo "❌ No se pudo coger $id (¿la cogió otro?). Prueba otra."; exit 1 ;;
  siguiente)
    sincronizar
    mejor=""; mejor_p=9
    for f in "$DIR"/T-*.md; do
      [ "$(campo "$f" Estado)" = "libre" ] || continue
      deps_ok "$f" || continue
      reservada_para_otro "$f" && continue
      choque "$f" >/dev/null && continue
      p=$(campo "$f" Prioridad | grep -oE '^[0-9]' || echo 3)
      echo "$(campo "$f" Afinidad)" | grep -qw -- "$YO" && p=$(( p * 10 - 5 )) || p=$(( p * 10 ))
      if [ -z "$mejor" ] || [ "$p" -lt "$mejor_p" ]; then mejor="$(basename "$f" .md)"; mejor_p=$p; fi
    done
    [ -n "$mejor" ] || { echo "No hay tareas libres para ti ahora (todas cogidas, bloqueadas o chocan). Avisa a orq: pon 'libre' en tu estado."; exit 2; }
    exec bash "$0" coger "$mejor" ;;
  soltar|hecha)
    id="${1:?Falta el id}"; f="$DIR/$id.md"; sincronizar
    [ "$(campo "$f" Quién)" = "$YO" ] || [ "$YO" = "orq" ] || { echo "❌ $id no es tuya"; exit 1; }
    if [ "$cmd" = "hecha" ]; then poner "$f" Estado hecha || exit 1
    else poner "$f" Estado libre && poner "$f" Quién "—" || exit 1; [ -n "${2:-}" ] && printf '\n- %s (%s): soltada — %s\n' "$(date '+%H:%M')" "$YO" "$2" >> "$f"; fi
    bash "$(dirname "$0")/publicar.sh" "coord: $YO $cmd $id" "$f" ;;
  nueva)
    titulo="${1:?Falta el título}"; prio="${2:-2}"; afin="${3:-cualquiera}"; toca="${4:?Falta Toca (rutas)}"; dep="${5:-—}"
    # Atómico: elige número, publica la tarea vacía al momento; si otro Claude usó ese número, renumera.
    for intento in 1 2 3 4; do
      sincronizar
      n=$(ls "$DIR"/T-*.md 2>/dev/null | grep -oE 'T-[0-9]+' | sed 's/T-//' | sort -n | tail -1); n=$(( 10#${n:-0} + 1 ))
      id=$(printf 'T-%03d' "$n"); f="$DIR/$id.md"
      cat > "$f" <<EOF2
# $id · $titulo
- **Estado:** libre
- **Quién:** —
- **Desde:** —
- **Prioridad:** $prio
- **Afinidad:** $afin
- **Toca:** $toca
- **Depende de:** $dep
- **Creada por:** $YO · $(date '+%Y-%m-%d %H:%M')

## Qué
(describe la tarea)

## Hecho cuando
- [ ] …
EOF2
      git add -- "$f" && git commit --quiet -m "coord: $YO crea $id" -- "$f" || exit 1
      if git push --quiet origin HEAD:main 2>/dev/null; then echo "$f"; exit 0; fi
      git reset --quiet --soft HEAD~1; git restore --staged -- "$f"; rm -f "$f"
    done
    echo "❌ No se pudo crear la tarea (demasiados choques); reintenta." >&2; exit 1 ;;
  *) sed -n '2,13p' "$0"; exit 1 ;;
esac
