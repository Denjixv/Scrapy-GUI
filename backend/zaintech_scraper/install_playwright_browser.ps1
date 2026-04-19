# Download Playwright browser binaries (PowerShell).
# Default: Chromium only (smaller). Use -All for chromium+firefox+webkit.
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\install_playwright_browser.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\install_playwright_browser.ps1 -All

param(
    [switch]$All
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
. "$PSScriptRoot\_ps_util.ps1"
$Py = Get-PythonLauncher

if ($All) {
    Write-Host "Installing ALL Playwright browser bundles (Chromium, Firefox, WebKit)..."
    & $Py -m playwright install
} else {
    Write-Host "Installing Playwright Chromium (use -All for all browsers)..."
    & $Py -m playwright install chromium
}

exit $LASTEXITCODE
