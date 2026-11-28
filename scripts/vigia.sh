#!/usr/bin/env bash
# Vigía de orq: cada 60 s mira origin/main (sin tocar el árbol de trabajo) y emite UNA línea
# por evento que exige actuar: rol LIBRE, BLOQUEO nuevo, MENSAJE para orq o ESTADO sin latido.
# Uso (Monitor de Claude): bash scripts/vigia.sh
set -u
cd "$(dirname "$0")/.." || exit 1
ROLES="n12 n3 n3data app"
declare -A prev_libre prev_bloq
prev_msgs=""
primera=1
while true; do
  git fetch --quiet origin main 2>/dev/null || { sleep 60; continue; }
  REF=origin/main
  for r in $ROLES; do
    est="$(git show "$REF:coord/estado/$r.md" 2>/dev/null)" || continue
    ahora="$(echo "$est" | grep -m1 -- '- \*\*Ahora:\*\*')"
    libre=0; echo "$ahora" | grep -qiE '\blibre\b|tarea terminada|todo hecho' && libre=1
    bloq="$(echo "$est" | grep -m1 -- '- \*\*Bloqueado por:\*\*' | sed 's/.*Bloqueado por:\*\* *//')"
    echo "$bloq" | grep -qiE '^(nada|—|-|ninguno)\.?$' && bloq=""
    if [ "$primera" = 0 ]; then
      [ "$libre" = 1 ] && [ "${prev_libre[$r]:-0}" = 0 ] && echo "LIBRE $r: ${ahora#*Ahora:** }"
      [ -n "$bloq" ] && [ "$bloq" != "${prev_bloq[$r]:-}" ] && echo "BLOQUEO $r: $bloq"
    fi
    prev_libre[$r]=$libre; prev_bloq[$r]="$bloq"
  done
  msgs="$(git ls-tree --name-only "$REF" coord/buzon/orq/ 2>/dev/null | sort)"
  if [ "$primera" = 0 ]; then
    comm -13 <(echo "$prev_msgs") <(echo "$msgs") | grep -v '^$' | while read -r m; do
      echo "MENSAJE para orq: $m"
    done
  fi
  prev_msgs="$msgs"
  primera=0
  sleep 60
done
