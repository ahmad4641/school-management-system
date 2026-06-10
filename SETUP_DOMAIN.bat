@echo off
cd /d "%~dp0"

set "DOMAIN=eduschool.test"
set "APP_URL=http://eduschool.test:8080/index.html"

powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $ok = [System.Net.Dns]::GetHostAddresses('%DOMAIN%') | Where-Object { $_.IPAddressToString -eq '127.0.0.1' }; if ($ok) { exit 0 } else { exit 1 } } catch { exit 1 }"
if not errorlevel 1 goto done

echo One-time domain setup required.
echo Windows permission popup aaye to Yes press karein.
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command "$script = Join-Path '%~dp0' 'setup_domain.ps1'; Start-Process -FilePath PowerShell -Verb RunAs -Wait -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',$script)"

powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $ok = [System.Net.Dns]::GetHostAddresses('%DOMAIN%') | Where-Object { $_.IPAddressToString -eq '127.0.0.1' }; if ($ok) { exit 0 } else { exit 1 } } catch { exit 1 }"
if errorlevel 1 (
  echo Domain setup complete nahi hua.
  echo SETUP_DOMAIN.bat ko right-click karke Run as administrator karein.
  pause
  exit /b 1
)

:done
echo Domain ready: %APP_URL%
exit /b 0
