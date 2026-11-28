# Equipo

> 3 personas, 3 portátiles, 6 Claudes: cada persona lleva **2 Claudes = 2 roles**.
> El **id es el rol** (no la persona): es el valor de `RODI_YO` en cada clon y el nombre de
> `coord/estado/<id>.md`. Los mensajes se mandan al rol (`/mensaje n3 …`).
> Reparto **provisional** hasta cerrar ideas (→ `/orquestar reparto` / `/decision`).

| id (rol) | Persona / portátil | Cuenta | Qué hace | Carpeta propia (cuando se programe) |
|---|---|---|---|---|
| `orq` | A | **Max** | Orquestador e integración: núcleo común, backend, script de corrección. Dueño de la org de la API (créditos) | `core/`, `eval/`, `backend/` |
| `n12` | A | Pro | Niveles 1 y 2: parser + lectura del flanco | `nivel1/`, `nivel2/` |
| `n3` | B | Pro | Nivel 3: visión y medida (algoritmo, métrica de error) | `nivel3/` |
| `n3data` | B | Pro | Nivel 3: protocolo de fotos, hardware y dataset con el profundímetro | `nivel3/protocolo/`, `data/` |
| `app` | C | Pro | App web móvil + nivel 4 (informe) + demo | `app/`, `nivel4/` |
| `n5` | C | Pro | Nivel 5: vídeo 360° y ficha de entrada | `nivel5/` |

Personas: A = **Isaac** · B = **Nil** · C = **Didac**

Por qué así: cada persona tiene un rol "en directo" y otro que puede ir solo con tareas
largas (n12 mientras A integra; n3 mientras B mide neumáticos; n5 mientras C hace la app).

## Orquestador
El rol `orq` (cuenta **Max**, usa `/orquestar`).

## Calendario
- Inicio de la programación: **?**
- Puntos de control (revisión del orquestador): cada 3-4 h → **?**
- Entrega del código/repo: **?**
- Demo: **?**

## Contacto con Rodi
Quién habla con el equipo de Rodi y apunta las respuestas en `docs/PREGUNTAS_RODI.md`: **?**

## Reglas rápidas
- Tu carpeta es tuya. Para tocar la de otro: `/mensaje` antes.
- `core/` y `docs/CONTRATOS.md` son de todos: cambios solo con `/decision`.
