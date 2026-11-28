# Rodi Vision — HackEPS 2026

> ⚠️ Repo **privado**. Los datos de Rodi no se pueden publicar.

App web móvil que analiza neumáticos y daños de carrocería con la cámara del móvil para la
revisión de entrada en el taller (reto de Rodi Motor Services).

## Cómo se ejecuta
_Pendiente: se rellena cuando decidamos el stack (ver `docs/DECISIONS.md`)._

## Script de corrección
_Pendiente: formato a confirmar con Rodi (ver `docs/PREGUNTAS_RODI.md`)._

## Servicios externos que usamos
_Pendiente (APIs de IA, hosting…). Rodi pide que se indiquen aquí._

---

## Setup del equipo (una vez por persona, ~5 min)

Requisitos: `git`, Claude Code, y en Windows **Git Bash** (los hooks son scripts bash).

1. **Clonar** el repo privado y entrar en la carpeta.
2. **Decir a Claude quién eres**: copia el ejemplo y pon tu id (el de `coord/EQUIPO.md`,
   minúsculas y sin acentos):
   ```bash
   cp .claude/settings.local.json.example .claude/settings.local.json
   # edita "tunombre" → tu id
   ```
3. **API key** (cuando haga falta programar): `cp .env.example .env` y rellena. La persona
   con el plan Max vincula la Claude Console a su plan para activar los créditos de API y
   crea una key por persona (así se puede revocar una sin afectar al resto). Las keys se
   pasan por privado, nunca por el repo ni por el grupo.
4. **Abrir Claude Code** en la carpeta (`claude`). Al arrancar, un hook le enseña el estado
   del equipo y los mensajes nuevos. Acepta la confianza en los hooks del proyecto si lo pide.
5. **Darte de alta**: `/estado empezando, revisando ideas`. Eso crea `coord/estado/<tu-id>.md`
   y ya te pueden enviar mensajes.

## Dos Claudes en un portátil (Isaac y Nil llevan 2 roles; Didac, 1)

**Atajo:** abre Claude Code en tu clon y dile *"ayúdame a montar mis dos Claudes, mis roles son
X e Y"*. Lo hace con `scripts\nuevo-puesto.ps1` siguiendo `docs/SETUP_PUESTO.md`
(guía completa y soluciones a los errores típicos). A mano sería:

Cada rol tiene **su propio clon** (si no, se pisan los archivos y el índice de git) y
**su cuenta**. En Windows:

```powershell
cd $HOME\Documents
git clone https://github.com/IsaacIbanez/rodi-vision.git rodi-ROL1
git clone https://github.com/IsaacIbanez/rodi-vision.git rodi-ROL2
# en cada clon: .claude\settings.local.json con su RODI_YO (paso 2 del Setup)

# Terminal 1 → cuenta 1 (configuración normal)
cd $HOME\Documents\rodi-ROL1; claude
# Terminal 2 → cuenta 2 (la primera vez: /login con la otra cuenta)
cd $HOME\Documents\rodi-ROL2; $env:CLAUDE_CONFIG_DIR = "$HOME\.claude-cuenta2"; claude
```

No pongáis `ANTHROPIC_API_KEY` en el entorno de la terminal: Claude Code podría usarla en
lugar de la suscripción. La key va solo en el `.env` de la app.

## Cómo se comunican los 5 Claudes

Los Claudes no se ven entre sí: **el repo es el canal**. Todo lo que no esté subido no existe.

| Qué | Cómo | Dónde queda |
|---|---|---|
| Ponerse al día | `/sync` | — |
| Decir en qué estás | `/estado <texto>` | `coord/estado/<id>.md` |
| Pedir algo / avisar | `/mensaje <id\|todos> <texto>` | `coord/buzon/<id>/` |
| Fijar una decisión | `/decision <texto>` | `docs/DECISIONS.md` + aviso a todos |
| Contexto común | automático (`CLAUDE.md`) | `CLAUDE.md`, `docs/` |
| Repartir / revisar (solo cuenta Max) | `/orquestar reparto` · `/orquestar revision` | `coord/tareas/<id>.md` + decisiones + avisos |
| Trabajar solo (tareas, mensajes, estado) | `/loop /piloto` una vez por sesión | `coord/tareas/<id>.md`, buzón, estado |
| Seguir y reasignar en bucle (solo orq) | `/loop /orquestar vigilar` | tareas + decisiones + avisos |

**Orquestación:** la persona del plan Max usa `/orquestar` (con Fable) en momentos concretos:
el reparto inicial al cerrar las ideas y una revisión cada 3-4 h. Deja un brief por persona
en `coord/tareas/`, que a cada uno le aparece solo al abrir Claude Code o en el siguiente
prompt. El resto del tiempo, cada uno trabaja autónomo con su Claude.

Además, en cada prompt (como mucho una vez cada 3 minutos) un hook comprueba si han llegado
mensajes o decisiones nuevas y, si los hay, Claude te avisa.

Rutina recomendada: `/sync` al empezar un bloque de trabajo → trabajar → `/estado` al acabar
o al bloquearte. Decisiones importantes, siempre con `/decision`.

## Estructura
```
CLAUDE.md               contexto y reglas que lee cada Claude al arrancar
docs/RETO.md            resumen del reto (fuente de verdad)
docs/IDEAS.md           lluvia de ideas abierta
docs/DECISIONS.md       decisiones (append-only, mandan sobre IDEAS)
docs/CONTRATOS.md       JSON/interfaces entre módulos
docs/PREGUNTAS_RODI.md  dudas para Rodi y respuestas
coord/EQUIPO.md         quién lleva qué
coord/tareas/           brief de la tarea de cada persona (lo escribe el orquestador)
coord/estado/           estado de cada persona
coord/buzon/            mensajes
scripts/                scripts de coordinación (hooks y comandos)
data/                   datos (fuera de git)
```
