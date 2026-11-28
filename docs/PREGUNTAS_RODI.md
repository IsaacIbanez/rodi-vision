# Preguntas para el equipo de Rodi

> Formato: pregunta → quién la hace → respuesta (literal si se puede) → fecha/hora.
> Si una respuesta cambia el plan, `/decision` y `/mensaje todos`.

## Pendientes
1. ✅ (answered, see below) **Formato exacto del script de corrección**: ¿cómo lo invocan (CLI, argumentos) y qué
   esquema JSON esperan por nivel?
2. **Nivel 3**: ¿quién hace las fotos del juego de prueba privado? Si siguen nuestro
   protocolo, ¿podemos incluir un accesorio (plantilla, soporte, láser) o solo referencias
   tipo moneda/regla?
3. **Nivel 3**: ¿en qué puntos exactos de cada zona miden con el profundímetro?
4. **Nivel 5**: ¿cómo valoran la localización? ¿Basta con la pieza ("puerta trasera derecha")
   o quieren bounding boxes/timestamps? ¿Formato de las anotaciones de los vídeos?
5. **Nivel 2**: ¿qué campos cuentan (DOT completo, solo los 4 últimos dígitos, marca/modelo)?
6. ¿Podemos enviar sus imágenes/vídeos a APIs externas (Gemini, Claude) para procesarlas?
7. ¿Cómo nos pasan los datos (fotos, vídeos) y si hay más durante el fin de semana?

8. ✅ (sí, como opción: D-024) **Demo / N3**: ¿podemos usar en la demo un móvil con **LiDAR** (iPhone Pro) para medir? ¿Lo valoráis
   positivamente? → pregunta Nil (`n3data`). Ojo técnico: desde una web (Safari) no se accede al LiDAR; haría
   falta una app nativa o exportar el escaneo con otra app, así que solo merece la pena si Rodi lo valora mucho.

## Respondidas
<!-- mover aquí con la respuesta -->
- **LiDAR vs ToF (Level 3)** → Rodi, via Isaac, 2026-11-28 ~18:45: they are equally happy if we use the phone's
  **ToF** sensor instead of LiDAR ("les gusta igual"). → D-031.

- **#1 (output format)** → Rodi, via Didac, 2026-11-28 ~18:30: **the final JSON can be in any format.**
  → We fix ours: one JSON document per vehicle reception, `nivel4/report_template/` (T-065); the client
  report, workshop sheet and QR are renders of it. Keys = current contract (D-028: no renames until contract v3).
- **#2 / #3 (Nivel 3, fotos de prueba)** → la preguntó otro equipo; respuesta de Rodi (literal, cat.),
  vista por Nil, 2026-11-28 ~15:40:
  > "No patiu, no utilitzarem imatges pel test final, la solució que proposeu funcional amb els
  > neumàtics del stand, serà ok! Son conscients de que serà un MVP i és complicat en el mon real,
  > pel que valorarem la solució amb les rodes que hem aportat i una bona explicació / demo del que
  > hagueu aconseguit. Valorarem també la bona idea, iniciativa, i originalitat. I que sigui fàcil
  > imaginant que l'usuari de l'app pot ser el mecànic del taller quan recepciona el vehicle del
  > client. Que tingui una bona experiència d'usuari quan l'utilitzi!"
  → **No hay juego de fotos privado para el N3.** Se evalúa en demo con los neumáticos del stand:
  que funcione + explicación + originalidad + **UX para el mecánico en recepción**. El protocolo
  es nuestro (la moneda vale). La #3 deja de importar. Aun así probamos también con ruedas de
  otros coches (robustez).
- **#6 (APIs externas)** → **Sí** (Rodi, vía Isaac, 15:35). Ver D-011.
