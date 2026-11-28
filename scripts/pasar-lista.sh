#!/usr/bin/env bash
# Pase de lista (orq): ¿cada rol tiene su piloto vivo y en un clon propio? (D-008)
# Uso: bash scripts/pasar-lista.sh
set -u
. "$(dirname "$0")/_comun.sh" || exit 1
git pull --quiet --rebase --autostash origin main 2>/dev/null

ROLES="orq n12 n3 n3data app"
ahora=$(date +%s)
printf '%-7s %-8s %-6s %-14s %s\n' ROL LATIDO MIN CLON EQUIPO
declare -A visto
for r in $ROLES; do
  f="coord/estado/$r.md"
  if [ ! -f "$f" ]; then printf '%-7s %-8s %-6s %s\n' "$r" "—" "—" "❌ sin alta (no hay estado)"; continue; fi
  lat=$(grep -m1 -- '- \*\*Latido:\*\*' "$f" | sed 's/.*Latido:\*\* *//')
  if [ -z "$lat" ]; then
    act=$(grep -m1 -- '- \*\*Actualizado:\*\*' "$f" | sed 's/.*Actualizado:\*\* *//')
    printf '%-7s %-8s %-6s %s\n' "$r" "—" "—" "⚠️ sin latido (último estado: $act)"; continue
  fi
  fecha=$(echo "$lat" | cut -d'·' -f1 | sed 's/ *$//')
  clon=$(echo "$lat" | sed -n 's/.*clon \([^ ·]*\).*/\1/p')
  equipo=$(echo "$lat" | sed -n 's/.*equipo \([^ ·]*\).*/\1/p')
  t=$(date -d "$fecha" +%s 2>/dev/null || echo 0)
  min=$(( (ahora - t) / 60 ))
  aviso=""; [ "$min" -gt 30 ] && aviso=" ⚠️ bucle parado?"
  clave="$equipo/$clon"
  [ -n "${visto[$clave]:-}" ] && aviso="$aviso ❌ mismo clon que ${visto[$clave]}"
  visto[$clave]=$r
  printf '%-7s %-8s %-6s %-14s %s%s\n' "$r" "$(echo "$fecha" | cut -c12-16)" "$min" "$clon" "$equipo" "$aviso"
done
