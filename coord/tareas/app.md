# Tarea de app — Fase 0: asistente móvil con cámara y entrada manual

- **Asignada por:** orq · **Fecha:** 2026-11-28 13:30 · **Revisión:** 1
- **Próximo punto de control:** 14:30 (cierre Fase 0) · siguiente 17:30

## Objetivo
Una web móvil que guía al recepcionista (DI → DD → TI → TD → vuelta 360° → informe) en
< 3 min, funcionando de punta a punta con datos simulados y entrada manual en cada paso.
Después: nivel 4 (informe para el cliente, 200 puntos de jurado) y la ficha del nivel 5.

## Primera acción (< 10 min)
Crea el proyecto Vite + React + TS dentro de `app/` (conserva `app/README.md`), con una
pantalla con `<input type="file" accept="image/*" capture="environment">` que enseñe la foto
hecha, y ábrela en el móvil de Didac.

## Lee solo esto
- `docs/CONTRATOS.md` entero (es corto): JSON de cada nivel y endpoints del backend
- `docs/DECISIONS.md` → D-005 y D-006
- `docs/RETO.md` → "Nivel 4 y 5" y "Evaluación"

## Entradas
El backend real (`orq`) llega en la Fase 1. Hasta entonces, `app/src/api.ts` con un **mock**
que devuelve los JSON de ejemplo de CONTRATOS (activable con `VITE_MOCK=1`).

## Entrega (contrato)
- `app/`: Vite + React + TS. Todo acceso al backend pasa por `app/src/api.ts`
  (`POST /api/n1` … `/api/n5`), con `VITE_API_URL`.
- Por cada neumático: foto del flanco → datos (editables), fotos de banda → mm por zona
  (editables), semáforo de Rodi por color. Cada dato muestra `confianza` y `origen`.
- `nivel4/api.py` → `informe(vehiculo) -> dict` (Fase 1): las **reglas** deciden; el LLM solo redacta.

## Hecho cuando
- [ ] (Fase 0, antes de 14:30) Flujo completo navegable en el móvil con mock: 4 neumáticos +
      vídeo + pantalla de informe, con entrada manual en cada paso y cronómetro visible
- [ ] (Fase 0) Apuntado en `docs/IDEAS.md` (Producto): cómo se abre en el móvil (HTTPS/túnel)
      y qué ha fallado con la cámara
- [ ] (Fase 1) `nivel4.api.informe` con tests: semáforo (< 1,6 ilegal · 1,6–3 cambiar · 3–4
      planificar · > 4 correcto), edad DOT (> 5 años aviso, > 10 cambiar), diferencia en el
      mismo eje, medidas distintas entre ejes, desgaste irregular (bordes/centro/un lado)
- [ ] (Fase 1) Informe para el cliente (tabla de 4 neumáticos + recomendaciones, imprimible
      o por enlace/QR) y conexión al backend real
- [ ] Estado publicado en cada criterio

## Necesitas de tu humano
Pídeselo a Didac **ya**: Node 20+ instalado; probar en su móvil (para la cámara hace falta
HTTPS → `cloudflared tunnel --url http://localhost:5173` o `ngrok`); decir qué móviles habrá
en la demo. Y su opinión de diseño: que lo entienda alguien sin formación.

## Si acabas antes
1. Empezar `nivel4/api.py` (reglas + tests), que no depende de nadie.
2. Control de calidad al capturar (foto borrosa/oscura → "repite la foto").
3. Ficha de entrada del N5: silueta del coche desde arriba con daños numerados (con mock).
4. Guion de la demo (5-10 min) en `docs/DEMO.md`.

## Fuera de alcance
Lógica de los niveles 1, 2, 3 y 5 (llegan por el backend). Login, base de datos, app nativa.

## Dependencias
- `orq`: backend y cambios de contrato. Si un JSON no te sirve para la UI, mensaje a `orq`.
- `n12`: `nivel1.api` valida el texto que se meta a mano.

---
Este brief lo coge tu piloto automático (`/loop /piloto`) en cuanto se publica: no hace falta
que nadie te lo diga. Si algo está mal o es imposible, no lo cambies: mensaje a `orq` explicando por qué.
