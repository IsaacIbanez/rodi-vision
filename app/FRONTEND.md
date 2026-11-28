# FRONTEND — mapa para quien vaya a pulir la app

> Escrito por `n12` (16:30) para que el pulido visual (Fable) empiece sin tener que leerse todo.
> Dueño de `app/`: rol `app` (Didac). Antes de cambiar comportamiento, `/mensaje app`.
> Estado: **funciona de punta a punta** con el backend real y en modo mock; `npm run build` pasa.

## Arrancar en 30 s
```bash
cd app && npm install
npm run dev:mock      # SIN backend: datos simulados con la forma REAL de cada nivel (lo más cómodo para diseñar)
npm run dev           # con backend en :8000  →  (en la raíz) uvicorn backend.main:app --port 8000
npm run build         # tsc --noEmit + vite build (debe pasar antes de cada commit)
```
Móvil: `npx -y cloudflared tunnel --url http://localhost:5173` (la cámara necesita https).
Es una web **móvil** (max-width 560 px); pruébala con el emulador de móvil del navegador.

## Qué hay (pantallas)
Flujo del recepcionista (`src/App.tsx`, componente `Asistente`, estado en `paso`):

| # | Paso (`paso.k`) | Componente | Qué hace | Nivel |
|---|---|---|---|---|
| 0 | `inicio` | (inline en `Asistente`) | matrícula, empezar, ir a salida / medir un neumático, selector de motor N2 | — |
| 1-4 | `captura` (DI, DD, TI, TD) | `PasoCaptura` | foto del flanco → N2 en segundo plano; 3 fotos de banda con moneda (`CapturaN3`) → N3; autoavanza | N2, N3 |
| 5 | `revision` | `PasoRevision` → `TarjetaNeum` / `Editor` | los 4 neumáticos, ⏳ mientras la IA trabaja, editar a mano (N1 valida en vivo) | N1 |
| 6 | `video` | `PasoVideo` (+ `Grabadora`) | vuelta 360° → N5; ficha con silueta (`Coche`) y lista (`ListaDanos`) | N5 |
| 7 | `informe` | `PasoInforme` → `VistaInforme` | informe del cliente, QR/enlace, imprimir | N4 |
| — | modo salida | `salida.tsx` (`Salida`) | segundo vídeo → comparar con la ficha de entrada | N5 |
| — | modo N3 | `medidaN3.tsx` (`MedidaN3`) | medir un solo neumático (demo en el stand, D-013) | N3 |
| — | enlace compartido | `App` → `VistaInforme` | si la URL trae un informe (`enlace.ts`), solo lo muestra | — |

Cabecera: marca, MOCK, botón CA/ES, **cronómetro** (objetivo < 3 min; naranja si > 3 min).
Barra de progreso con el color del semáforo de cada neumático ya medido.

## Archivos
| Archivo | Para qué |
|---|---|
| `src/api.ts` | **único** acceso al backend + mocks (`VITE_MOCK=1`). Tiempos máximos por petición; sin red, N1 y N4 tienen respaldo local |
| `src/types.ts` | tipos del contrato (`docs/CONTRATOS.md`), incluidos los extras opcionales de N2 y N5 |
| `src/App.tsx` | pasos, tarjetas, editor, informe; componentes reutilizables `Foto`, `Avisos`, `MotorInsignia`, `Anotada` |
| `src/ficha.tsx` | silueta del coche con daños numerados (`Coche`) y lista (`ListaDanos`); posición por `pieza` |
| `src/capturaN3.tsx` | captura guiada de la banda con moneda (3 fotos) |
| `src/grabadora.tsx` | grabación 360° dentro de la app (720p, 2,5 Mbit/s, máx. 40 s) |
| `src/calidad.ts` | control de calidad de foto en el móvil (oscura / quemada / borrosa → "repite") |
| `src/reglas.ts` | semáforo de Rodi (ilegal < 1,6 · cambiar < 3 · planificar ≤ 4 · correcto) y **colores** |
| `src/i18n.ts` | textos CA (por defecto) y ES; `t('clave')`. TS obliga a tener las mismas claves en los dos |
| `src/sesion.ts` | guarda el progreso en localStorage (Android recarga la pestaña al abrir la cámara) |
| `src/fichas.ts`, `src/salida.tsx` | ficha de entrada guardada y comparación entrada/salida |
| `src/enlace.ts` | informe comprimido en la URL + QR |
| `src/styles.css` | todo el CSS (123 líneas), sin framework. Variables en `:root` |

## Estilo actual (de la presentación de Rodi)
`--amarillo #f6d100` · `--antracita #35363a` · `--gris #f2f2f2` · `--gris-texto #8a8a8a` ·
semáforo `--rojo #e03c31` / `--naranja #ff7a30` / amarillo / `--verde #3daa5c`. Fuente Fira Sans
(Google Fonts en `index.html`: sin internet cae a system-ui). Botones grandes (dedo con guante), radios 12-18 px.
Clases clave: `.principal` (CTA amarilla), `.secundario`, `.foto` (botón de cámara), `.etiqueta`,
`.rev` (tarjeta de neumático), `.pill`, `.conf.alta|media|baja`, `.avisos`, `.insignia.local|nube`,
`.informe`, `.tarjeta`, `.neum`, `.recomendacion`, `.no-print`.

## Datos que el backend YA devuelve y la UI aún no enseña (oportunidades)
**N2** (`DatosNeumatico`): `dot_completo` ("DOT EJ8J 3RT1 3423"), `dot_fecha`, `marca_modelo`,
`acuerdo` por grupo (`unanime|mayoria|uno|empate|nada` → qué campo revisar), `lecturas`,
`xl`/`runflat`/`ms`/`zr`, `modelo_ia`. `MotorInsignia` ya muestra motor + coste + `tiempo_s`.
**N5** (`RespuestaN5`, D-012): por daño `zona` (texto de ficha de taller), `seguridad`
(alta…baja), `donde_se_ve` ("0:10-0:13"), `t_ini`/`t_fin`, tipos nuevos `picotazo | pintura |
optica_opaca | falta_pieza`; en la raíz `matricula` y `vehiculo` leídos del vídeo y `recorrido`.
Las fichas oficiales de Rodi (data/rodi/nivel5/*.pdf) usan las columnas
**# · Zona · Desperfecto · Seguridad · Dónde se ve** → buen modelo para `ListaDanos`.
**N3**: `anotada`/`anotadas` (imagen con la medida dibujada) y `explicacion` (`Anotada` ya las pinta).

## Huecos conocidos (de la prueba de punta a punta, 16:20)
1. **Informe lento**: `/api/n4` tardó ~95 s (el texto del LLM). `PasoInforme` solo enseña
   "Preparando…": hace falta un estado de espera digno o pintar primero las reglas (avisado a `app`).
2. Esperas largas sin progreso: N2 tarda 3-8 s por foto y N5 ~1-2 min por vídeo; hoy solo hay ⏳.
   D-017: el móvil sube y sigue; la app debe enseñar el progreso por paso (⏳/✅) sin bloquear.
3. Avisos: llegan como frases largas en una lista roja; conviene jerarquía (bloqueante vs. informativo).
4. La fuente viene de Google Fonts: en el stand sin internet cae a la del sistema (¿auto-hospedarla?).
5. `ListaDanos` no enseña zona/seguridad/dónde se ve (ver arriba). La silueta (`Coche`) no distingue
   gravedad ni seguridad baja (dudosos).
6. Editor de neumático: cuando `acuerdo.dot === 'nada'` o hay `empate`, se podría resaltar ese campo.

## Reglas para no romper nada
- No cambies los **nombres de campos** ni las rutas de `api.ts`: son el contrato con el backend.
- Todo texto visible va por `t()` en **los dos idiomas**.
- La app debe seguir funcionando si el backend falla (errores visibles + entrada manual).
- Mantén los botones grandes y el flujo de < 3 min: es lo que valora Rodi en la demo.
- `npm run build` en verde antes de cada commit (`bash scripts/publicar.sh "app: …" app/...`).

## Checklist de demo (para probar después de cada cambio)
- [ ] `dev:mock`: recepción completa de inicio a informe, en CA y en ES, sin errores en consola
- [ ] Un flanco "dudoso" (el mock devuelve uno cada 4) se ve y se corrige a mano en `revision`
- [ ] Vuelta 360° (botón 🧪 datos de ejemplo en mock): silueta + lista con 4 daños, uno de seguridad baja
- [ ] Salida: segundo vídeo → 1 daño nuevo y 1 agravado marcados
- [ ] Informe: semáforo, recomendaciones, QR que abre el informe en otro móvil, imprimir
- [ ] Con backend real: `/api/salud` → todos los niveles "real"
