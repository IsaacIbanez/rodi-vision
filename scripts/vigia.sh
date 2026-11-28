#!/usr/bin/env bash
# orq's watcher: every 60 s it looks at origin/main (without touching the working tree) and emits ONE line
# per event that needs action: FREE role, new BLOCK, MESSAGE for orq or STATUS without heartbeat.
# Usage (Claude Monitor): bash scripts/vigia.sh
set -u
cd "$(dirname "$0")/.." || exit 1
ROLES="n12 n3 n3data app diseno tof"
declare -A prev_libre prev_bloq
prev_msgs=""
primera=1
while true; do
  git fetch --quiet --no-write-fetch-head origin main:refs/remotes/origin/main 2>/dev/null || { sleep 60; continue; }
  REF=origin/main
  for r in $ROLES; do
    est="$(git show "$REF:coord/estado/$r.md" 2>/dev/null)" || continue
    ahora="$(echo "$est" | grep -m1 -- '- \*\*Ahora:\*\*')"
    libre=0; echo "$ahora" | grep -qiE '\blibre\b|\bfree\b|\bidle\b|tarea terminada|todo hecho' && libre=1
    bloq="$(echo "$est" | grep -m1 -- '- \*\*Bloqueado por:\*\*' | sed 's/.*Bloqueado por:\*\* *//')"
    echo "$bloq" | grep -qiE '^(nada|—|-|ninguno|nothing|none|no|n/a)\.?$' && bloq=""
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
  # Board (D-018): few free tasks or taken ones without progress → orq has to act
  libres=0; estancadas=""
  for t in $(git ls-tree --name-only "$REF" coord/tablero/ 2>/dev/null | grep 'T-[0-9]*\.md$'); do
    c="$(git show "$REF:$t" 2>/dev/null)"
    e=$(echo "$c" | grep -m1 -- '- \*\*Estado:\*\*' | sed 's/.*Estado:\*\* *//')
    [ "$e" = "libre" ] && libres=$((libres+1))
    if [ "$e" = "cogida" ]; then
      d=$(echo "$c" | grep -m1 -- '- \*\*Desde:\*\*' | sed 's/.*Desde:\*\* *//' | cut -c1-16)
      td=$(date -d "$d" +%s 2>/dev/null || echo 0)
      [ $(( ($(date +%s) - td) / 60 )) -gt 120 ] && estancadas="$estancadas $(basename "$t" .md)"
    fi
  done
  if [ "$primera" = 0 ]; then
    [ "$libres" -le 2 ] && [ "${prev_libres:-9}" -gt 2 ] && echo "TABLERO casi vacío: $libres tareas libres (crea más)"
    [ -n "$estancadas" ] && [ "$estancadas" != "${prev_est:-}" ] && echo "TABLERO cogidas > 2 h:$estancadas (¿liberar?)"
  fi
  prev_libres=$libres; prev_est="$estancadas"
  primera=0
  sleep 60
done
