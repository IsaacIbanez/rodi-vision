# Estado de app

- **Actualizado:** 2026-11-29 02:41
- **Latido:** 2026-11-29 02:41 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** ✅ T-168/T-172 real 3D reconstructions on Didac's RTX 3050 (sergi, elisenda, bea, angel; sergi + elisenda in the app's 3D tab). ✅ T-160, T-161, N2 81 %/65 % in docs. Free. App.tsx/ui being restyled by n12 (T-167): not touching them.
- **Siguiente:** ✅ 14 fotos reales de flanco de Didac en data/propio/nivel2 + etiquetas.csv (avisado n12). OCR local tras T-020/021: 3/3 medidas correctas a 0 € (4-8 s). Falta: probar T-007 en el móvil (Didac).
- **Bloqueado por:** laptop memory: servers and full pytest run cannot run in the background now.
- **Necesito de alguien:** Didac (tomorrow) → close heavy apps and restart backend + app + tunnel (or ask app to); new tunnel URL.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.
