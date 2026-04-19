# Run the GUI (preflight + Universal Web Scraper). Prefer this over run.bat on locked-down Windows.
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
. "$PSScriptRoot\_ps_util.ps1"
$Py = Get-PythonLauncher
& $Py (Join-Path $PSScriptRoot "run_app.py")
exit $LASTEXITCODE
