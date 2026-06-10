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
echo Please install Python, then run this file again.
pause
exit /b 1

:run_server
echo EduCore SMS is starting...
echo.
call "%~dp0SETUP_DOMAIN.bat"
if errorlevel 1 exit /b 1

"%PYTHON_EXE%" start_educore.py

if errorlevel 1 pause
