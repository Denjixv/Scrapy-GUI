# Download & install Python dependencies (pip). PowerShell only — no cmd.exe logic.
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File .\install_requirements.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
. "$PSScriptRoot\_ps_util.ps1"
$Py = Get-PythonLauncher

Write-Host "Upgrading pip..."
& $Py -m pip install --upgrade pip

$req = Join-Path $PSScriptRoot "requirements.txt"
if (-not (Test-Path $req)) { throw "Missing requirements.txt" }

Write-Host "Installing from requirements.txt..."
& $Py -m pip install -r $req
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Done."
exit 0
