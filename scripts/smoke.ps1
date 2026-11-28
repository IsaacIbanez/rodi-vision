<#
Demo-server smoke test (T-140): is the demo server healthy? (~1-2 min, zero cold LLM calls)

    powershell -ExecutionPolicy Bypass -File scripts\smoke.ps1                                   # http://localhost:8000
    powershell -ExecutionPolicy Bypass -File scripts\smoke.ps1 -Url https://xxxx.trycloudflare.com
    powershell -ExecutionPolicy Bypass -File scripts\smoke.ps1 -NoBrowser                        # API checks only

One line per check (OK / WARN / FAIL / SKIP + seconds), then VERDICT. Exit code 1 only on FAIL. Details: eval/smoke.py.
#>
param(
    [string]$Url = 'http://localhost:8000',
    [switch]$NoBrowser
)
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = 'python'
foreach ($cand in @('.venv\Scripts\python.exe', 'venv\Scripts\python.exe')) {
    if (Test-Path (Join-Path $Root $cand)) { $Python = Join-Path $Root $cand; break }
}
$pyArgs = @('-m', 'eval.smoke', '--url', $Url)
if ($NoBrowser) { $pyArgs += '--no-browser' }
& $Python @pyArgs
exit $LASTEXITCODE
