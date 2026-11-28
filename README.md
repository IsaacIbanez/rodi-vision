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

## Cómo se comunican los 6 Claudes

Los Claudes no se ven entre sí: **el repo es el canal**. Todo lo que no esté subido no existe.

| Qué | Cómo | Dónde queda |
|---|---|---|
| Ponerse al día | `/sync` | — |
| Decir en qué estás | `/estado <texto>` | `coord/estado/<id>.md` |
| Pedir algo / avisar | `/mensaje <id\|todos> <texto>` | `coord/buzon/<id>/` |
| Fijar una decisión | `/decision <texto>` | `docs/DECISIONS.md` + aviso a todos |
| Contexto común | automático (`CLAUDE.md`) | `CLAUDE.md`, `docs/` |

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
coord/estado/           estado de cada persona
coord/buzon/            mensajes
scripts/                scripts de coordinación (hooks y comandos)
data/                   datos (fuera de git)
```
