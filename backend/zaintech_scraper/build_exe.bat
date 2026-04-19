@echo off
REM Rebuild EXE — all logic in build_exe.ps1 (PowerShell).
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_exe.ps1"
if errorlevel 1 pause
