# Tarea de app — Fase 1: producto de demo (< 3 min), entrada/salida y demo de reserva

- **Asignada por:** orq · **Fecha:** 2026-11-28 14:30 · **Revisión:** 4
- **Próximo punto de control:** 17:30

## Objetivo
Que la app gane el 20 % de "utilidad real" y el 10 % de presentación: un recepcionista sin
formación hace la recepción completa en < 3 min, el cliente entiende su informe, y el jurado ve
el extra de Rodi (comparar entrada y salida). Fase 0 y N4 están hechos: no rehacer.

## Primera acción (< 10 min)
Cronometra con Didac una recepción completa en el móvil (4 neumáticos + vuelta 360° + informe)
con el backend real y apunta en `docs/IDEAS.md` (Producto): tiempo total y los 3 pasos más lentos.

## Mientras llega el material (D-010)
Tu trabajo no depende de datos: sigue con el brief. Tu material es la fila 8 de
`docs/MATERIAL.md` (móvil de la demo) y la fila 7 para Didac (`GEMINI_API_KEY` en su `.env`):
pídeselo a Didac en tu próxima respuesta si aún no está. Endpoint nuevo disponible:
`POST /api/n5/comparar` (ver CONTRATOS → Backend).

## NUEVO (D-013 y D-014) — dentro del alcance del reto
1. **Captura guiada del N3** para el mecánico: los pasos de `PROTOCOLO.md` (de `n3data`) en pantalla, con
   ejemplo visual, y al acabar la imagen anotada de `n3` (`anotada`) con los mm por zona y su explicación.
   Es lo que Rodi va a juzgar en vivo en el N3.
2. **N2 con dos motores**: selector o comparativa "OCR local (sin internet, 0 €)" vs. "modelo barato",
   mostrando `motor_usado` y `coste_estimado_eur` que devuelve el backend.

## Lee solo esto
- `docs/CONTRATOS.md` → "Nivel 4" (campo opcional `idioma`) y "Nivel 5"
- `docs/DECISIONS.md` → D-007 (Gemini), D-008 (latido)
- `docs/RETO.md` → "Evaluación" y "Nivel 4 y 5"

## Entrega (contrato)
- Recepción en < 3 min medidos: recortar pasos, valores por defecto, autoavance, el semáforo
  y los avisos de "repite la foto" visibles al momento.
- **Entrada/salida**: guardar la ficha de entrada (en el navegador o el backend) y, en la salida,
  grabar otra vuelta y marcar los daños nuevos ("este rayón no estaba"). Si `n12` publica
  `nivel5.api.comparar`, úsalo; si no, compara por lado + pieza.
- Informe para el cliente pulido (ca/es): tabla de 4 neumáticos, semáforo, recomendaciones,
  presupuesto orientativo opcional, QR.
- `docs/DEMO.md` v1: guion de 5-10 min (minuto a minuto), quién habla, qué coche/neumático, y
  plan B si falla la red o el LLM (entrada manual + datos de ejemplo).

## Hecho cuando
- [ ] Recepción completa cronometrada < 3 min (apuntado en IDEAS)
- [ ] Flujo entrada/salida funcionando con 2 vídeos
- [ ] `DEMO.md` v1 y un **vídeo de reserva** de la demo grabado (fuera de git, avisa dónde está)
- [ ] Estado y latido publicados en cada criterio

## Necesitas de tu humano
Didac: hacer el cronometraje en el móvil, grabar el vídeo de reserva, `GEMINI_API_KEY` en el `.env`
de su portátil (el backend de la demo corre ahí) y decir qué móvil se usará en la demo.

## Si acabas antes
1. PWA instalable (icono en el móvil) y modo sin conexión para la entrada manual.
2. Firma del cliente en la ficha de entrada.
3. Pantalla "taller": lista de vehículos del día con su semáforo.

## Fuera de alcance
Lógica de los niveles 1, 2, 3 y 5. Login, base de datos real, app nativa.

## Dependencias
- `n12`: lista de piezas del N5 y, si llega, `comparar`.
- `orq`: backend; si necesitas un endpoint nuevo (p. ej. guardar fichas), mensaje a `orq`.

---
Este brief lo coge tu piloto automático (`/loop /piloto`) en cuanto se publica: no hace falta
que nadie te lo diga. Si algo está mal o es imposible, no lo cambies: mensaje a `orq` explicando por qué.
