<#
Rodi Vision demo server, low-memory mode (T-105).

    powershell -ExecutionPolicy Bypass -File scripts\demo.ps1            # backend + tunnel
    powershell -ExecutionPolicy Bypass -File scripts\demo.ps1 -NoTunnel  # local only (http://localhost:8000)

What it does:
  1. Builds the web app (app/dist) only if it is missing or older than app/src, index.html or package.json.
  2. Starts ONE uvicorn process (1 worker, no --reload) that serves the API and the built app on one port.
     No Vite dev server.
  3. Starts a Cloudflare quick tunnel to that port and prints the public HTTPS URL for the phone.
  4. Every 5 s checks both processes and restarts whichever died (a restarted tunnel gets a NEW URL:
     it is printed again). Every minute it prints the backend RAM.
  Ctrl+C stops everything. Logs: data/cache/demo/*.log (outside git).
#>
param(
    [int]$Port = 8000,
    [switch]$NoTunnel,
    [switch]$NoBuild
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$LogDir = Join-Path $Root 'data\cache\demo'
New-Item -ItemType Directory -Force $LogDir | Out-Null

function Write-Info($msg) { Write-Host ("[demo {0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $msg) }

# ---------------------------------------------------------------- python
# T-171: a half-installed .venv (no uvicorn) made the backend die and restart every 5 s. Use the first Python
# that can really import the backend's dependencies; if none can, stop with the command that fixes it.
function Test-PythonDeps($exe) {
    try { & $exe -c "import uvicorn, fastapi, multipart" 2>$null | Out-Null; return ($LASTEXITCODE -eq 0) } catch { return $false }
}
$Python = $null
$candidates = @()
foreach ($cand in @('.venv\Scripts\python.exe', 'venv\Scripts\python.exe')) {
    $full = Join-Path $Root $cand
    if (Test-Path $full) { $candidates += $full }
}
$candidates += 'python'
foreach ($cand in $candidates) {
    if (Test-PythonDeps $cand) { $Python = $cand; break }
    Write-Info "$cand cannot import uvicorn/fastapi (dependencies not installed there)."
}
if (-not $Python) {
    Write-Host ''
    Write-Host '  The backend dependencies are not installed. Run, from the repo root:' -ForegroundColor Red
    $first = if ($candidates.Count -gt 1) { $candidates[0] } else { 'python' }
    Write-Host "    $first -m pip install -r requirements.txt" -ForegroundColor Yellow
    Write-Host '  then start this script again.' -ForegroundColor Red
    exit 1
}
Write-Info "Python: $Python"

# ---------------------------------------------------------------- 1. build app/dist if stale
function Test-DistStale {
    $index = Join-Path $Root 'app\dist\index.html'
    if (-not (Test-Path $index)) { return $true }
    $built = (Get-Item $index).LastWriteTime
    $sources = @(Get-ChildItem -Recurse -File (Join-Path $Root 'app\src')) +
               @(Get-Item (Join-Path $Root 'app\index.html'), (Join-Path $Root 'app\package.json') -ErrorAction SilentlyContinue)
    $pub = Join-Path $Root 'app\public'
    if (Test-Path $pub) { $sources += @(Get-ChildItem -Recurse -File $pub) }
    $newest = ($sources | Sort-Object LastWriteTime -Descending | Select-Object -First 1).LastWriteTime
    return ($newest -gt $built)
}

if (-not $NoBuild -and (Test-DistStale)) {
    Write-Info 'app/dist missing or stale: building the web app...'
    Push-Location (Join-Path $Root 'app')
    try {
        if (-not (Test-Path 'node_modules')) { npm ci; if ($LASTEXITCODE) { throw 'npm ci failed' } }
        npm run build; if ($LASTEXITCODE) { throw 'npm run build failed' }
    } finally { Pop-Location }
} else {
    Write-Info 'app/dist is up to date (no build).'
}

# ---------------------------------------------------------------- process helpers
function Stop-Tree($proc) {
    if ($proc -and -not $proc.HasExited) { & taskkill.exe /T /F /PID $proc.Id 2>$null | Out-Null }
}

function Start-Backend {
    $out = Join-Path $LogDir 'backend.log'
    $err = Join-Path $LogDir 'backend.err.log'
    $p = Start-Process -FilePath $Python -PassThru -NoNewWindow -RedirectStandardOutput $out -RedirectStandardError $err `
        -ArgumentList @('-m', 'uvicorn', 'backend.main:app', '--host', '0.0.0.0', '--port', "$Port", '--workers', '1')
    $null = $p.Handle  # keep the handle so ExitCode is readable after it dies
    Write-Info "backend started (pid $($p.Id)) on http://localhost:$Port"
    return $p
}

$Cloudflared = (Get-Command cloudflared -ErrorAction SilentlyContinue)
function Start-Tunnel {
    $out = Join-Path $LogDir 'tunnel.log'
    $err = Join-Path $LogDir 'tunnel.err.log'
    Remove-Item $err -ErrorAction SilentlyContinue
    $tunnelArgs = @('tunnel', '--no-autoupdate', '--url', "http://localhost:$Port")
    if ($Cloudflared) {
        $p = Start-Process -FilePath $Cloudflared.Source -ArgumentList $tunnelArgs -PassThru -NoNewWindow `
            -RedirectStandardOutput $out -RedirectStandardError $err
    } else {
        $p = Start-Process -FilePath 'cmd.exe' -ArgumentList (@('/c', 'npx', '-y', 'cloudflared') + $tunnelArgs) -PassThru `
            -NoNewWindow -RedirectStandardOutput $out -RedirectStandardError $err
    }
    $null = $p.Handle
    Write-Info "tunnel starting (pid $($p.Id))..."
    return $p
}

function Get-TunnelUrl {
    foreach ($f in @('tunnel.err.log', 'tunnel.log')) {
        $path = Join-Path $LogDir $f
        if (Test-Path $path) {
            $m = Select-String -Path $path -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' -ErrorAction SilentlyContinue |
                Select-Object -First 1
            if ($m) { return $m.Matches[0].Value }
        }
    }
    return $null
}

function Get-RamMb($proc) {
    # The Windows `python` launcher runs the real interpreter as a child process: add the children up.
    try {
        $ids = @($proc.Id) + @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$($proc.Id)" | ForEach-Object { $_.ProcessId })
        $bytes = ($ids | ForEach-Object { (Get-Process -Id $_ -ErrorAction SilentlyContinue).WorkingSet64 } | Measure-Object -Sum).Sum
        return [math]::Round($bytes / 1MB)
    } catch { return -1 }
}

# ---------------------------------------------------------------- 2-4. start + watchdog
$backend = Start-Backend
$tunnel = $null
$url = $null
if (-not $NoTunnel) { $tunnel = Start-Tunnel }
$tick = 0
try {
    while ($true) {
        Start-Sleep -Seconds 5
        $tick++
        if ($backend.HasExited) {
            Write-Info "backend DIED (exit $($backend.ExitCode)); see data\cache\demo\backend.err.log. Restarting..."
            $backend = Start-Backend
        }
        if (-not $NoTunnel) {
            if ($tunnel.HasExited) {
                Write-Info "tunnel DIED (exit $($tunnel.ExitCode)). Restarting: the phone URL WILL CHANGE."
                $url = $null
                $tunnel = Start-Tunnel
            }
            if (-not $url) {
                $url = Get-TunnelUrl
                if ($url) {
                    Write-Host ''
                    Write-Host "  PHONE URL: $url" -ForegroundColor Green
                    Write-Host "  check:     $url/api/salud" -ForegroundColor Green
                    Write-Host ''
                }
            }
        }
        if ($tick % 12 -eq 0) { Write-Info "alive | backend RAM $(Get-RamMb $backend) MB | $(if ($url) { $url } else { "http://localhost:$Port" })" }
    }
} finally {
    Write-Info 'stopping backend and tunnel...'
    Stop-Tree $tunnel
    Stop-Tree $backend
}
