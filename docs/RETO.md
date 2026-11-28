# El reto: Rodi Vision (Rodi Motor Services · HackEPS 2026)

> Resumen interno de la presentación oficial (v2). Uso privado del equipo: no publicar.

## En una frase
Una app que entiende el coche en 4 pasos: el cliente llega → fotos de los 4 neumáticos y una
vuelta de 360° → la app lee, mide y detecta daños → informe para el cliente y ficha para el taller.
**< 3 min por vehículo** para un recepcionista **sin formación previa**.

## Niveles (1.200 puntos)
| Nivel | Qué | Puntos | Dificultad | Cómo se corrige |
|---|---|---|---|---|
| 1 Desxifra el codi | Interpretar el código del neumático a partir de texto transcrito | 100 | Fácil | Script automático |
| 2 Llegeix el flanc | Lo mismo pero desde una foto real del flanco | 200 | Media | Script automático |
| 3 Quant dibuix queda? | Profundidad del dibujo en zonas interior, centro y exterior | 300 | Difícil | Script automático |
| 4 Informe per al client | Estado de los 4 neumáticos + recomendaciones | 200 | Media | Jurado |
| 5 La volta de 360° | Detectar y localizar daños → ficha de entrada al taller | 400 | Muy difícil | Jurado |

Ejemplo de código (nivel 1/2): `205/55 R16 91V` + DOT `3423`
- 205 = ancho en mm · 55 = perfil (alto del flanco = 55 % del ancho) · R = radial
- 16 = llanta en pulgadas · 91 = índice de carga (615 kg por neumático) · V = 240 km/h
- DOT 3423 = semana 34 de 2023

## Nivel 3 en detalle (el que desempata)
- 3 zonas: interior, centro, exterior.
- **1 a 3 fotos de la banda, con el protocolo que definamos nosotros.**
- Se compara con la medida del profundímetro. Error medio ≤ 0,5 mm → puntuación completa;
  ≤ 1 mm → parcial.
- **En caso de empate gana el equipo con menos error en el nivel 3.**
- Pistas que da Rodi: testigos de desgaste (1,6 mm), el borde dorado de una moneda de 1 €
  (unos 3,5 mm), luz rasante, LiDAR del móvil.
- Se puede poner una referencia en la foto (moneda, regla, plantilla): "si un recepcionista
  lo puede hacer, adelante".

Semáforo que usa Rodi: < 1,6 mm ilegal · 1,6–3 mm cambiar · 3–4 mm planificar ·
> 4 mm correcto · 8 mm = nuevo.

## Nivel 4 y 5 (ejemplos de la presentación)
- Informe: tabla con los 4 neumáticos (DI, DD, TI, TD) y sus mm + recomendación
  (p. ej. "cambiar el eje trasero").
- Ficha: dibujo del coche con daños numerados y localizados (p. ej. "rayón en el parachoques
  delantero", "golpe en la puerta trasera derecha", "llanta trasera rascada").
- Extra sugerido: **comparar entrada y salida** ("¿este rayón ya estaba?").

## Evaluación
- 60 % niveles superados (puntos sobre el **juego de prueba privado** y la demo).
- 20 % utilidad real: rápido para el recepcionista, claro para el cliente.
- 10 % calidad técnica: **robustez con fotos malas**, código claro.
- 10 % presentación: claridad de la demo y de las respuestas.
- Niveles 1–3 se corrigen con NUESTRO script; el resto lo valora el jurado.
- Jurado: Marc Pàmpols (Resp. Tecnología), Esteban Fandos (Full Stack), Angel Baró (Proyectos e IA).

## Entregables
- Repo + README: cómo se ejecuta y qué servicios usamos (APIs de IA incluidas).
- Script de corrección: recibe imágenes y devuelve un JSON por elemento.
- App en el móvil: un prototipo que funcione de verdad (web móvil vale).
- Demo en directo de 5–10 min + 3 min de preguntas. Llevar vídeo/capturas de reserva.

## FAQ oficial (lo relevante)
- Lentitud: no penaliza; no cuentan el tiempo de procesamiento.
- Sin GPU ni presupuesto: no hace falta (modelos en CPU, capas gratuitas). No valoran el gasto.
- App nativa: no hace falta. El móvil puede hacer de cámara y el cálculo ir al portátil o a la nube.
- APIs de IA: sí, indicándolas en el README. Les da igual IA generativa o visión clásica.
- Si un nivel no sale: **meter los datos a mano y seguir**; ese nivel no puntúa pero los
  siguientes sí → la app debe permitir entrada manual en cada paso.
- Fotos de prueba: condiciones normales, como las que podemos hacer en la sala.
- Podemos hacer nuestras propias fotos con los neumáticos y el profundímetro de la sala.
  "Cuantas más pruebas, mejor."
- Puntuación parcial: en el nivel 3, hasta 1 mm de error ya suma.
- El código es nuestro; los datos de Rodi no se publican ni se reutilizan fuera de la HackEPS.

## Lema
"Val més un nivell ben resolt que cinc a mitges."
