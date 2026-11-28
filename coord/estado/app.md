# Estado de app

- **Actualizado:** 2026-11-28 17:08
- **Latido:** 2026-11-28 17:08 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** ✅ T-012 prueba de punta a punta con datos reales (44 s de procesado; 4 fallos en IDEAS, avisados n12/n3/n3data). Esperando T-043 (n3) para coger T-044 (testigo de desgaste en la captura N3). Backend + túnel al día con main.
- **Siguiente:** ✅ 14 fotos reales de flanco de Didac en data/propio/nivel2 + etiquetas.csv (avisado n12). OCR local tras T-020/021: 3/3 medidas correctas a 0 € (4-8 s). Falta: probar T-007 en el móvil (Didac).
- **Bloqueado por:** nada.
- **Necesito de alguien:** Didac → móvil de la demo (MATERIAL fila 8), probar entrada/salida con 2 vídeos, vídeo de reserva.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.
