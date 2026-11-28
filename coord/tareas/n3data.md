# Tarea de n3data — Fase 0: protocolo de fotos v0 y dataset con profundímetro

- **Asignada por:** orq · **Fecha:** 2026-11-28 13:30 · **Revisión:** 1
- **Próximo punto de control:** 14:30 (cierre Fase 0) · siguiente 17:30

## Objetivo
Un dataset propio (fotos de banda + mm reales por zona) que permita a `n3` medir su error
desde hoy, y un protocolo de captura que un recepcionista pueda seguir en < 30 s por rueda.

## Primera acción (< 10 min)
Crea `nivel3/protocolo/PROTOCOLO.md` (v0) y la cabecera de `data/propio/nivel3/medidas.csv`,
y pásale a Nil la lista de fotos de abajo. Mensaje a `n3` con el formato del CSV.

## Lee solo esto
- `docs/RETO.md` → "Nivel 3 en detalle" · `docs/IDEAS.md` → Nivel 3
- `docs/CONTRATOS.md` → Convenciones y "Nivel 3"
- `docs/DECISIONS.md` → D-005 y D-006

## Entradas
Neumáticos y profundímetro de la sala (los maneja Nil). Móvil de Nil.

## Entrega (contrato)
- `data/propio/nivel3/medidas.csv` (fuera de git; `n3` está en el mismo portátil: acordad una
  ruta común o copiadlo): `neumatico_id,foto,variante,zona,mm_real,punto_medida,notas`.
  `variante` ∈ `moneda | regla | rasante | testigo | libre`.
- Fotos en `data/propio/nivel3/<neumatico_id>/<variante>_<n>.jpg`.
- `nivel3/protocolo/PROTOCOLO.md`: pasos para el recepcionista (distancia, ángulo, luz,
  referencia, cuántas fotos).
- En `docs/IDEAS.md` (Nivel 3): tabla de qué hay en el dataset y observaciones.

## Hecho cuando
- [ ] (Fase 0, antes de 14:30) ≥ 3 neumáticos × 3 zonas medidos (cada zona 2 veces, para
      conocer el error del propio profundímetro) y fotografiados en las variantes
      disponibles; CSV completo y `n3` avisado
- [ ] (Fase 0) `PROTOCOLO.md` v0 y nota en IDEAS de qué variante parece más repetible
- [ ] (Fase 1) ≥ 10 neumáticos/posiciones con rango amplio (de ~2 mm a ~8 mm) con el
      protocolo elegido; conjunto de **validación** separado que `n3` no usa para ajustar
- [ ] Estado publicado en cada criterio

## Necesitas de tu humano
Pídeselo a Nil **ya**:
1. Por cada neumático: medir con el profundímetro interior/centro/exterior (2 veces, apuntando
   el punto exacto: qué surco y a qué distancia del borde) y hacer estas fotos de la banda:
   a) con una moneda de 1 € metida en el surco de cada zona, b) con regla/cinta apoyada
   cruzando la banda, c) con luz rasante (linterna de otro móvil a ras), d) primer plano
   de un testigo de desgaste (TWI), e) una "libre" de frente. Sin flash salvo la rasante.
2. Decir qué hardware hay: profundímetro (¿digital?), nº de neumáticos, láser de línea,
   móvil con LiDAR, impresora (para una plantilla ArUco).
3. Preguntar a Rodi: #2 (¿quién hace las fotos del test privado? ¿se admite accesorio?) y
   #3 (¿en qué puntos miden cada zona?). Apunta las respuestas en `docs/PREGUNTAS_RODI.md`
   y avisa a `todos`: **la #2 decide el enfoque del nivel 3**.

## Si acabas antes
1. Plantilla imprimible (ArUco + escala) en `nivel3/protocolo/` si hay impresora.
2. Script `nivel3/protocolo/validar_dataset.py`: cada fila tiene su foto y viceversa.
3. Más neumáticos, sobre todo gastados (< 3 mm): es donde cambia el semáforo.
4. Fotos "malas" a propósito (desenfoque, sombra) para probar robustez.

## Fuera de alcance
El algoritmo de medida (es de `n3`). Hardware que un recepcionista no usaría.

## Dependencias
`n3`: es tu cliente. Pregúntale qué fotos le sirven más y repite la captura a su medida.

---
Este brief lo coge tu piloto automático (`/loop /piloto`) en cuanto se publica: no hace falta
que nadie te lo diga. Si algo está mal o es imposible, no lo cambies: mensaje a `orq` explicando por qué.
