# Tarea de diseno — Rediseño visual de la web (la app del móvil)

- **Asignada por:** orq · **Fecha:** 2026-11-28 16:35 · **Revisión:** 2
- **Próximo punto de control:** 19:00 (enseñar a Isaac la app rediseñada en el móvil)

## Objetivo
Que la web de la app (`app/`, React + Vite, se usa en el móvil) **se vea y se sienta excelente**: es lo que
ve el jurado (20 % utilidad real, 10 % presentación) y Rodi valora la **UX del mecánico que recepciona el
coche** (D-013). Estilo Rodi: amarillo / antracita. La lógica ya funciona: tú haces la capa visual.

## Reparto con `app` (Didac) — importante
- **Tuyo:** `app/src/styles.css` y una carpeta nueva `app/src/ui/` (componentes visuales: botones, tarjetas,
  semáforo, cabecera, pasos, iconos, transiciones) + tokens de diseño (colores, tipografía, espaciado).
- **De `app`:** flujos, llamadas al backend, estado y textos (`App.tsx`, `api.ts`, `captura*`, `ficha*`,
  `salida*`, `i18n.ts`…). Si para aplicar tu diseño hay que tocar sus archivos, **mensaje a `app` antes**
  con el cambio concreto (`bash scripts/mensaje.sh app`), o propónselo como parche pequeño. No rompas flujos.

## Primera acción (< 10 min)
Arranca la app (`cd app && npm ci && npm run dev`, abre http://localhost:5173; con `npm run dev:mock` va con
datos de ejemplo) y recorre el flujo entero. Propón a Isaac en el chat **3 cambios de mayor impacto** y una
dirección visual (paleta, tipografía, 1 pantalla de ejemplo). Puedes enseñar la propuesta como artefacto
de diseño (Artifact → `quickstart` con `intent: "design"`). Con su ok, implementa.

## Prioridades
1. Pantallas que se verán en la demo: inicio de recepción, captura guiada del N3 (moneda, D-013) con la
   imagen anotada, resultado por rueda con semáforo, informe para el cliente, ficha de daños.
2. Móvil primero (≈ 400 px), botones grandes, una mano, legible al sol, progreso ⏳/✅ por paso (D-017).
3. Coherencia: un solo sistema (tokens) en toda la app; sin librerías pesadas nuevas sin hablarlo.
4. Accesible: contraste AA, tamaños táctiles ≥ 44 px.

## Lee solo esto
`docs/RETO.md` (Evaluación), `docs/DECISIONS.md` (D-013, D-014, D-017), `nivel3/protocolo/PROTOCOLO.md` §1b,
`docs/DEMO.md`, `app/README.md`.

## Hecho cuando
- [ ] Dirección visual aprobada por Isaac
- [ ] Tokens + componentes en `app/src/ui/` y aplicados en las pantallas de la demo
- [ ] `npm run build` sin errores y flujo probado en el móvil (con `app`)
- [ ] Estado publicado en `coord/estado/diseno.md`

## Necesitas de tu humano
Isaac: aprobar la dirección visual y probar en su móvil.

## Fuera de alcance
La presentación de la demo, lógica de negocio, backend.

## Cómo trabajas
No corras `/loop /piloto`: trabajas con Isaac en directo. Commits pequeños con prefijo `app:` y solo tus
rutas (`bash scripts/publicar.sh "app: …" app/src/ui app/src/styles.css`). Lee tu buzón antes de cada commit.
