@echo off
REM Single launcher: Electron + React + API if npm exists; else portable Python stack (start_portable.py).
REM   START.cmd        Quick start: skip root npm if Electron is already installed (avoids EBUSY locks).
REM   START.cmd deps   Force npm install in root + frontend (use after EBUSY or dependency changes).
REM   START.cmd check  Show paths + files only, then pause (no npm/electron).
setlocal EnableExtensions
title Scrapy GUI
cd /d "%~dp0"

if /i "%~1"=="check" goto :SanityCheck

echo == Cleaning zombie processes on port 8899 ==
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8899" ^| findstr "LISTENING"') do (
  echo [START] Killing process %%a on port 8899...
  taskkill /PID %%a /T /F >nul 2>&1
)

where npm >nul 2>nul
if errorlevel 1 goto :Portable

if /i "%~1"=="deps" goto :DepsOnly

REM ----- Full desktop (Electron) -----
call :NpmRootMaybe
if errorlevel 1 goto :Fail

if not exist "node_modules\electron\path.txt" (
  echo == Repairing Electron package - was incomplete ==
  rmdir /s /q "node_modules\electron" 2>nul
  call npm install electron@33.2.0 --save-dev --foreground-scripts --no-audit --no-fund
  if errorlevel 1 goto :Fail
)

if not exist "node_modules\electron\path.txt" (
  echo [WARN] Local electron still broken - using npm exec fallback; first run may download Electron to the npm cache.
)

echo == npm install and build frontend for Electron ==
pushd "frontend"
if not exist "node_modules\.bin\vite.cmd" (
  echo == Repairing frontend packages - was incomplete ==
  rmdir /s /q "node_modules" 2>nul
  call npm install --no-audit --no-fund
  if errorlevel 1 goto :PopFail
)
call npm run build
if errorlevel 1 goto :PopFail
popd

echo == Starting Electron - desktop window ==
set "SCRAPY_GUI_DEV="
if exist "node_modules\electron\path.txt" (
  call npx --yes electron .
) else (
  call npm exec --yes --package electron@33.2.0 -- electron .
)
if errorlevel 1 (
  echo.
  echo [ERROR] Electron exited with code %ERRORLEVEL%.
  echo If the window flashed closed, see: %%TEMP%%\scrapy-gui-electron-crash.log
  echo Fix a broken install with:  START.cmd deps
  pause
  goto :Fail
)

endlocal
exit /b 0

:NpmRootMaybe
REM EBUSY often happens when npm tries to replace electron/dist while another Electron process has files open.
if "%SCRAPY_GUI_START_NPM_UPDATE%"=="1" goto :NpmRootInstall
if exist "node_modules\electron\path.txt" (
  echo == Skipping root npm install - Electron already present. Set SCRAPY_GUI_START_NPM_UPDATE=1 or run START.cmd deps to update. ==
  exit /b 0
)
:NpmRootInstall
echo == npm install - project root ==
call npm install --no-audit --no-fund
if errorlevel 1 (
  echo.
  echo [TIP] EBUSY on electron: close all Scrapy GUI / Electron / VS Code windows using this folder, then run:  START.cmd deps
  exit /b 1
)
exit /b 0

:DepsOnly
echo == Forced dependency install - root and frontend ==
call npm install --no-audit --no-fund
if errorlevel 1 (
  echo [TIP] Close Electron apps locking node_modules\electron, then retry START.cmd deps
  goto :Fail
)
pushd "frontend"
call npm install --no-audit --no-fund
if errorlevel 1 goto :PopFail
popd
echo == deps done. Run START.cmd without args to build and launch. ==
pause
endlocal
exit /b 0

:SanityCheck
echo == Scrapy GUI - sanity check ==
echo Repo: %CD%
echo electron cli.js: 
if exist "node_modules\electron\cli.js" (echo   OK) else (echo   MISSING)
echo electron.exe:
if exist "node_modules\electron\path.txt" (echo   OK) else (echo   MISSING)
echo frontend\dist\index.html:
if exist "frontend\dist\index.html" (echo   OK) else (echo   MISSING - run: cd frontend ^&^& npm run build)
echo.
pause
endlocal
exit /b 0

:PopFail
popd
:Fail
echo.
echo [ERROR] Desktop step failed. See messages above.
echo Tip: exclude node_modules from sync. For cache issues see README - SCRAPY_GUI_LOCAL_APPDATA_USERDATA.
pause
endlocal
exit /b 1

:Portable
echo.
echo [ERROR] Node.js is required to run the Scrapy GUI Desktop application.
echo Please install Node.js (LTS) from https://nodejs.org
echo.
pause
endlocal
exit /b 1
