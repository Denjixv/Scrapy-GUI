# Start Microsoft Edge with remote debugging (CDP). Use PowerShell instead of cmd/start.
# Then in the app set CDP URL: http://127.0.0.1:9222
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File .\start_edge_cdp.ps1

$ErrorActionPreference = "Stop"

$edge64 = Join-Path $env:ProgramFiles "Microsoft\Edge\Application\msedge.exe"
$edge86 = Join-Path ${env:ProgramFiles(x86)} "Microsoft\Edge\Application\msedge.exe"
$edge = $null
if (Test-Path -LiteralPath $edge64) { $edge = $edge64 }
elseif (Test-Path -LiteralPath $edge86) { $edge = $edge86 }
else {
    throw "Microsoft Edge not found at standard paths. Install Edge or adjust paths in start_edge_cdp.ps1"
}

$ud = Join-Path $env:LOCALAPPDATA "Microsoft\Edge\User Data"

Write-Host "Starting Edge with remote debugging on port 9222"
Write-Host "User data: $ud"
Write-Host "After sign-in / Duo, set CDP URL in the scraper to http://127.0.0.1:9222"
Write-Host ""

$args = @(
    "--remote-debugging-port=9222",
    "--remote-allow-origins=*",
    "--user-data-dir=$ud",
    "--profile-directory=Default"
)
Start-Process -FilePath $edge -ArgumentList $args -WorkingDirectory $PSScriptRoot
