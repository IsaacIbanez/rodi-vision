# Monta un puesto con 2 Claudes en un portatil Windows (ver docs/SETUP_PUESTO.md).
# Uso (desde la carpeta del repo ya clonado):
#   powershell -ExecutionPolicy Bypass -File scripts\nuevo-puesto.ps1 -Rol1 orq -Rol2 n12
# Es idempotente: se puede repetir sin romper nada.

param(
  [Parameter(Mandatory = $true)][string]$Rol1,
  [Parameter(Mandatory = $true)][string]$Rol2
)

# 'Continue': en Windows PowerShell 5.1 el progreso de git (stderr) puede tratarse como error.
# Los fallos reales se comprueban con $LASTEXITCODE.
$ErrorActionPreference = 'Continue'
$roles = @('orq', 'n12', 'n3', 'n3data', 'app', 'n5')
foreach ($r in @($Rol1, $Rol2)) {
  if ($roles -notcontains $r) { throw "Rol '$r' no valido. Roles: $($roles -join ', ') (ver coord/EQUIPO.md)" }
}
if ($Rol1 -eq $Rol2) { throw 'Rol1 y Rol2 deben ser distintos.' }

function Set-RodiYo([string]$repo, [string]$rol) {
  $dir = Join-Path $repo '.claude'
  if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
  $file = Join-Path $dir 'settings.local.json'
  # WriteAllText escribe UTF-8 sin BOM (un BOM puede romper el JSON)
  [IO.File]::WriteAllText($file, ('{"env":{"RODI_YO":"' + $rol + '"}}'))
  Write-Host "  [ok] $file -> RODI_YO=$rol"
}

$repo1 = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$repo2 = Join-Path (Split-Path $repo1 -Parent) "rodi-$Rol2"

Write-Host "1) Primer clon: $repo1"
Set-RodiYo $repo1 $Rol1

Write-Host "2) Segundo clon: $repo2"
if (-not (Test-Path (Join-Path $repo2 '.git'))) {
  $url = "$(git -C $repo1 remote get-url origin)".Trim()
  if (-not $url) { throw 'El primer clon no tiene remoto origin.' }
  git clone -q $url $repo2
  if ($LASTEXITCODE -ne 0) { throw 'git clone ha fallado.' }
} else {
  Write-Host '  [ok] ya existia, no se vuelve a clonar'
}
Set-RodiYo $repo2 $Rol2
foreach ($k in @('user.name', 'user.email')) {
  $v = git -C $repo1 config --get $k
  if ($v) { git -C $repo2 config $k $v }
}

Write-Host '3) Comando claude2 en el perfil de PowerShell'
if (-not (Test-Path $PROFILE)) { New-Item -ItemType File -Force $PROFILE | Out-Null }
$func = 'function claude2 { $env:CLAUDE_CONFIG_DIR = "$HOME\.claude-cuenta2"; try { claude @args } finally { Remove-Item Env:CLAUDE_CONFIG_DIR -ErrorAction SilentlyContinue } }'
if (Select-String -Path $PROFILE -Pattern 'function claude2' -Quiet) {
  Write-Host "  [ok] ya estaba en $PROFILE"
} else {
  Add-Content -Path $PROFILE -Value $func
  Write-Host "  [ok] anadido a $PROFILE"
}

Write-Host '4) Politica de ejecucion para tu usuario'
$pol = Get-ExecutionPolicy -Scope CurrentUser
if ($pol -eq 'Undefined' -or $pol -eq 'Restricted') {
  # Al ejecutarse con -ExecutionPolicy Bypass, Windows avisa de que el ambito Process lo
  # "sobrescribe"; el cambio en CurrentUser se aplica igualmente.
  try { Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force -ErrorAction Stop } catch { }
  Write-Host "  [ok] CurrentUser -> $(Get-ExecutionPolicy -Scope CurrentUser)"
} else {
  Write-Host "  [ok] ya era $pol"
}

if ($env:ANTHROPIC_API_KEY) {
  Write-Host ''
  Write-Host 'AVISO: ANTHROPIC_API_KEY esta definida en el entorno. Quitala: Claude Code podria usarla en vez de tu suscripcion.' -ForegroundColor Yellow
}

Write-Host ''
Write-Host 'Listo. Siguientes pasos:' -ForegroundColor Green
Write-Host '  a) Cierra y vuelve a abrir Windows Terminal.'
Write-Host '  b) Alt+Shift+D para tener dos paneles.'
Write-Host "  c) Panel 1: cd `"$repo1`" ; claude"
Write-Host "  d) Panel 2: cd `"$repo2`" ; claude2"
Write-Host '  e) Primer login de claude2: abre la URL de login en una ventana de INCOGNITO con tu SEGUNDA cuenta.'
Write-Host '  f) /status en cada panel (cuentas distintas) y /estado empezando.'
