@echo off
cd /d "%~dp0"

set "PYTHON_EXE=C:\Users\hp\AppData\Local\Programs\Python\Python312\python.exe"

if exist "%PYTHON_EXE%" goto run_server

where python >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_EXE=python"
  goto run_server
)

where py >nul 2>nul
if not errorlevel 1 (
  set "PYTHON_EXE=py"
  goto run_server
)

echo Python was not found on this computer.
pause
exit /b 1

:run_server
if "%EDUCORE_PORT%"=="" set "EDUCORE_PORT=8080"
set "OPEN_BROWSER=0"
"%PYTHON_EXE%" server.py
pause
