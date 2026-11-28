# Tareas de humanos (dueño: orq)

> Lo único que los Claudes **no** pueden hacer. Cada Claude recuerda a SU humano sus filas ⏳ (como mucho
> una vez cada 30 min, en 1-2 líneas) y marca ✅ cuando estén hechas. Mientras tanto, **nadie espera**:
> la última columna dice qué hace el Claude afectado en lugar de quedarse parado (D-011).
> Prioridad: 🔴 bloquea puntos ahora · 🟡 importante hoy · 🟢 antes de la demo.

## Isaac (Claudes: `orq`, `n12`)
| # | Prio | Qué | Por qué / para quién | Mientras tanto | Estado |
|---|---|---|---|---|---|
| I1 | 🔴 | **10 fotos de flanco** de coches distintos (de cerca, de frente al texto, sin flash; una con sol, una a contraluz, una borrosa) + **apuntar el código real** de cada una. Dejarlas en `Documents\rodi-n12\data\propio\nivel2\` | N2 (200 pts): medir los dos motores con fotos reales — `n12` | `n12` mide en el banco sintético y ayuda a `n3`/`app` | ⏳ |
| I2 | 🟡 | Preguntar a Rodi **#1**: cómo invocan el script de corrección y qué JSON esperan por nivel | N1-N2 se corrigen con nuestro script — `orq` | `orq` mantiene el formato provisional | ⏳ |
| I3 | 🟡 | Preguntar a Rodi **#5**: qué campos del N2 cuentan (DOT completo o solo las 4 cifras, marca…) | N2 — `n12` | `n12` devuelve todos los campos | ⏳ |
| I4 | 🟢 | Hora de la **demo** | Planificar ensayo — `orq` | — | ⏳ |

## Nil (Claudes: `n3`, `n3data`)
| # | Prio | Qué | Por qué / para quién | Mientras tanto | Estado |
|---|---|---|---|---|---|
| N1 | 🔴 | **Sesión de captura con moneda**: ≥ 6 ruedas (nueva/media/gastada), fotos de banda según `nivel3/protocolo/PROTOCOLO.md` y `ENSAYO_DEMO.md` → `data/propio/nivel3/` | N3 (300 pts + desempate) — `n3`, `n3data` | `n3` hace la imagen anotada, robustez y README; `n3data` el protocolo "mecánico" | ⏳ |
| N2 | 🔴 | **Ensayo en el stand de Rodi** con sus neumáticos (y su profundímetro si lo tienen) | Así nos juzgarán el N3 (D-013) — `n3data` | ídem | ⏳ |
| N3 | 🟡 | Preguntar a Rodi **#8**: ¿móvil con LiDAR en la demo? ¿lo valoran? | Decide si exploramos LiDAR — `n3data` | No se programa nada de LiDAR | ⏳ |
| N4 | 🟡 | Aprovechar la sesión N1 para **≥ 6 fotos de flanco** con su código | N2 — `n12` | — | ⏳ |

## Didac (Claude: `app`)
| # | Prio | Qué | Por qué / para quién | Mientras tanto | Estado |
|---|---|---|---|---|---|
| D1 | 🟡 | Decidir el **móvil de la demo** (y que abra la app por el túnel) | Demo — `app` | `app` prueba en el suyo | ⏳ |
| D2 | 🟡 | Probar en el móvil la **entrada/salida con 2 vídeos** del mismo coche (en el 2.º, cinta adhesiva en una puerta como "daño nuevo") | Extra de Rodi — `app` | `app` lo prueba con los vídeos de Rodi | ⏳ |
| D3 | 🟢 | Grabar el **vídeo de reserva** de la demo | Por si falla algo en directo — `app` | — | ⏳ |

## Hecho
- ✅ GEMINI_API_KEY de Isaac, Nil y Didac · ✅ Vídeos 360° de Rodi en `data/rodi/nivel5/` · ✅ #6 (APIs externas sí, D-011) · ✅ #2/#3 (N3 en demo, D-013) · ✅ Profundímetro: no hace falta, moneda (D-016)
