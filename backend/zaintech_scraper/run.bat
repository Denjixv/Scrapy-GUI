@echo off
REM Thin wrapper — logic is in run.ps1 (PowerShell).
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1"
if errorlevel 1 pause
