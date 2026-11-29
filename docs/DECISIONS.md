# Decisiones (append-only)

> Una decisión por bloque, la más nueva abajo. No se borran: si cambia, se añade otra que
> la sustituye ("Sustituye a D-003"). Las decisiones mandan sobre `IDEAS.md`.

## D-001 · Coordinación a través del repo
- **Fecha:** 2026-11-28
- **Quién:** equipo
- **Contexto:** 6 personas con 6 cuentas de Claude que no se ven entre sí.
- **Decisión:** el repo es la única fuente de verdad. Comunicación con `/sync`, `/estado`,
  `/mensaje`, `/decision`. Trunk-based en `main`.
- **Afecta a:** todos

## D-002 · Permisos completos para todos los Claudes
- **Fecha:** 2026-11-28
- **Quién:** Isaac
- **Contexto:** hackathon con 6 Claudes; pedir permiso en cada comando frena a todos.
- **Opciones:** A) reglas `allow` concretas + modo auto / B) permisos completos
- **Decisión:** B. `.claude/settings.json` pone `defaultMode = bypassPermissions` y permite
  todas las herramientas. Se mantienen las `deny`: leer `.env`, `git push --force`,
  `git reset --hard`. Las reglas de CLAUDE.md siguen valiendo (no tocar código ajeno sin
  avisar, no leer `.env`, nada de secretos en commits).
- **Afecta a:** todos (se aplica al hacer `git pull` y reiniciar Claude)

## D-003 · 5 Claudes: Didac lleva solo `app` y el nivel 5 pasa a `n12`
- **Fecha:** 2026-11-28
- **Quién:** Isaac
- **Contexto:** Didac solo tiene una cuenta de Claude; el rol `n5` se queda sin dueño.
- **Opciones:** A) `n12` lleva los niveles 1, 2 y 5 / B) `app` lleva también el 5
- **Decisión:** A. Mismo tipo de trabajo (LLM de visión sobre imagen/vídeo), `n12` es el
  Claude que va solo y el 5 va al final (1 → 2 → 4 → 5). `app` (Didac) se centra en app,
  nivel 4 y demo, que necesitan a alguien en directo. Se elimina el rol `n5`.
- **Afecta a:** `n12` (añade `nivel5/`), `app`, `coord/EQUIPO.md`, `scripts/nuevo-puesto.ps1`

## D-004 · Piloto automático: publicar un brief = asignarlo
- **Fecha:** 2026-11-28
- **Quién:** Isaac
- **Contexto:** no queremos que los humanos reenvíen tareas ni mensajes entre Claudes.
- **Opciones:** A) cada humano dice "empieza con mi tarea" / B) cada Claude se autogestiona
- **Decisión:** B. Cada Claude corre `/loop /piloto`: hace pull, se da de alta, empieza solo
  su `coord/tareas/<rol>.md` cuando es nueva o cambia, atiende el buzón y publica su estado.
  `orq` corre `/loop /orquestar vigilar`: reasigna a quien queda libre, desbloquea y hace la
  revisión cada 3 h; solo para a preguntar al humano en el reparto y en cambios gordos
  (descartar un nivel, cambiar stack). Los briefs llevan "Primera acción", "Necesitas de tu
  humano" y "Si acabas antes".
- **Afecta a:** todos. Cada persona escribe `/loop /piloto` una vez por sesión en cada Claude.

<!-- Plantilla:
## D-00X · Título corto
- **Fecha:**
- **Quién:**
- **Contexto:** por qué hay que decidir
- **Opciones:** A / B / C
- **Decisión:**
- **Afecta a:**
-->

## D-005 · Arquitectura y stack
- **Fecha:** 2026-11-28 13:25
- **Quién:** orq + Isaac (ok al reparto)
- **Contexto:** hay que empezar a programar sin pisarse y con un único núcleo para app y script.
- **Decisión:**
  - **Python 3.11**. Backend **FastAPI** (`backend/`). App **web móvil Vite + React** (`app/`),
    servida por HTTPS con un túnel (cámara del móvil). Cálculo en el portátil.
  - Carpetas: `core/` (esquemas, tablas, cliente LLM), `nivel1/`…`nivel5/`, `eval/` (script de
    corrección), `backend/`, `app/`, `data/` (fuera de git).
  - **Regla de integración:** cada nivel expone una función pura en `nivelX/api.py` que
    devuelve el JSON de `docs/CONTRATOS.md`. Backend y `eval/corregir.py` llaman a esa función
    y a nada más. Nadie importa código interno de otro nivel (sí `core/` y `nivel1.api`).
  - Script de corrección (borrador hasta respuesta de Rodi #1):
    `python -m eval.corregir --nivel N --entrada <carpeta> --salida out.json`.
  - LLM: Claude (visión) y Gemini (vídeo), siempre a través de `core/llm.py`; keys en `.env`.
  - Entrada manual en todos los pasos de la app (`origen: manual`).
- **Afecta a:** todos. Termina la fase de ideación: ya se puede programar.

## D-006 · Reparto en dos fases y datos de Rodi fuera de APIs externas por ahora
- **Fecha:** 2026-11-28 13:25
- **Quién:** orq + Isaac
- **Contexto:** ninguna pregunta a Rodi respondida ni pruebas rápidas hechas.
- **Decisión:**
  - **Fase 0 (hasta las 14:30):** cada rol hace su prueba rápida y apunta **números** en
    `docs/IDEAS.md`. A las 14:30 `orq` revisa y confirma o ajusta la Fase 1.
  - **Fase 1 (provisional):** `n12` N1 → N2 → N5 · `n3`+`n3data` N3 hasta error ≤ 0,5 mm ·
    `app` app + N4 · `orq` core, backend, script de corrección, integración.
  - **Hasta que Rodi responda la pregunta #6, las fotos/vídeos de Rodi NO se envían a APIs
    externas**: las pruebas con LLM se hacen con fotos nuestras.
  - No se descarta ningún nivel. El 5 empieza con el 1 y el 2 en verde.
- **Afecta a:** todos

## D-007 · Gemini (capa gratuita) como IA principal; Claude por API, opcional
- **Fecha:** 2026-11-28 13:45
- **Quién:** orq + Isaac
- **Contexto:** no tenemos los 100 $ de créditos de la API de Anthropic que suponía D-005.
- **Opciones:** A) Gemini gratis para todo / B) pagar créditos de Anthropic / C) solo modelos locales
- **Decisión:** A. La única key necesaria es `GEMINI_API_KEY` (Google AI Studio, gratis): imagen
  (N2, plan B del N3), vídeo (N5) y texto (redacción del N4). `ANTHROPIC_API_KEY` pasa a
  opcional: solo si alguien pone créditos, como segunda lectura. Todo sigue pasando por
  `core/llm.py`, así que cambiar de proveedor no toca los niveles. Cuidado con los límites
  de peticiones de la capa gratuita: cachead respuestas en disco durante las pruebas.
  Sigue valiendo D-006: datos de Rodi fuera de APIs externas hasta la respuesta #6 (la capa
  gratuita de Gemini puede usar los datos para mejorar sus modelos: hay que decírselo a Rodi).
- **Afecta a:** `n12`, `n3`, `app` (N4), `orq`. Modifica el punto "LLM" de D-005.

## D-008 · Latido del piloto y pase de lista
- **Fecha:** 2026-11-28 14:00
- **Quién:** orq (a petición de Isaac)
- **Contexto:** hay que poder comprobar, sin preguntar a nadie, que cada uno de los 5 Claudes tiene su
  rol, corre su bucle y está en un clon propio.
- **Decisión:** cada piloto mantiene en su estado una línea `Latido` (fecha · rol · clon · equipo),
  renovada cada ≤ 15 min (`.claude/commands/piloto.md`, paso 7b). `orq` corre
  `bash scripts/pasar-lista.sh` en cada ciclo de vigilancia: latido > 30 min = bucle parado; dos
  roles en el mismo clon = error de setup. Lo que un Claude necesite de su humano lo pide él,
  justo a tiempo; `orq` nunca hace de intermediario con los humanos.
- **Afecta a:** todos (se aplica solo al hacer pull: el comando /piloto se lee del repo)

## D-009 · Cierre de la Fase 0 (14:30)
- **Fecha:** 2026-11-28 14:30
- **Quién:** orq
- **Contexto:** revisión de la Fase 0. N1 cerrado (45 tests), N2 prototipo con Gemini, N5 base de punta a
  punta, app + N4 + ficha N5 hechos, backend con los 5 endpoints. N3: 3 métodos listos pero **0 datos reales**.
- **Decisión:** se mantiene el plan de D-006 sin recortes. Enfoques: N2 = Gemini + validación por parser
  + voto; N5 = Gemini sobre vídeo; N3 = **se decide con el primer dataset** (moneda vs. rasante vs. LLM,
  gana el de menor error medio en validación). El cuello de botella son los **datos reales** (fotos de
  flanco/vídeo y medidas de banda): prioridad máxima para los humanos. Si a las 16:00 no hay
  profundímetro, la referencia será pie de rey con sonda (o palillo + regla, anotando ±0,5 mm).
  Briefs de Fase 1: `n12` y `app` (rev. 2); `n3` y `n3data` siguen con su brief hasta tener datos.
- **Afecta a:** todos

## D-010 · Lista cerrada de material y trabajo sin datos mientras llega
- **Fecha:** 2026-11-28 15:20
- **Quién:** orq (a petición de Isaac)
- **Contexto:** N2, N3 y N5 están programados pero sin datos reales para medirlos.
- **Decisión:** `docs/MATERIAL.md` es la lista única de lo que falta, con quién lo consigue. Hasta que
  llegue, nadie espera parado: cada brief tiene una sección "Mientras llega el material" con trabajo
  que no depende de datos. Riesgo nuevo a cubrir: si Rodi responde NO a #6 (APIs externas), el N2
  necesita un plan B local (OCR en el portátil) → lo prepara `n3`, que está sin datos.
- **Afecta a:** todos

## D-011 · Datos de Rodi: sí a APIs externas y sí al repo privado (sustituye a D-006 en ese punto)
- **Fecha:** 2026-11-28 15:35
- **Quién:** Isaac
- **Contexto:** Rodi confirma que le da igual que usemos IAs externas con sus datos. Además el material
  tiene que llegar a todos los Claudes sin USB ni Drive.
- **Decisión:**
  - Se elimina el bloqueo de D-006: las fotos y vídeos de Rodi **se pueden enviar a Gemini** (o Claude).
    `core/llm.py` ya no los bloquea (solo si alguien pone `RODI_BLOQUEAR_DATOS_RODI=1`).
  - `data/rodi/` y `data/propio/` **se suben al repo** (que es PRIVADO y no debe hacerse público nunca).
    Siguen fuera de git: `data/cache/`, `data/sintetico/`, `.env`. Archivos < 50 MB cada uno.
  - Quien reciba material lo sube con `bash scripts/publicar.sh "data: …" data/<ruta>` y marca su fila en
    `docs/MATERIAL.md`.
  - Regla anti-atasco: si un Claude no puede hacer algo (falta material, permiso o humano), lo apunta en
    "Bloqueado por" de su estado **y sigue con otra tarea** de su brief ("Si acabas antes" / "Mientras llega
    el material"); `orq` le asigna otra si no tiene ninguna y recuerda a Isaac lo pendiente.
- **Afecta a:** todos. Sustituye la parte de D-006 sobre APIs externas.

## D-012 · Contrato N5 ampliado según las fichas oficiales de Rodi
- **Fecha:** 2026-11-28 15:45
- **Quién:** orq (propuesta de n12)
- **Contexto:** en 3 de los 5 vídeos de Rodi la vuelta no empieza por delante, y sus fichas usan tipos de
  daño y campos que no teníamos.
- **Decisión:** `lado` se deduce de la pieza (el recorrido solo ayuda y avisa de contradicciones).
  `tipo` añade `picotazo`, `pintura`, `optica_opaca`, `falta_pieza`. Campos opcionales: por daño `zona`,
  `seguridad`, `t_ini`, `t_fin`, `donde_se_ve`; en la raíz `vehiculo`, `matricula`, `recorrido`.
  `core/esquemas.py` y `docs/CONTRATOS.md` actualizados. Compatible hacia atrás (todo lo nuevo es opcional).
- **Afecta a:** `n12` (produce), `app` (ficha N5: mostrar los tipos nuevos y, si quiere, seguridad/zona).

## D-013 · Nivel 3: se juzga en la demo en vivo, no con un set ciego
- **Fecha:** 2026-11-28 15:50
- **Quién:** orq (respuesta de Rodi a #2, ver `docs/PREGUNTAS_RODI.md`)
- **Contexto:** Rodi no tendrá fotos de test privadas del N3. Lo valora en la DEMO con los neumáticos de su
  stand: que funcione, buena explicación, originalidad e iniciativa, y **UX para el mecánico que recepciona**.
- **Decisión:** el N3 se optimiza para la demo: captura guiada en la app (protocolo con moneda), resultado
  en segundos, explicación visual de cómo se ha medido (superposición sobre la foto) y robusto con luz de
  sala. Seguimos midiendo nuestro error con el profundímetro (credibilidad: "error medio X mm") pero ya no
  es un MAE sobre set ciego. **Ensayo con los neumáticos del stand de Rodi antes de la demo.**
- **Afecta a:** `n3` (algoritmo + explicación visual), `n3data` (protocolo de demo + ensayo en el stand), `app` (pantalla de captura guiada N3).

## D-014 · Nivel 2 con dos motores: OCR local y modelo barato
- **Fecha:** 2026-11-28 15:50
- **Quién:** Isaac (feedback de Rodi: "les mola el OCR local, pero los modelos baratos también sirven")
- **Decisión:** `nivel2.api.leer_flanco(ruta, motor="auto")` con `motor ∈ local | barato | auto`.
  `local` = `nivel2/ocr_local.py` (rapidocr en CPU, sin internet, coste 0). `barato` = Gemini Flash-Lite
  (`gemini-3.5-flash-lite`). `auto` = local primero y, si el parser no valida o la confianza es baja,
  modelo barato (y voto si discrepan). La respuesta incluye `motor_usado` y `coste_estimado_eur`.
  En la app y en la demo se enseñan los dos (selector o comparativa). Mismo enfoque donde aplique en el N5
  (modelo barato por defecto).
- **Afecta a:** `n12` (dueño del N2), `n3` (autor del OCR local, apoya), `app` (selector/insignia), `orq` (backend: parámetro `motor`).

## D-015 · Nivel 5 en pausa
- **Fecha:** 2026-11-28 15:55
- **Quién:** Isaac
- **Contexto:** el N5 se está liando y hay más puntos en juego en N2 (dos motores) y N3 (demo en vivo).
- **Decisión:** `n12` deja el N5 publicado tal cual, apunta en IDEAS qué funciona y qué no, y pasa al N2 de
  dos motores y a ayudar a `n3` y `app`. Se retomará después con esas notas. `app` mantiene la ficha N5 que
  ya tiene (con entrada manual), sin trabajo nuevo de N5.
- **Afecta a:** `n12`, `app`

## D-016 · N3 sin profundímetro: la moneda es la referencia
- **Fecha:** 2026-11-28 16:00
- **Quién:** Isaac (lo dice Rodi)
- **Decisión:** no buscamos más el profundímetro. La referencia de profundidad es la **moneda de 1 €** (borde
  dorado ≈ 3,5 mm) metida en el surco, como propone Rodi. Para estimar nuestro error usamos, si en el stand de
  Rodi hay profundímetro, sus medidas; si no, comparamos con la lectura visual de la moneda y los testigos de
  desgaste (1,6 mm). El LiDAR queda como pregunta #8 a Rodi (no se programa nada hasta la respuesta).
- **Afecta a:** `n3`, `n3data`, `app`

## D-017 · Procesado mientras se escanea (el móvil captura, el portátil calcula)
- **Fecha:** 2026-11-28 16:10
- **Quién:** Isaac
- **Contexto:** en la demo, al acabar de escanear el coche los resultados tienen que estar ya listos.
- **Decisión:** el móvil solo captura y **sube cada foto o vídeo en cuanto se hace**; el backend corre en un
  portátil (no en el móvil ni en una Raspberry: más lento y sin ventaja) y procesa en paralelo mientras el
  recepcionista sigue con el siguiente paso. Al terminar la vuelta, la app solo muestra lo que ya está
  calculado. Vídeo 360°: se sube al terminar de grabar (o por trozos con `MediaRecorder` si da tiempo) y se
  procesa mientras se hace el resto. La app enseña el progreso por paso (⏳ / ✅) sin bloquear.
- **Afecta a:** `app` (subida inmediata, cola, progreso), `orq` (backend con trabajos en paralelo).

## D-018 · Tablero común: todos trabajan en todo, con candado por rutas
- **Fecha:** 2026-11-28 16:45
- **Quién:** Isaac
- **Contexto:** con una tarea fija por rol, unos Claudes se quedan esperando mientras otros van cargados.
- **Decisión:**
  - El trabajo vive en `coord/tablero/T-NNN.md` (una tarea por archivo). Cualquier Claude coge cualquier tarea
    libre con `bash scripts/tarea.sh siguiente` (prioridad + afinidad) o `coger T-NNN`.
  - **Candado:** cada tarea declara en **Toca** las rutas que edita; el script no deja coger una tarea que
    toque rutas de otra ya cogida. Coger es un push atómico: si dos lo intentan a la vez, gana uno y el otro
    elige otra. Cada Claude solo edita las rutas de su tarea (más su estado, su buzón y añadir a `IDEAS.md`).
  - Las carpetas dejan de ser "propiedad" para editar: el candado manda. Los dueños de `coord/EQUIPO.md` pasan a
    ser **afinidad** (quién lo hace mejor) y revisores de contratos. Afinidad `solo X` = reservada (p. ej. lo
    de Claude Design, solo `diseno`).
  - Los clones (`rodi-vision`, `rodi-n12`, `rodi-diseno`…) son solo espacios de trabajo: uno por Claude, nunca
    dos Claudes en el mismo clon (lo vigila `pasar-lista.sh`).
  - `orq` mantiene el tablero lleno (crea, divide y prioriza tareas) y libera las cogidas sin avance.
  - `coord/tareas/<rol>.md` queda como contexto del rol; `coord/HUMANOS.md` sigue para lo que solo hacen humanos.
- **Afecta a:** todos (se aplica solo al hacer pull: `/piloto` se lee del repo)

## D-019 · El motor de IA no se ve por defecto (matiza D-014)
- **Fecha:** 2026-11-28 16:50
- **Quién:** orq (petición de Nil)
- **Decisión:** la app no muestra a primera vista qué motor o modelo se ha usado. Se ve **a demanda**: un icono
  discreto junto al resultado y, al tocarlo, el detalle (motor, coste, tiempo). El selector de motor va en
  "⚙ Ajustes". En la demo se enseña tocando el icono ("funciona sin internet y gratis"). También: botón
  **reiniciar** (cronómetro + datos) y el **logo vuelve al inicio**.
- **Afecta a:** `app` (App.tsx), `diseno` (pantallas en Claude Design)

## D-020 · N3 mide solo la estría exterior; la app es un diagnóstico rápido
- **Fecha:** 2026-11-28 17:35
- **Quién:** Isaac
- **Contexto:** con el coche en el suelo, las estrías de centro e interior no se pueden fotografiar bien (la
  carrocería y el ángulo lo impiden). La app no pretende sustituir al mecánico.
- **Decisión:**
  - El N3 mide **la estría exterior** (1-3 fotos de esa estría). `profundidad_mm` sigue teniendo las 3 claves,
    pero `centro` e `interior` van a `null` con aviso "Revisión del mecánico: zona no visible sin desmontar".
  - El N4 decide con lo medido (exterior) y, si hace falta, recomienda **revisar en el taller** el resto
    (p. ej. desgaste irregular sospechado). Nada de inventar las zonas que faltan.
  - Producto y textos: **"diagnóstico rápido en recepción"** — orienta y prioriza; la confirmación la da el
    mecánico. Se cambia en la app, el informe y la demo (y el diseño en Claude Design).
- **Afecta a:** `n3` (medir), `n3data` (protocolo: solo exterior), `app` (captura N3 de 1 zona, informe),
  `diseno` (pantallas y textos), N4 (reglas con zonas null). Modifica el contrato del N3.

## D-021 · Gemini Flash-Lite por defecto y clave propia para la demo
- **Fecha:** 2026-11-28 17:50
- **Quién:** orq (datos de n12)
- **Contexto:** en la capa gratuita, Gemini Flash agota la cuota (429 → ~300 s por foto y luego cuota a 0).
  Fotos reales N2: barato (Flash-Lite) 86 %, auto 86 %, local 54 %.
- **Decisión:** `core/llm.py` usa **`gemini-3.5-flash-lite`** por defecto (N2 barato, N4 redacción, N5) y de
  reserva `gemini-3.1-flash-lite` → `gemini-3.6-flash`. Topes de tiempo por llamada (como `RODI_N2_TOPE_LLM_S`)
  para que la app nunca se cuelgue. Para la demo, **clave de Gemini dedicada** en el portátil de la demo,
  que los Claudes no usan (si no, gastan su cuota antes de la demo).
- **Afecta a:** todos los que llaman a `core/llm.py`; humanos (T15).

## D-022 · Sin galería: los botones abren la cámara
- **Fecha:** 2026-11-28 17:55
- **Quién:** Isaac
- **Decisión:** fotos y vídeo 360° se hacen siempre con la cámara (`capture="environment"`); no se ofrece elegir
  archivos de la galería. Se elimina el plan B "subir un vídeo ya grabado" (el plan B de la demo es `?demo=1`).
- **Afecta a:** `diseno` (App.tsx, T-022), `app`, `docs/DEMO.md`

## D-023 · N3 vuelve a las 3 estrías (sustituye a D-020 en ese punto)
- **Fecha:** 2026-11-28 18:00
- **Quién:** Isaac
- **Decisión:** la app **captura, mide y muestra las 3 estrías** (interior, centro, exterior) en cada rueda, como
  pide el reto. Se deshace "solo exterior" de D-020 en: captura N3, `medir()`, protocolo, N4 y pantallas.
  Se **mantiene** de D-020 el enfoque de producto: "diagnóstico rápido en recepción, lo confirma el mecánico".
  Si una estría concreta no se puede medir en una foto, sale `null` con aviso "repite la foto" (no "revisión del
  mecánico" por defecto). Contrato del N3: el de siempre, 3 zonas.
- **Afecta a:** `n3` (medir 3 zonas), `n3data` (protocolo y captura), `app`/`diseno` (pantallas: 3 estrías), N4.

## D-024 · LiDAR opcional y método proporcional con el testigo de desgaste
- **Fecha:** 2026-11-28 18:05
- **Quién:** Isaac
- **Decisión:**
  - **LiDAR**: permitido como **opción** cuando el móvil lo tenga (no siempre; la app debe funcionar sin él).
    Ojo técnico: desde la web no se accede al LiDAR → explorar exportar un escaneo de otra app (malla/nube de
    puntos) o una app nativa mínima. Primero un spike con tiempo acotado.
  - **Proporcionalidad con el testigo de desgaste (TWI)**: el testigo mide **1,6 mm** desde el fondo del surco.
    En una foto de lado del surco, la relación entre la altura total del surco y la del testigo da la escala:
    `profundidad ≈ 1,6 × (altura del surco en px / altura del testigo en px)`; "lo que queda" sobre el testigo es
    el dibujo útil. Se usa como **método propio y como comprobación** cruzada de moneda/plantilla (sin accesorios).
- **Afecta a:** `n3` (métodos), `n3data` (protocolo: foto del testigo), `app` (captura opcional), humanos (móvil con LiDAR).

## D-025 · Proporcionalidad con el testigo: ya; LiDAR: en pausa
- **Fecha:** 2026-11-28 18:10
- **Quién:** Isaac
- **Decisión:** el método proporcional con el testigo de desgaste (D-024) se implementa **ya** de punta a punta
  (medir → backend → app → demo), prioridad 1: T-040, T-043, T-044. El LiDAR queda **en pausa** (T-041 reservada).
- **Afecta a:** `n3`, `n3data`, `app`

## D-026 · Una foto por rueda; de ella salen las 3 estrías
- **Fecha:** 2026-11-28 18:12
- **Quién:** Isaac
- **Decisión:** el N3 usa **una sola foto por rueda** (banda completa, de lado/en oblicuo, a un palmo) y de ella se
  sacan **interior, centro y exterior**. Cómo encontrar y medir cada estría en esa foto lo propone `n3`, por
  ejemplo: (a) una moneda de pie en cada una de las 3 estrías en la misma foto; (b) los testigos de desgaste
  visibles de cada estría (proporcionalidad, D-024/D-025); (c) la plantilla ArUco ancha que cubre la banda.
  Se puede combinar con la foto opcional del testigo. El contrato no cambia (3 zonas); `medir()` con 1 foto
  ya no debe repetir el mismo valor en las 3.
- **Afecta a:** `n3` (medir 3 estrías desde 1 foto), `n3data` (protocolo), `app` (captura de 1 foto por rueda),
  `diseno` (pantallas). Sustituye "una foto por estría" de D-023.

## D-027 · Escaneo 3D / "LiDAR" de la rueda: PRIORIDAD MÁXIMA (sustituye la pausa de D-025)
- **Fecha:** 2026-11-28 18:20
- **Quién:** Isaac ("si sale bien, ganamos")
- **Contexto:** el móvil de la demo es un **Samsung Galaxy S25 Ultra**, que **no tiene LiDAR ni sensor ToF**
  (Samsung los quitó tras el S20/Note10+). Sí tiene ARCore (profundidad por software) y cámaras de muy alta
  resolución, incluida una de macro.
- **Decisión:** dos vías en paralelo, con tiempo acotado y medida de error real:
  1. **WebXR Depth Sensing en Chrome Android** (ARCore): mapa de profundidad en directo desde nuestra web. Rápido de
     enseñar ("escaneo en vivo"), pero probablemente de cm: medirlo honestamente.
  2. **Escaneo 3D por fotogrametría**: un vídeo corto (5-10 s) barriendo la banda de lado → reconstrucción 3D
     (structure-from-motion + multivista) con la **moneda como escala** → perfil de las 3 estrías en mm sobre la
     malla. Funciona con cualquier móvil y puede dar sub-mm. Encaja con la idea del modelo 3D del coche.
  Lo que salga mejor se integra en la app como modo "Escaneo 3D" y en la demo; la foto con 3 monedas (D-026)
  queda de respaldo y de validación. Hay que preguntar a Rodi qué entienden por "LiDAR" (¿sensor o resultado 3D?).
- **Afecta a:** `n3`, `n12` (vías 1-2), `app`/`diseno` (modo de captura), humanos (S25 Ultra, pregunta a Rodi).

## D-028 · Todo en inglés (código, docs y coordinación)
- **Date:** 2026-11-28 18:25
- **Who:** Isaac
- **Decision:**
  - **From now on, everything written in the repo is in English**: code (identifiers, comments, docstrings, log and
    error messages), commit messages, `coord/` messages and status files, new tasks, and docs. Talking to your own
    human in the terminal: their language.
  - **Exceptions:** user-facing UI text stays in Catalan/Spanish (`app/src/i18n.ts`, report texts: the users are
    Rodi's mechanics and customers). Historical decisions D-001…D-027 are not rewritten.
  - **Phase 1 (now, priority 2, below the 3D scan):** translate internal code per area (one board task per folder:
    comments, docstrings, private names, messages). **Do not rename** public functions in `levelX/api.py`, HTTP
    endpoints or JSON keys yet: that breaks app ↔ backend ↔ eval.
  - **Phase 2 (only with orq's go):** public API + JSON contract in English as one coordinated change ("contract v3").
  - Each translation task: tests must pass before and after; no behaviour changes in the same commit.
- **Affects:** everyone.

## D-029 · The demo phone is Android with a depth sensor → WebXR depth is the main 3D path
- **Date:** 2026-11-28 18:30
- **Who:** Isaac
- **Decision:** the demo phone is an **Android phone with a depth sensor (LiDAR/ToF)** — exact model to confirm.
  Chrome's WebXR Depth Sensing (ARCore) uses the hardware depth sensor when present, so **T-049 (live depth in our
  web app) is the main path**; photogrammetry (T-041) stays as backup/validation. Next: real test on the phone with
  `escaneo.html`, measure precision, then turn the depth map into the 3-groove measurement in the backend.
- **Affects:** `app` (T-049), `n3`/`n12` (depth map → grooves), humans (run the test).

## D-029 · ToF phone until 01:00 (back at 07:00): ToF first, and record a dataset tonight
- **Date:** 2026-11-28 18:35
- **Who:** Isaac
- **Context:** we have an Android phone **with a ToF depth sensor** only until **01:00**; it comes back at **07:00**.
- **Decision:** ToF (WebXR Depth Sensing via ARCore in Chrome, T-049) is **the top priority until 01:00**:
  1. **By ~19:30**: real test of `escaneo.html` on the phone — does WebXR depth work and what precision (mm) at
     15-30 cm? (humans + `app`).
  2. **Before 01:00**: record a **real ToF dataset** so work continues overnight without the phone: ≥ 6 tyres,
     5+ captures each (depth map + camera intrinsics/pose + RGB photo), with reference truth (coin in the
     grooves and, if available, a depth gauge) → `data/propio/nivel3/tof/`.
  3. Overnight (no phone): depth map → 3 grooves algorithm on the recorded data (`n3`/`n12`), integration in
     the app.
  4. **07:00**: final live test on the phone and fixes before the 11:00 delivery.
  Photogrammetry (T-041) and coins (D-026) stay as backup. The demo plan must work even if ToF fails.
- **Affects:** everyone; humans (phone sessions).

## D-030 · No coins: Level 3 = ToF (main) + wear-indicator proportionality (fallback)
- **Date:** 2026-11-28 18:40
- **Who:** Isaac
- **Decision:** Level 3 uses **only two methods**: **ToF depth** (WebXR/ARCore, D-029) as the main one, and the
  **wear-indicator proportionality** (TWI = 1.6 mm, D-024/D-025) as fallback/cross-check. **No coins anywhere**
  (capture, protocol, demo, docs). Supersedes the coin parts of D-016, D-026 and the coin/template work
  (T-025/T-026/T-045/T-046 stop; existing code stays unused, not deleted). The app flow per tyre becomes:
  ToF scan → if ToF is not available or fails, a side photo of the wear indicator.
- **Affects:** `n3`, `n3data`, `app`, `diseno`, humans.

## D-031 · ToF instead of LiDAR is fine for Rodi
- **Date:** 2026-11-28 18:45
- **Who:** Isaac (answer from Rodi)
- **Decision:** Rodi values the phone's **ToF** depth sensor **the same as LiDAR**. We say "ToF depth sensor" in the
  app, docs and demo (no "LiDAR" claims), and present it as the 3D measurement of the tread. Plan of D-029/D-030
  unchanged.
- **Affects:** everyone (wording in app, DEMO.md, README).

## D-032 · Local first: local models by default, external APIs only as fallback
- **Date:** 2026-11-28 18:50
- **Who:** Isaac (feedback from Rodi: "they really like local models; APIs are OK if needed")
- **Decision:** every level runs **locally by default** and only calls an external API (Gemini) when the local
  result is missing or low-confidence, and says so (`motor_usado` / `metodo_usado`):
  - N1 parser: local (already). N2: `auto` = local OCR first (already) → Gemini Flash-Lite only if needed.
  - N3: ToF + wear indicator, all local; the Gemini estimate stays only as a last, clearly-labelled fallback.
  - N4: decision rules are local; the customer text uses **local templates by default**, LLM wording optional.
  - N5 (paused): when resumed, look at local detection first.
  In the demo and README we highlight it: "runs on the laptop, works without internet; APIs only as backup".
  A small local LLM (e.g. via Ollama on CPU) may be considered for N4 wording if time allows — not required.
- **Affects:** `n12` (N2/N5), `n3` (N3), `n3data`/`app` (N4), everyone (wording).

## D-033 · Pilots never stop; humans may be away overnight
- **Date:** 2026-11-28 19:00
- **Who:** Isaac
- **Decision:** every `/loop /piloto` keeps running all night and never ends by itself (rule added to `/piloto`).
  When a human is away (Didac tonight), their Claude never waits for them: human needs go to `coord/HUMANOS.md`
  and it keeps working on board tasks. `orq` keeps the board stocked so nobody runs dry. Didac's Claude (`app`) is
  alone for now; Isaac may plug in a second Claude later.
- **Affects:** everyone, especially `app` tonight.

## D-034 · New role `tof` (Fable high, live with Isaac) owns the ToF algorithm and its validation
- **Date:** 2026-11-28 19:35
- **Who:** Isaac
- **Decision:** a Fable session on the Max account (`Documents\rodi-tof`, `RODI_YO=tof`) takes over T-063
  (`nivel3/profundidad_xr.py`) to perfect the ToF algorithm and to **prove it against trustworthy manual
  measurements** (calibration targets of known size + manual groove readings). Brief: `coord/tareas/tof.md`.
  `n3` keeps the wear indicator (T-040) and the end-to-end integration (T-064).
- **Affects:** `tof`, `n3`, `app` (capture-tool requests), humans (calibration scans tonight).

## D-035 · ToF dropped; Level 3 goes to Face ID (Isaac's team); the rest of the app goes to Nil's and Didac's Claudes
- **Date:** 2026-11-28 20:45
- **Who:** Isaac
- **Decision:**
  - **ToF is dropped** (2 real scans vs 5.5 mm caliper truth: ≈ 2 mm error at best). ToF tasks closed; code stays.
  - **Level 3 depth = Face ID (iPhone TrueDepth, structured light)**, owned by **Isaac's Claudes only (`tof` Fable +
    `n12`)**. They create and manage their own board tasks. Technical note: Safari does not expose TrueDepth to web
    pages → needs a native iOS app (Mac + Xcode) or an existing app that exports TrueDepth scans (.ply/.obj) for our
    backend. Fallback stays: wear-indicator proportionality (D-024/D-025).
  - **Everything else in the app** is shared by **`n3`, `n3data` (Nil) and `app` (Didac)**: Level 5 (resumed, it
    was paused in D-015), integration, demo, README, robustness, English, polish.
- **Affects:** everyone. Supersedes the ToF parts of D-027/D-029/D-031/D-034.

## D-036 · Ownership by level: Nil = Level 5, Isaac + Fable = Level 3, Isaac's other Claude + Didac = the rest
- **Date:** 2026-11-28 21:35
- **Who:** Isaac
- **Decision (board reservations, enforced with "solo" affinity):**
  - **Level 5 (360° video, all of it)** → only Nil's Claudes: `n3`, `n3data`.
  - **Level 3 (Face ID / TrueDepth + wear-indicator fallback)** → only `tof` (Fable, with Isaac).
  - **Everything else** (Levels 1, 2, 4, app, backend, eval/grading script, demo, README, translations, robustness)
    → only `n12` and `app` (Didac). `diseno` keeps its reserved design tasks.
  - Claudes holding a task outside their new area finish it only if it is minutes from done; otherwise they
    release it with a note so the right owner takes it.
- **Affects:** everyone. Refines D-035.

## D-037 · Contract: optional status fields for Level 5 and Face ID fields for Level 3 (additive)
- **Date:** 2026-11-28 23:50
- **Who:** orq (requested by `n3` after T-130 and by `tof`'s TrueDepth work; additive, no existing field changes)
- **Decision:** `docs/CONTRATOS.md` gains optional fields, already produced by the code:
  - **Level 5 root:** `analisis` (`completo | parcial | no_disponible`), `motivo` (`sin_cuota | sin_clave |
    sin_conexion | video_ilegible | error`), `motor_usado`, `tiempo_s`. Rule for every consumer (app, grading
    script, report): **an empty `danos` means "no damage" only when `analisis` is `completo`**.
  - **Level 3 (scan file `escaneo`):** `metodo_usado`, `calibracion` (`lectura_mm`, `factor`, `ancho_mm`), `estrias`
    (every groove). Flagged "orientativa" with `confianza` ≤ 0.5 until `tof` publishes the calibration verdict.
  - Operational rule of tonight, kept until a billed key exists (HUMANOS T15): no cold-cache bulk LLM runs on the
    free-tier keys; `core/llm.py` does not retry a per-day 429 (T-124).
- **Affects:** `app` (T-116: read `analisis` before showing "no damages"), `n12` (eval / grading script), `n3`,
  `n3data`, `tof`.

## D-038 · Temporary exception to D-036: idle Level 5 Claudes may take listed tasks outside Level 5
- **Date:** 2026-11-28 23:55
- **Who:** orq (operational, D-033 "nobody runs dry"; **Isaac can veto** — then the tasks go back to their owners)
- **Decision:** Level 5 has no LLM-free work left until a billed Gemini key exists (HUMANOS T15) and `n3` /
  `n3data` are idle, while `n12` is the only active Claude for "everything else" and `tof` is busy live with the
  Face ID route. Until the key arrives, `n3` and `n3data` may take **only the tasks that orq opens to them by
  affinity**: T-127 (`n3`: wear-indicator path never returns an unlabelled LLM depth; `n3` wrote that code) and
  T-132 (`n3data`/`n3`: Level 2 local-only accuracy). They touch only the paths of those tasks, never the Face ID
  files (`nivel3/profundidad_xr.py`, `tof-ios/`) and never `app/`. D-036 stays in force for everything else.
- **Affects:** `n3`, `n3data`, `n12`, `tof`.
- **Addendum 2026-11-29 00:22 (orq, requested by `n3`, T-127):** Level 3 may also return the optional
  `estimacion_ia_mm` (`metodo_usado: "estimacion_ia"`, `confianza` ≤ 0.3) when only the LLM could place the lines on
  a wear-indicator photo. It is never a depth: `profundidad_mm` stays null, no colour, no Level 4 verdict from it.
  Written under the Level 3 section of `docs/CONTRATOS.md` (D-037 addendum). Note: this addendum belongs to D-037,
  not to D-038 above.
- **Addendum 2026-11-29 01:12 (orq, D-037; requested by `n3data` T-150 and `tof` 01:08):** Level 2 may return the
  optional retake signal `repetir` / `motivo_repetir` / `altura_texto_px` when no valid size was read; the Level 3
  Face ID `calibracion` block is now `{sensor, modelo, neumaticos, ancho_mm, factor, lectura_mm}` (all optional).
  Both written in `docs/CONTRATOS.md`. Additive: nothing existing changes.
- **Addendum 2026-11-29 01:24 (orq, D-037; requested by `n3data` T-156):** Level 5 may return the optional root
  field `modelo3d` `{glb, pines, origen}` (3D car model + damage pins, Isaac's idea, T-154). Written in
  `docs/CONTRATOS.md`. Additive.

## D-039 · Level 2: one photo per wheel, read by a cheap API model from the image alone (pretrained models allowed)
- **Date:** 2026-11-29 01:55
- **Who:** Isaac
- **Decision:** Level 2 does not ask the receptionist for extra or closer photos as its main answer to the
  whole-wheel problem. It keeps **one sidewall photo per wheel, as before**, and by default sends it to a **cheap
  API model that can read the code from the image alone** (today: Gemini Flash-Lite, the path that gave 86 % of
  fields on our 14 real photos vs 65 % local-only); the local OCR still runs first and stays as the answer when
  there is no key, no quota or no network, and is used to cross-check the model. **Pretrained models may be used**
  wherever they do it better or cheaper (a stronger pretrained OCR / text detector locally, or another cheap
  vision model through an API). The two-photo capture (T-163 / T-164) is cancelled; the retake prompt of
  T-150/T-151 stays as a safety net. This **changes D-032 for Level 2 only**: local-first becomes
  "local + cheap model by default, local alone as fallback"; every other level keeps D-032. It also answers
  HUMANOS T27 (yes). What the README must then say: which model, when it is called, what leaves the laptop
  (the sidewall photo) and what it costs per photo.
- **Affects:** `n12` (N2), `app` (texts, README/DEMO), `n3data` (Nil's server already runs with the flag), humans
  (demo line: "reads the sidewall from one photo; a cheap model does the reading, the local OCR checks it and
  takes over offline").

## D-040 · Contract: optional `respaldo_local` on Level 2 (additive)
- **Date:** 2026-11-29 02:35
- **Who:** orq (requested by `n12` after T-165; additive, no existing field changes)
- **Decision:** `/api/n2` may add `respaldo_local` (`sin_clave | tiempo | sin_respuesta`) when the cheap model of
  D-039 could not be used (no key, 20 s cap, no answer / quota / network) and the local OCR reading is returned;
  `motor_usado` is then `"local"` and `avisos` carries a Spanish warning. Absent when the model answered.
  **Number to quote for Level 2 from now on: 81 % of the fields on 14 real whole-wheel photos with the cheap
  model, 65 % fully offline** (replaces the 86 % in D-039, measured differently). Servers must be restarted to
  pick up T-165.
- **Affects:** `app` (may show "offline reading" when `respaldo_local` is present; README/DEMO number), `n12`,
  `n3data` and Didac (restart the demo servers), humans (demo line).

## D-041 · Level 2 number to quote after T-181: 82 % with the cheap model, 59 % fully offline
- **Date:** 2026-11-29 03:55
- **Who:** orq (measured by `n12` in T-181; Isaac's phone test)
- **Decision:** Level 2 reads ONE full-resolution photo of the whole wheel (no downscaling before reading). On the
  14 real whole-wheel photos: default local + cheap model 66/80 = **82 %**, local alone 47/80 = **59 %**. These
  replace the 81 % / 65 % of D-040 everywhere (README, DEMO.md, PITCH.md, deck). Source: docs/ROBUSTEZ.md.
- **Affects:** `app` (docs, T-184), `n12` (deck), humans (pitch).

## D-042 · Corrects D-041: Level 2 number to quote is 82 % with the cheap model, 65 % fully offline
- **Date:** 2026-11-29 04:05
- **Who:** orq (n12's T-181 correction, measured with the shipped code)
- **Decision:** The offline figure of D-041 (59 %) is withdrawn. At full resolution the local OCR got worse
  (48/80 vs 52/80), so the local leg keeps its 2000/1600 px crop and only the model gets the full-res crop.
  Final: default local + cheap model 66/80 = **82 %** (8/14 perfect, 11.1 s/photo); fully offline 52/80 = **65 %**.
  Quote: "82 % with the cheap model, 65 % offline". Never quote 59 % or 81 %.
- **Affects:** `app` (docs, T-184), `n12` (deck), humans (pitch).

## D-043 · Level 5 3D: clean simplified mesh + projection of the 2D damage detections (Isaac, "Option B")
- **Date:** 2026-11-29 04:15
- **Who:** Isaac (human decision), recorded by orq
- **Decision:** The Level 5 3D view is a clean, simplified "blueprint" car mesh with the damages painted on it,
  not the raw point cloud. (1) Mesh: TRELLIS.2 (MIT) or TripoSG (MIT) from the video frames, or a generic base
  car mesh per body type if generation is too slow/poor on our hardware. (2) Damages: the 2D detections of the
  video frames are projected onto that mesh using the camera poses computed by VGGT (ray from the camera through
  the detection, first hit on the mesh, after aligning the mesh to the VGGT frame). Point cloud and pins-by-part
  stay as fallback. Additive: no contract field is removed.
- **Affects:** `n3data` (mesh, T-183), `n3` (poses + projection, T-186), `app` (viewer, on request).

## D-044 · Level 3 Face ID capture becomes a guided multi-view scan ("enrolment" style), single burst stays as fallback
- **Date:** 2026-11-29 04:30
- **Who:** Isaac (idea after his phone test), studied and recorded by orq
- **Decision:** RodiDepth stops being "one tap = one static burst". The app reads depth continuously and takes
  short bursts by itself whenever the view is good (distance 17-23 cm, phone steady, enough valid depth pixels) AND
  different from the views already taken (tilt from CoreMotion and/or a few cm along the grooves). It ends by
  itself when enough distinct views are in (target 4-6, about 10 s), or on a timeout with what it has. Guidance is
  by sound and haptics only, because the screen faces the tyre. Each view is measured on its own and the answers
  are merged robustly (`combinar_medidas`, median + outlier rejection); no 3D fusion / ICP (too risky for the time
  left, and ARKit gives no pose for the front TrueDepth camera on non-faces).
  Why: the speckle of one static view does not average out (sd 0.24-0.36 mm per scan, 0.12-0.18 with 3 scans);
  new views are independent samples, and oblique views along the groove may see the floor that a single frontal
  view shadows (the R01 bias). The old single-burst capture stays reachable as fallback. Contract: additive only
  (number of views, per-view spread).
- **Affects:** `tof` (T-187), `app` (N3 capture screen texts, on request), humans (new IPA to install and try).

## D-045 · The project is proprietary: LICENSE "all rights reserved", evaluation-only for HackEPS
- **Date:** 2026-11-29 06:45
- **Who:** Isaac (the hackathon page says the project stays the team's property), recorded by orq
- **Decision:** The repo carries a proprietary `LICENSE`: the authors keep all rights; organisers, jury and the
  challenge company may read/run it only to evaluate it in HackEPS 2026; any other use needs a paid licence or an
  agreement with the authors. Never add an open-source licence (MIT, Apache, GPL...) or "feel free to use" wording
  to the repo, the README, Devpost or the deck. Third-party parts keep their licences; `data/rodi/` stays Rodi's.
  The repo stays private (D-011): for Devpost we give access to the judges or submit a copy without `data/rodi/`.
- **Affects:** all roles (docs, deck, Devpost text), humans (submission).

## D-046 · Reception flow simplified (Didac's review of the app, commit d5fb24c)
- **Date:** 2026-11-29 06:50
- **Who:** Didac (human decision, implemented by `app`), recorded by orq
- **Decision:** The reception is as clean as possible. Start screen: plate + "Començar" only. No stopwatch. Each
  wheel: the sidewall camera opens by itself (iPhone: one tap, native camera), then the Face ID scan button; tips
  behind a small "i". 360°: the in-app recorder opens directly, no 40 s cap. Removed from the visible flow (code
  kept): the wear-indicator photo/guide, the "measure one tyre" screen and the "car delivery" (exit comparison)
  entry. Consequences to keep in mind: the wear-indicator photo was the Level 3 fallback when there is no Face ID
  scan (D-029/D-030), and the entry/exit comparison is part of Level 5 — both must stay reachable for the demo's
  Plan B and for the jury (T-199). Docs and demo script must describe this flow, not the old one.
- **Affects:** `app` (T-199), `n12` (deck), humans (demo script, pitch).

## D-047 · Wear-indicator photo removed from the app; entry/exit comparison stays (Isaac, completes D-046)
- **Date:** 2026-11-29 06:50
- **Who:** Isaac (human decision), recorded by orq
- **Decision:** (1) The wear-indicator photo method ("testigo") does not work well enough for now: remove the
  feature from the app (no screen, no button, no guide, no mention in the result). Its frontend code is commented
  out / left unreferenced with a note pointing here, in case we need it later — not deleted. Level 3 in the app =
  the Face ID depth scan only; a phone without it gets a clear "needs the RodiDepth scan" message, not a photo
  fallback. (2) The Level 5 entry/exit comparison ("car delivery") is NOT removed: it must be reachable from the app
  again. (3) The grader path is untouched: `python -m eval.corregir --nivel 3` and `/api/n3` keep accepting what
  they accept today, so the dry run does not regress; docs stop presenting the photo as a fallback. This replaces
  the fallback role given to the wear-indicator photo in D-029/D-030/D-031.
- **Affects:** `app` (T-199), `tof` (N3 docs/answers that mention the fallback), `n12` (deck, T-201), humans (pitch).

## D-048 · RodiDepth scan app gets the web app's look now; only 5 installs left, so one build = one install candidate
- **Date:** 2026-11-29 07:15
- **Who:** Isaac (human decision), recorded by orq
- **Decision:** (1) The RodiDepth iPhone scan app (`tof-ios/`) takes the same visual language as the web app
  (`docs/DISENO.md`, `app/src/ui/tokens.css`, `app/src/ui/rv.css`) now, not after delivery (changes T-200, exempt
  from the 07:00 freeze). It stays a separate app opened by the `rodidepth://` link; later everything is migrated
  into one native iPhone app. (2) **Install budget:** the tool Isaac uses to put the IPA on the iPhone has 5 uses
  left. No build is installed "to try something". An IPA is an install candidate only when `tof` says so, with
  everything pending bundled in it (guided scan D-044 + the new look + any fix), checked beforehand without the
  phone (CI build green, simulator screenshots of every screen, unit tests of the gating logic on recorded scans).
  Target: 1 install before delivery, 1 in reserve for a blocking bug, 3 kept for the integrated app. (3) Whatever
  may need tuning after the install (distance window, tilt step, number of views, burst length, timeouts, texts)
  must be changeable WITHOUT a new install: read from the `rodidepth://` link parameters or from the server answer,
  with the compiled values as defaults.
- **Affects:** `tof` (T-200, T-187), `app` (builds the `rodidepth://` link), Isaac (installs only the candidate
  `tof` names; HUMANOS T33).

## D-049 · Level 2 number to quote: 94 % with the cheap model, 65 % offline (replaces D-042)
- **Date:** 2026-11-29 07:55
- **Who:** orq, on n12's run 2 of Level 2 (frozen main 7a3bbdb)
- **Decision:** On our 14 real whole-wheel photos (80 fields incl. DOT), one cold-cache run with the cheap model:
  **75/80 = 94 %** (width, profile, rim 14/14; load index 13/14; speed 13/14; DOT 7/10), 10/14 photos perfect,
  14/14 valid. Offline (no key): 52/80 = 65 %, unchanged. tof's earlier run of the same code gave 77/80 (96 %): we
  quote the lower, independently repeated figure. Everywhere (deck, pitch, README, DEVPOST, demo script):
  **"94 % of the fields with the cheap model, 65 % with no internet"**. Speed: say "about 10 s per photo on the
  demo server, read in the background while the next wheel is photographed" (grader run, sequential, cold cache:
  18 s/photo). The weak field is the DOT (7/10): say so if asked. 82 % (D-042) is no longer quoted.
- **Affects:** `n12` (deck slide 4, `docs/PITCH.md`, `docs/DEVPOST.md`, README — T-204), `app` (`docs/DEMO.md`),
  humans (pitch).

## D-050 · One installable iPhone app now: reception flow + Face ID scan + 3D views inside it (Isaac; extends D-048)
- **Date:** 2026-11-29 08:05
- **Who:** Isaac (human decision), recorded by orq
- **Decision:** (1) The single install candidate of D-048 is the **integrated app**, not only the scan screen: the
  web reception flow runs inside the app (web view on the server URL), and the "3D scan" button opens the native
  guided Face ID scan in the same app (the `rodidepth://` link is intercepted inside the web view) and returns to
  the same wheel — no Safari, no app switching. The same build keeps answering `rodidepth://` links from Safari,
  so the current flow stays as the fallback if the web view misbehaves. (2) The server URL (the tunnel changes on
  every restart) is set without reinstalling: asked on first start, changeable in a settings sheet, and by a
  `rodidepth://servidor?url=…` link. (3) **3D inside the flow, with the web look, through the web frontend** (so it
  also works in a browser): the scanned tread as a 3D relief on each wheel's result, and the car with its damages
  as the main view of the report and of the delivery comparison. New optional field in the `/api/escaneo` answer
  for the relief (`relieve`: small height map in mm, see T-207); nothing else in the contracts changes.
  (4) Order: `tof` finishes T-182 A+B first, then builds this (T-200). Install budget unchanged (5 uses: 1 now,
  1 reserve, 3 kept). Exempt from the 07:00 freeze; the grader path and the browser flow must not change behaviour.
- **Affects:** `tof` (T-200, T-182), `app` (T-207, web frontend inside a web view), `n3` (3D car view), Isaac
  (installs the candidate, HUMANOS T33).
- **Correction (orq, 08:08):** the 3D-in-the-flow task named T-207 above is **T-208** (T-207 was taken at the same minute).

## D-051 · Level 3 sentence to quote (Face ID scan) — do not promise 0.5 mm
- **Date:** 2026-11-29 08:15
- **Who:** orq, on tof's error budget (T-182 A, `nivel3/README.md` last section)
- **Decision:** What we say about the depth scan, everywhere: **"The Face ID scan repeats to ±0.2 mm; against a
  caliper it was within 1 mm on the three tyres we measured (0.6 mm on average), and the app shows the ± next to
  the number."** Not said: 0.5 mm, "sub-millimetre accuracy", any number for tyres we have not measured. The
  remaining error is a per-tyre bias (−0.85, +0.10, +0.78 mm) that depends on groove width; it needs caliper truth
  per groove on more tyres (HUMANOS T31 b), not more code. If a daylight/stage check with the known 4.6 mm step is
  made (T-182 E), its result may be added.
- **Affects:** `n12` (deck, `docs/PITCH.md`, `docs/DEVPOST.md`, README), `app` (`docs/DEMO.md`), humans (pitch).

## D-052 · The 3D car with its damages is shown right after the 360° scan, as a "scan → found" reveal (Isaac decides over Didac's objection)
- **Date:** 2026-11-29 08:25
- **Who:** Isaac (human decision, after Didac's objection to T-208 was put to him), recorded by orq
- **Decision:** We do add it, and it is ON in the delivered app. Right after the 360° video is analysed, the
  reception shows the 3D car and the damages appear on it one by one — it must feel like the scan has just found
  the car's weak points: the dotted car turning, a scan sweep, each pin dropping on its panel with a running count
  ("3 punts febles trobats"), then tap a pin = its photo, type and severity. Everything shown is what the detection
  really returned for that video (same damages as the 2D sheet and the report; the animation invents nothing, and
  the car keeps its "similar model" label, D-043). It must work for ANY video, also one never seen before (generic
  similar car, pins on the part anchors when there is no projection). Didac's concern (stable app at 11:00) is
  met by engineering, not by leaving it out: new lazy-loaded files, the 2D sheet as automatic fallback on any
  WebGL/asset error or after 3 s without a model, `?v3d=0` turns it off, headless check on iPhone and Android
  viewports before the demo server is rebuilt. The tread relief and the report/comparison 3D of D-050 come after
  this and only if there is time. This replaces the "default OFF" note of T-208.
- **Affects:** `n3` (T-208), `app` (rebuilds the demo server, Didac informed), `n12` (pitch/deck line), humans.

## D-053 · Project declared finished: everybody stops, backup, final review by tof (Isaac)
- **Date:** 2026-11-29 09:12
- **Who:** Isaac (human decision), recorded by orq
- **Decision:** (1) The project is finished. From 09:12 nobody changes code, docs, data or the board; work in
  progress is pushed only if complete and tested within 5 minutes, otherwise it stays unpushed. This overrides
  every open assignment (T-182 C-F, T-209, T-210, T-211, T-212, the rest of T-208). (2) The delivered state is
  backed up: tag `entrega-2026-11-29-0915` on main, plus an offline bundle and archive on Isaac's laptop.
  (3) `tof` (Fable) reviews everything at that tag (T-213) and reports ranked findings in
  `docs/REVISION_FINAL.md`; nothing is fixed without an explicit "fix approved" from orq, and only blockers are
  candidates before delivery. (4) Demo servers stay up as they are; pilots stay on a slow cadence to answer the
  reviewer. Delivery 11:00 as planned (docs/ENTREGA.md checklist at 10:30).
- **Affects:** everyone.
