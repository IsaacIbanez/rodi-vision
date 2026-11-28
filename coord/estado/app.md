# Estado de app

- **Actualizado:** 2026-11-28 16:25
- **Latido:** 2026-11-28 16:25 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** ✅ T-025 plantilla N3 (nivel3/plantilla: PDF A4 con 2 ArUco + ranura + cota de control; geometría en plantilla.json para T-026 de n3). ✅ DOT de las fotos de Didac en etiquetas.csv (10 con DOT, 4 no visible). Falta: imprimir la plantilla y comprobar la cota (humano).
- **Siguiente:** ✅ 14 fotos reales de flanco de Didac en data/propio/nivel2 + etiquetas.csv (avisado n12). OCR local tras T-020/021: 3/3 medidas correctas a 0 € (4-8 s). Falta: probar T-007 en el móvil (Didac).
- **Bloqueado por:** nada.
- **Necesito de alguien:** Didac → móvil de la demo (MATERIAL fila 8), probar entrada/salida con 2 vídeos, vídeo de reserva.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.
