# Build a SINGLE UniversalWebScraper.exe (no _internal folder to copy).
# Canonical rebuild entry — use PowerShell (not cmd) so downloads/pip/pyinstaller behave consistently.
# Run:  powershell -NoProfile -ExecutionPolicy Bypass -File .\build_exe.ps1
# Output: dist\UniversalWebScraper.exe
# First launch on any PC unpacks to a temp folder (a few seconds); antivirus may scan slowly.

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (Get-Command python -ErrorAction SilentlyContinue) {
    $Py = "python"
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $Py = "py"
} else {
    throw "Python not found (tried 'python' and 'py'). Install Python and retry."
}

Write-Host "Using: $Py"
Write-Host "Installing PyInstaller (if needed)..."
& $Py -m pip install --upgrade pip -q
& $Py -m pip install "pyinstaller>=6.0" -q

$Name = "UniversalWebScraper"
$Entry = "run_app.py"

if (-not (Test-Path $Entry)) {
    throw "Missing $Entry — run this script from the super web scrapper folder."
}

Write-Host "Running PyInstaller (one file)..."
# --collect-all playwright: embeds Playwright driver in the exe (larger file, fewer runtime errors).
# Remove that line if you need a smaller exe and accept possible Playwright driver issues.
& $Py -m PyInstaller --noconfirm --clean --windowed --name $Name --onefile `
  --paths "$PSScriptRoot" `
  --add-data "requirements.txt;." `
  --hidden-import=enterprise_archiver `
  --hidden-import=deps_setup `
  --hidden-import=playwright `
  --collect-all playwright `
  $Entry

$exePath = Join-Path $PSScriptRoot "dist\$Name.exe"

Write-Host ""
Write-Host "========== Single EXE build ==========" -ForegroundColor Cyan
Write-Host "Output file: dist\$Name.exe"
Write-Host "Copy ONLY this .exe to another PC (no extra folder)."
Write-Host "First run may take longer (unpack). If it fails to start, install:"
Write-Host "  Microsoft Visual C++ Redistributable x64"
Write-Host "  https://aka.ms/vs/17/release/vc_redist.x64.exe"
Write-Host "=======================================" -ForegroundColor Cyan
Write-Host ""

if (Test-Path $exePath) {
    $sizeMb = [math]::Round((Get-Item $exePath).Length / 1MB, 1)
    Write-Host "Done. Size: $sizeMb MB — $exePath"
} else {
    Write-Host "ERROR: dist\$Name.exe not found — see PyInstaller log above." -ForegroundColor Red
    exit 1
}
