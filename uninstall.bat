@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"
set "STARTUP_LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\OmniPresence.lnk"
set "LEGACY_LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\SteamPresence.lnk"

echo Stopping any running Omni Presence background process...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*presence*main.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

if exist "%STARTUP_LNK%" (
    echo Removing Windows Startup shortcut...
    del /f /q "%STARTUP_LNK%"
)
if exist "%LEGACY_LNK%" (
    del /f /q "%LEGACY_LNK%"
)

if exist "%SCRIPT_DIR%\venv" (
    echo Removing virtual environment...
    rmdir /s /q "%SCRIPT_DIR%\venv"
)

echo.
echo Uninstallation complete. Your config.json and data\ folder were kept.
echo.
pause
