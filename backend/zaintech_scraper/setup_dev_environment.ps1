# One-shot: pip requirements + Playwright (all in one script — no nested .ps1 calls).
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_dev_environment.ps1
# Optional:  -PlaywrightAll  (install chromium+firefox+webkit instead of chromium only)

param(
    [switch]$PlaywrightAll
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
. "$PSScriptRoot\_ps_util.ps1"
$Py = Get-PythonLauncher

Write-Host "=== Step 1/2: pip install ===" -ForegroundColor Cyan
& $Py -m pip install --upgrade pip
$req = Join-Path $PSScriptRoot "requirements.txt"
if (-not (Test-Path $req)) { throw "Missing requirements.txt" }
& $Py -m pip install -r $req
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "=== Step 2/2: Playwright browsers ===" -ForegroundColor Cyan
if ($PlaywrightAll) {
    Write-Host "Installing ALL Playwright bundles..."
    & $Py -m playwright install
} else {
    Write-Host "Installing Chromium only (use -PlaywrightAll for all browsers)..."
    & $Py -m playwright install chromium
}

if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Done."
exit 0
