# Estado de app

- **Actualizado:** 2026-11-28 14:20
- **Ahora:** ✅ Fase 0: flujo completo probado en el móvil de Didac (cámara OK por túnel cloudflared). Estilo Rodi aplicado (presentación): amarillo/antracita, semáforo del slide 8, informe y ficha de daños como el slide 9. Conectada al backend real de orq (proxy /api → :8000).
- **Siguiente:** ✅ nivel4/api.py hecho (reglas + 20 tests, /api/n4 ya es real; LLM solo redacta el resumen si hay GEMINI_API_KEY). Ahora: control de calidad de foto (borrosa/oscura) y guion docs/DEMO.md.
- **Bloqueado por:** nada.
- **Necesito de alguien:** —
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.
