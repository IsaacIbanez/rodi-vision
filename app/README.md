# app/

- **Dueño:** `app`
- **Qué va aquí:** Web móvil (Vite + React): asistente guiado DI, DD, TI, TD, 360°, con entrada manual en cada paso.
- **Contrato:** Habla solo con el backend (docs/CONTRATOS.md → Backend).
- Para tocar esta carpeta sin ser el dueño: `/mensaje app` antes.

## Cómo se ejecuta
**Demo (un solo proceso):** el backend sirve la app compilada desde `app/dist`.
```bash
cd app && npm install && npm run build && cd ..
uvicorn backend.main:app --host 0.0.0.0 --port 8000
npx -y cloudflared tunnel --url http://localhost:8000   # URL https para el móvil (la cámara la necesita)
```
**Desarrollo:** `cd app && npm run dev` (Vite en :5173, `/api` → backend :8000 por proxy) y el túnel a :5173.
**Sin backend:** `npm run dev:mock` (respuestas de ejemplo de docs/CONTRATOS.md).

## Qué hace
- Asistente: matrícula → DI/DD/TI/TD (foto del flanco → N2, foto de la banda → N3) → vuelta 360° (N5) → informe (N4).
- Cada dato se puede corregir a mano; la medida escrita se valida en vivo con N1. Muestra `confianza` y `origen`.
- Control de calidad de foto en el móvil (oscura / quemada / borrosa → "repite").
- Vuelta 360° grabada en la app a 720p y 2,5 Mbit/s (máx. 40 s), o con la cámara nativa.
- Ficha de entrada: silueta con daños numerados y foto de cada daño (fotograma del vídeo).
- Informe para el cliente (estilo Rodi), imprimible y por enlace/QR (el informe va comprimido en la URL).
- Catalán por defecto, castellano con el botón ES/CA. Cronómetro visible (objetivo < 3 min).
- Si el backend falla o tarda, el flujo sigue: errores visibles, tiempos máximos y entrada manual.

## Archivos
`src/api.ts` (único acceso al backend + mock) · `src/App.tsx` (pasos) · `src/ficha.tsx` (N5) ·
`src/grabadora.tsx` · `src/calidad.ts` · `src/enlace.ts` (QR) · `src/i18n.ts` · `src/reglas.ts` (semáforo).
