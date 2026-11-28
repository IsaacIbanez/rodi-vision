# Rodi Vision — HackEPS 2026

> ⚠️ Repo **privado**. Los datos de Rodi no se pueden publicar.

App web móvil que analiza neumáticos y daños de carrocería con la cámara del móvil para la
revisión de entrada en el taller (reto de Rodi Motor Services).

## Cómo se ejecuta
Requisitos: Python 3.11+ y Node 20+. En Windows, `py` en lugar de `python` si no tienes el alias.

**1. Instalar**
```bash
python -m venv .venv                                 # Windows sin alias `python`: py -3 -m venv .venv
.venv\Scripts\Activate.ps1                           # PowerShell · Git Bash: source .venv/Scripts/activate · Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt                      # ~3 min la primera vez
cp .env.example .env                                 # pon tu GEMINI_API_KEY (ANTHROPIC_API_KEY opcional)
```
> Si PowerShell no deja ejecutar `Activate.ps1`: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
>
> **rapidocr en Windows** (OCR local, plan B del N2): si `pip` intenta reinstalar OpenCV y choca con
> `opencv-python-headless`, instálalo sin dependencias:
> `pip install --no-deps rapidocr_onnxruntime` y luego `pip install onnxruntime pyclipper shapely`.
> Comprobar: `python -c "from rapidocr_onnxruntime import RapidOCR"`.

**2. Arrancar (un solo proceso sirve API + app)**
```bash
cd app && npm ci && npm run build && cd ..           # app web → app/dist
uvicorn backend.main:app --host 0.0.0.0 --port 8000  # http://localhost:8000
npx -y cloudflared tunnel --url http://localhost:8000   # URL https://….trycloudflare.com para el móvil
```
La cámara del navegador exige HTTPS fuera de `localhost`: en el móvil se abre la URL del túnel.
Comprobar `https://…/api/salud` → los 5 niveles `"real"` y `"gemini": true`.
Desarrollo de la app: `cd app && npm run dev` (Vite en :5173 con proxy a :8000); sin backend:
`npm run dev:mock`. Más detalle en `app/README.md` y `docs/DEMO.md`.

| Endpoint | Entrada | Salida (docs/CONTRATOS.md) |
|---|---|---|
| `POST /api/n1` | JSON `{"texto": "205/55 R16 91V DOT 1221"}` | datos del neumático |
| `POST /api/n2` | multipart `imagen` | datos del neumático |
| `POST /api/n3` | multipart `imagenes[]` (1-3) + `posicion` (DI/DD/TI/TD) | profundidad por zona |
| `POST /api/n4` | JSON del vehículo | informe + recomendaciones |
| `POST /api/n5` | multipart `video` | `{"danos": [...]}` |
| `GET /api/salud` | — | qué niveles están conectados |

**3. Tests**
```bash
python -m pytest backend core eval nivel1 nivel2 nivel3 nivel4 nivel5 -q   # rápidos, sin Gemini
python -m pytest eval -q -m lento                  # integración que llama a Gemini (N2, N5; ~7 min)
RODI_LENTOS=1 python -m pytest eval -q             # todo
```
`eval/test_integracion.py` arranca el backend en memoria, llama a cada endpoint con entradas
pequeñas y valida cada respuesta contra el contrato (`core.esquemas.validar`).

## Script de corrección
```bash
python -m eval.corregir --nivel N --entrada <carpeta|archivo> --salida out.json
python -m eval.corregir --nivel N --entrada <carpeta> --salida <carpeta>/   # un JSON por elemento
```
Ejemplo: `python -m eval.corregir --nivel 1 --entrada codigos.txt --salida n1.json`
(un código por línea → `{"nivel", "total", "errores", "resultados": {"0001": {...}}}`).
Llama directamente a `nivelX/api.py` (sin servidor). Un elemento que falla no detiene el resto:
su resultado lleva `error` y `avisos`. Entrada por nivel (provisional hasta confirmar el formato
con Rodi): N1 `.txt`/`.csv` con un código por línea o un `.txt` por elemento · N2 una imagen por
elemento · N3 una subcarpeta por neumático con 1-3 fotos (posición deducida del nombre, p. ej.
`coche1_DI`) · N4 un `.json` de vehículo por elemento · N5 un vídeo por elemento.

## Servicios externos que usamos
- **Google Gemini API** (Google AI Studio, capa gratuita): lectura del flanco (N2), apoyo a la
  medición (N3, plan B), redacción del informe (N4) y detección de daños en vídeo (N5).
  Todas las llamadas pasan por `core/llm.py`.
- **Anthropic Claude API** (opcional, desactivada si no hay `ANTHROPIC_API_KEY`): segunda lectura.
- **RapidOCR** (local, en CPU, sin red; modelos PaddleOCR en onnxruntime): plan B del N2 sin APIs
  (`nivel2/ocr_local.py`, `leer_flanco(..., proveedor="local")`).
- **Cloudflare Tunnel** (`cloudflared`, sin cuenta): URL HTTPS temporal para abrir la app en el móvil.
- Librerías abiertas: FastAPI, OpenCV, Pillow, NumPy, React/Vite.
- Rodi permite enviar sus datos a IAs externas (D-011, sustituye a D-006 en ese punto).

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
3. **API key** (cuando haga falta programar): `cp .env.example .env` y pon tu
   `GEMINI_API_KEY` (gratis en Google AI Studio, una por persona; D-007). `ANTHROPIC_API_KEY`
   es opcional. Las keys nunca van al repo ni al grupo.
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
data/                   datos: rodi/ y propio/ en el repo privado (D-011); cache/, sintetico/, subidas/ fuera de git
```
