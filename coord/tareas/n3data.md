# Tarea de n3data — Fase 1: conseguir el profundímetro y una sesión de captura para N2, N3 y N5

- **Asignada por:** orq · **Fecha:** 2026-11-28 15:15 · **Revisión:** 3
- **Próximo punto de control:** 16:30 (¿hay datos reales?) · 17:30 revisión

## Objetivo
Que esta tarde existan **datos reales** para los tres niveles que hoy no se pueden medir:
banda con mm reales (N3, 300 pts + desempate), flancos etiquetados (N2) y un vídeo 360° (N5).
Sin datos reales no sabemos nuestro error: es lo más valioso que puede hacer el equipo ahora.

## Primera acción (< 10 min)
Dile a Nil, lo primero y en 3 líneas: **la FAQ oficial de Rodi dice que podemos usar "los
neumáticos y el profundímetro de la sala"** (`docs/RETO.md` → FAQ). Que vaya ahora al stand/equipo
de Rodi y lo pida prestado (y pregunte #2 y #3 de `docs/PREGUNTAS_RODI.md` de paso). Apunta la
respuesta en `docs/PREGUNTAS_RODI.md`.

## Plan B, en este orden, si Rodi no lo tiene
1. Comprar un medidor de dibujo (2-5 €) o un pie de rey con sonda de profundidad (~10 €) en una
   gasolinera, tienda de recambios o ferretería cercana.
2. Palillo/clip + regla milimetrada (anotar precisión ±0,5 mm en `notas`).
No dediques tiempo a buscar datasets públicos: casi ninguno trae mm por zona y no se parecen a
las fotos de prueba de Rodi.

## La sesión de captura (con Nil, en el parking o en la sala)
Por cada coche/neumático (objetivo: ≥ 6 neumáticos hoy, con desgaste variado):
- **N3**: mm reales interior/centro/exterior ×2 + fotos de banda según `PROTOCOLO.md` →
  `data/propio/nivel3/` + `medidas.csv` (como en la rev. 1).
- **N2**: 1 foto del flanco donde se lea el código + el código real tecleado →
  `data/propio/nivel2/` + `etiquetas.csv` (formato: pregúntale a `n12`, que tiene `nivel2/evaluar.py`).
- **N5**: 1 vídeo de 30 s dando la vuelta a un coche con algún daño visible, y la lista real de
  daños (pieza, lado) → `data/propio/nivel5/`.
Comparte N2 y N5 con `n12` (otro portátil: Drive privado / USB, nunca git) y avísale.

## Hecho cuando
- [ ] Respuesta de Rodi sobre el profundímetro (y #2, #3) apuntada
- [ ] ≥ 6 neumáticos con mm reales + fotos; `n3` avisado y `validar_dataset.py` en verde
- [ ] ≥ 6 flancos etiquetados y 1 vídeo 360° con su lista de daños, entregados a `n12`
- [ ] Estado y latido publicados en cada criterio

## Necesitas de tu humano
Nil: ir a Rodi, la sesión de captura (~45 min) y subir los archivos a la carpeta compartida.

## Si acabas antes
1. Más neumáticos gastados (< 3 mm). 2. Fotos malas a propósito. 3. `PROTOCOLO.md` final.

## Dependencias
`n3` (dataset N3), `n12` (dataset N2/N5: formato de `etiquetas.csv`).

---
Este brief lo coge tu piloto automático (`/loop /piloto`) en cuanto se publica: no hace falta
que nadie te lo diga. Si algo está mal o es imposible, no lo cambies: mensaje a `orq` explicando por qué.
