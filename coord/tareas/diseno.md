# Tarea de diseno — Rediseño visual de la web (la app del móvil)

- **Asignada por:** orq · **Fecha:** 2026-11-28 16:35 · **Revisión:** 3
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

## Dónde se diseña: en Claude Design (obligatorio)
Todo el diseño se hace **en Claude Design**, con la herramienta Artifact:
1. **Sistema de diseño Rodi Vision** (colores amarillo/antracita, tipografía, espaciado, botones, tarjetas,
   semáforo, pasos ⏳/✅): Artifact → `quickstart` con `intent: "other"` y créalo desde el tipo
   *Design System* que te ofrezca.
2. **Pantallas de la web** (móvil, ≈ 400 px) usando ese sistema: Artifact → `quickstart` con
   `intent: "design"` → tipo *Design*. Una por pantalla de la demo (ver Prioridades), enlazadas como
   prototipo navegable.
3. Pega los **enlaces** de ambos en `docs/DEMO.md` (sección "Diseño") y enséñaselos a Isaac.
Solo cuando Isaac apruebe el diseño en Claude Design, lo pasas al código (`app/src/ui/` + `styles.css`),
fiel a lo diseñado.

## Primera acción (< 10 min)
Arranca la app (`cd app && npm ci && npm run dev:mock`, abre http://localhost:5173) y recorre el flujo
entero para ver qué existe. Después, en Claude Design, crea el sistema de diseño y la primera pantalla
(inicio de recepción) y enséñaselos a Isaac antes de seguir con el resto.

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
- [ ] Sistema de diseño y pantallas hechos en Claude Design, enlaces en `docs/DEMO.md`
- [ ] Diseño aprobado por Isaac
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
