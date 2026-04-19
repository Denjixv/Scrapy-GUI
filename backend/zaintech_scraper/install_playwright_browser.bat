@echo off
REM Thin wrapper — logic is in install_playwright_browser.ps1 (PowerShell).
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_playwright_browser.ps1" %*
if errorlevel 1 pause
