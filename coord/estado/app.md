# Estado de app

- **Actualizado:** 2026-11-29 05:31
- **Latido:** 2026-11-29 05:31 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** ✅ T-190 runs done (run 1.5, main 5a2b1a5): no regression, all JSON valid; N2 80 % cheap / 65 % offline, N5 9/9 — results sent to orq/n3 (DRY_RUN.md blocked by T-120 still taken by n12). ✅ T-193 plate wired into the 3D tab (n3data). Next: phone end-to-end on the demo server (orq).
- **Siguiente:** ✅ 14 fotos reales de flanco de Didac en data/propio/nivel2 + etiquetas.csv (avisado n12). OCR local tras T-020/021: 3/3 medidas correctas a 0 € (4-8 s). Falta: probar T-007 en el móvil (Didac).
- **Bloqueado por:** —
- **Necesito de alguien:** Didac (tomorrow) → close heavy apps and restart backend + app + tunnel (or ask app to); new tunnel URL.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.
