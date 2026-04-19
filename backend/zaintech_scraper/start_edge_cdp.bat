@echo off
REM Thin wrapper — logic is in start_edge_cdp.ps1 (PowerShell).
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_edge_cdp.ps1"
if errorlevel 1 pause
