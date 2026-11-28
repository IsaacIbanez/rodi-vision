# Diseño de la web (dueño: `diseno`) · T-008 / T-009

Se diseña en Claude Design y solo después se pasa a `app/src/ui/` + `app/src/styles.css` (T-009).
Los enlaces son privados de la cuenta de Isaac: para que los abra otro, compartirlos desde su menú Share.

- **Sistema de diseño Rodi Vision** — tokens (color AA, tipografía, espaciado, radios), 14 componentes con
  ficha y reglas de uso, iconos propios, voz de los textos: https://claude.ai/artifact/3cue9fMnYEYUiiv8Sm3qtJ
- **Pantallas de la web (móvil, 390 px)**: https://claude.ai/artifact/HN92iDSfGggTr89ZzRrFim

## Estado de las pantallas
| Pantalla | Estado |
|---|---|
| 1 · Inici de la recepció | hecha, pendiente del ok de Isaac |
| Captura guiada N3 (moneda) | pendiente |
| Resultado por rueda (revisión, semáforo) | pendiente |
| Informe para el cliente | pendiente |
| Ficha de daños / entrega | pendiente |

## Decisiones de diseño (resumen)
- El amarillo significa «ahora toca esto»: un solo elemento amarillo tocable por pantalla; la acción
  principal va en una barra fija abajo (pulgar).
- Semáforo de Rodi con color + palabra + icono; rojo y verde oscurecidos para cumplir AA con texto blanco.
- Fira Sans para todo; Fira Mono solo para lo grabado en el coche (medida, DOT, matrícula, DI/DD/TI/TD).
- Sin emoji: iconos de trazo propios. Lo que está calculando el portátil se ve (rayas / giro), no bloquea.
