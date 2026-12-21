@echo off
setlocal EnableExtensions
chcp 65001 >nul
title Eureka dev - kill clean
cd /d "%~dp0"

set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

set "PY="
if exist "D:\miniconda3\python.exe" set "PY=D:\miniconda3\python.exe"
if not defined PY for /f "delims=" %%P in ('where python 2^>nul') do if not defined PY set "PY=%%P"
if not defined PY (
  echo [ERROR] python not found. Install Python 3 and add it to PATH.
  goto :pause_or_exit
)

set "NOPAUSE=0"
for %%A in (%*) do if /i "%%~A"=="--no-pause" set "NOPAUSE=1"

echo ============================================================
echo    Kill-clean Eureka dev processes (kernel / bridge / electron / HSG / residue)
echo ============================================================
echo.
if "%~1"=="" echo    hint: --dry-run ^| --json ^| --graceful (opt-in) ^| --max-rounds N ^| --timeout-s S
if "%~1"=="" echo.
"%PY%" "%~dp0kill_eureka_dev.py" %*
set "RC=%ERRORLEVEL%"
echo.

:pause_or_exit
if "%NOPAUSE%"=="1" goto :done
pause
:done
endlocal
exit /b %RC%
