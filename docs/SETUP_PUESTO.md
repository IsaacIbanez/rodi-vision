# Montar un puesto: 2 Claudes en un portátil

> Para Claude: si el usuario pide montar su puesto, su segundo Claude o "tener los dos
> Claudes", guíale con esta página paso a paso. Puedes ejecutar tú el paso 2
> (el script) si te da permiso; los pasos 3-5 los hace él (abrir terminales e iniciar sesión).

Cada persona lleva **2 roles** (ver `coord/EQUIPO.md`). Cada rol necesita:
- **su propio clon** del repo (si no, los dos Claudes se pisan archivos y el índice de git),
- **su `RODI_YO`** en `.claude/settings.local.json` de ese clon,
- **su cuenta** de Claude (la segunda se separa con la variable `CLAUDE_CONFIG_DIR`).

**¿Solo un Claude (Didac, rol `app`)?** No hace falta el script: clona el repo y crea
`.claude\settings.local.json` con `{"env":{"RODI_YO":"app"}}` (sin BOM). Abre `claude`,
comprueba que dice "eres el Claude de: app" y haz `/estado empezando`. Fin.

## 1. Requisitos
- Git, Claude Code y Windows Terminal.
- Trabajar en **PowerShell**, no en cmd: la línea debe empezar por `PS C:\...>`.
  Si empieza por `C:\...>` es cmd → escribe `powershell`.
  Recomendado: Windows Terminal → Configuración (Ctrl+,) → Inicio → Perfil predeterminado →
  Windows PowerShell → Guardar.

## 2. Ejecutar el script (desde el primer clon)
Desde la carpeta del repo que ya tienes clonado, con tus dos roles:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\nuevo-puesto.ps1 -Rol1 orq -Rol2 n12
```

El script:
1. Pone `RODI_YO = Rol1` en este clon.
2. Clona el repo otra vez al lado como `rodi-<Rol2>` y le pone `RODI_YO = Rol2`
   (copia tu nombre/correo de git).
3. Añade el comando `claude2` a tu perfil de PowerShell (abre Claude Code con la segunda
   cuenta, configuración en `~\.claude-cuenta2`).
4. Permite los scripts de perfil para tu usuario (`RemoteSigned`) si estaban bloqueados.

Es seguro repetirlo: lo que ya está hecho, lo salta.

## 3. Abrir los dos Claudes
1. **Cierra y vuelve a abrir** Windows Terminal (para cargar `claude2`).
2. **Alt+Shift+D** divide la ventana en dos paneles (Alt+flechas para moverte).
3. Panel 1 → `cd` al primer clon → `claude`
4. Panel 2 → `cd ..\rodi-<Rol2>` → `claude2`

## 4. Primer login de `claude2` (¡ojo!)
Si el navegador ya tiene abierta claude.ai con tu primera cuenta, autorizará esa sin
preguntar. Para evitarlo: **copia la URL de login que sale en la terminal y ábrela en una
ventana de incógnito** (Ctrl+Shift+N) con la **segunda** cuenta.

## 5. Comprobar
- `/status` en cada panel → cuentas distintas. La cuenta Max debe ser el panel de `orq`.
- Al arrancar, cada Claude dice "eres el Claude de: <rol>".
- En cada panel: `/estado empezando`.

## Problemas típicos
| Síntoma | Causa → solución |
|---|---|
| `"claude2" no se reconoce como un comando interno o externo` | Estás en cmd → `powershell`. Si sigue: repite el paso 2 y reabre la terminal. |
| `claude2 : El término no se reconoce` (en PowerShell) | No has reabierto la terminal → ciérrala o ejecuta `. $PROFILE`. |
| "la ejecución de scripts está deshabilitada" | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Los dos paneles tienen la misma cuenta | En el panel de `claude2`: `/logout`, salir, `claude2` otra vez y login en incógnito. |
| Sale el aviso de `RODI_YO` | Falta `.claude\settings.local.json` en ese clon → repite el paso 2. |
| Claude usa la API key en vez de la suscripción | Hay `ANTHROPIC_API_KEY` en el entorno de la terminal → quítala; la key solo va en `.env`. |

## macOS / Linux
```bash
git clone <url-del-repo> ../rodi-ROL2
echo '{"env":{"RODI_YO":"ROL2"}}' > ../rodi-ROL2/.claude/settings.local.json
echo 'alias claude2="CLAUDE_CONFIG_DIR=$HOME/.claude-cuenta2 claude"' >> ~/.zshrc   # o ~/.bashrc
```
