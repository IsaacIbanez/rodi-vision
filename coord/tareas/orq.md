# Tarea de orq — Traspaso: terminar el setup y llevar la fase de ideas

- **Asignada por:** Isaac (traspaso desde el chat de claude.ai) · **Fecha:** 2026-11-28 12:55 · **Revisión:** 1
- **Próximo punto de control:** cuando las ideas estén cerradas → `/orquestar reparto`

## Objetivo
Dejar a las 3 personas con sus 6 Claudes funcionando y coordinados, cerrar la fase de
ideas con pruebas rápidas sobre datos reales y lanzar el reparto. Tú (Claude de `orq`,
cuenta Max) llevas esto con Isaac desde la terminal.

## Dónde estamos (hecho)
- Repo privado `IsaacIbanez/rodi-vision` creado y con el esqueleto de coordinación
  (CLAUDE.md, docs/, coord/, scripts/, comandos `/sync` `/estado` `/mensaje` `/decision`
  `/orquestar`, hooks de inicio y de prompt). Probado en Linux con 2 clones simulados.
- Reparto de personas: Isaac = A (`orq` + `n12`), Nil = B (`n3data` + `n3`),
  Didac = C (`app` + `n5`). Está en `CLAUDE.md` y `coord/EQUIPO.md`.
- Invitados como colaboradores en GitHub: `DidacDEV` y `nmrch` (pendiente de que acepten).
- Isaac ya tiene `claude2` en su perfil de PowerShell y dos clones:
  `Documents\rodi-vision` (orq) y `Documents\rodi-n12` (n12).

## Pendiente (en este orden)
1. **Subir cambios locales**: puede haber cambios sin commit en este clon (CLAUDE.md,
   EQUIPO.md, SETUP_PUESTO.md, nuevo-puesto.ps1, .gitattributes, esta tarea). Revísalo con
   `git status` y publícalos (commit + `git pull --rebase --autostash` + push).
   Si existe `coord/estado/isaac.md` (de antes de los roles), bórralo en ese commit.
2. **Clon de n12**: `git pull` en `..\rodi-n12` y comprobar que su
   `.claude\settings.local.json` tiene `RODI_YO = n12`.
3. **Comprobar el puesto de Isaac**: `/status` en los dos paneles (cuentas distintas;
   la Max en este), y `/estado` en ambos roles.
4. **Nil y Didac**: que acepten la invitación, clonen y digan a su Claude
   "ayúdame a montar mis dos Claudes, mis roles son …" (guía: `docs/SETUP_PUESTO.md`).
   Confirmar con Isaac que `nmrch` es la cuenta de GitHub de Nil; si no, pedir su usuario.
   ⚠️ `scripts/nuevo-puesto.ps1` NO se ha probado en Windows: vigila el primer uso y corrige
   si falla. Los hooks en Windows necesitan Git Bash.
5. **Créditos de API (cuenta Max)**: el plan Max incluye 100 $/mes de créditos para la
   Claude Platform; se activan vinculando una organización de la Claude Console al plan.
   No sirven para Claude Code. Crear una API key por persona, repartirlas por privado y
   ponerlas solo en `.env` (nunca en el entorno de la terminal: Claude Code podría usar la
   key en vez de la suscripción). Isaac hace los pasos en la web; tú le guías.
6. **Calendario**: preguntar a Isaac el horario de la HackEPS (inicio, entrega, demo) y
   rellenar `coord/EQUIPO.md` → Calendario. `/orquestar` lo necesita.
7. **Preguntas a Rodi**: que alguien vaya con `docs/PREGUNTAS_RODI.md` (lo más importante:
   formato del script y JSON; si en el nivel 3 su juego de prueba seguirá nuestro protocolo
   y admite un accesorio; cómo evalúan el nivel 5). Apuntar respuestas en ese archivo.
8. **Pruebas rápidas (20-30 min cada una) para decidir enfoques**:
   - A (Isaac): parser del nivel 1 + pasar fotos reales de flanco a un LLM de visión.
   - B (Nil): nivel 3 con neumáticos y profundímetro: fotos con moneda/regla/luz rasante
     y comparar con medidas reales. Decide el enfoque del nivel 3.
   - C (Didac): un vídeo 360° a Gemini y comparar con los daños anotados.
   Resultados → `docs/IDEAS.md`.
9. **Cerrar ideas** (reunión de 15 min) → `/orquestar reparto` (con Fable).

## Contexto del chat que no está en otros docs
- Estrategia: 1 → 2 → 4 → 5 asegurados y el 3 en paralelo desde el principio (300 puntos y
  desempate). Más vale un nivel bien resuelto que cinco a medias. Entrada manual en cada paso.
- Fable: solo en esta cuenta y hasta la mitad del límite semanal del Max. Usarlo para el
  reparto, las revisiones cada 3-4 h y el nivel 3; el día a día, con Opus/Sonnet.
- Hardware para el nivel 3 que salió en la lluvia de ideas: láser de línea (o nivel láser de
  ferretería) con soporte a ángulo fijo → triangulación por debajo del mm; marcador ArUco
  o moneda de 1 € como escala; luz rasante; lente macro de clip. LiDAR del móvil: dudoso
  para ±0,5 mm (probar y medir). Nivel 2: luz rasante y polarizador contra reflejos.
  Un profundímetro Bluetooth probablemente no contaría ("con la cámara del móvil").
- La carpeta `.claude` del repo no se podía escribir desde el chat remoto; desde aquí sí.

## Hecho cuando
- [ ] Todo subido y los 6 Claudes dados de alta (6 archivos en `coord/estado/`)
- [ ] API keys repartidas y en `.env` de quien las necesite
- [ ] Calendario rellenado y preguntas a Rodi respondidas (las críticas)
- [ ] Pruebas rápidas apuntadas en `docs/IDEAS.md`
- [ ] `/orquestar reparto` lanzado

## Para empezar
Isaac te dirá "empieza con mi tarea". Ve punto por punto, pidiéndole lo que solo él puede
hacer (logins, webs, hablar con Rodi o con Nil y Didac).
