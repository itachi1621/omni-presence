@echo off
setlocal EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

set "PYTHON_CMD="
where py >nul 2>&1
if %errorlevel%==0 (
    set "PYTHON_CMD=py -3"
) else (
    where python >nul 2>&1
    if %errorlevel%==0 (
        set "PYTHON_CMD=python"
    ) else (
        where python3 >nul 2>&1
        if %errorlevel%==0 (
            set "PYTHON_CMD=python3"
        )
    )
)

if "%PYTHON_CMD%"=="" (
    echo Error: Python 3 was not found in PATH.
    echo Download Python 3.8+ from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

if not exist "%SCRIPT_DIR%\config.json" (
    echo config.json not found. Launching setupwizard.py...
    %PYTHON_CMD% "%SCRIPT_DIR%\setupwizard.py"
    if not exist "%SCRIPT_DIR%\config.json" (
        echo Setup cancelled or config.json was not created.
        pause
        exit /b 1
    )
) else (
    echo Checking config.json for new template options...
    %PYTHON_CMD% "%SCRIPT_DIR%\setupwizard.py" --migrate
)

if not exist "%SCRIPT_DIR%\data" mkdir "%SCRIPT_DIR%\data"

echo Setting up virtual environment...
if not exist "%SCRIPT_DIR%\venv\Scripts\python.exe" (
    %PYTHON_CMD% -m venv "%SCRIPT_DIR%\venv"
)

"%SCRIPT_DIR%\venv\Scripts\python.exe" -m pip install --upgrade pip wheel
"%SCRIPT_DIR%\venv\Scripts\python.exe" -m pip install -r "%SCRIPT_DIR%\requirements.txt"

echo Adding silent auto-start shortcut to Windows Startup folder...
set "STARTUP_LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\OmniPresence.lnk"
set "LEGACY_LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\SteamPresence.lnk"
if exist "%LEGACY_LNK%" del /f /q "%LEGACY_LNK%"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; " ^
  "$sc = $ws.CreateShortcut('%STARTUP_LNK%'); " ^
  "$sc.TargetPath = '%SCRIPT_DIR%\venv\Scripts\pythonw.exe'; " ^
  "$sc.Arguments = '\"%SCRIPT_DIR%\main.py\"'; " ^
  "$sc.WorkingDirectory = '%SCRIPT_DIR%'; " ^
  "$sc.Description = 'Omni Presence for Discord'; " ^
  "$sc.Save()"

echo Starting Omni Presence silently in the background...
start "" /D "%SCRIPT_DIR%" "%SCRIPT_DIR%\venv\Scripts\pythonw.exe" "%SCRIPT_DIR%\main.py"

echo.
echo Done! Omni Presence is now running in the background and will start automatically on login.
echo Logs are written to: %SCRIPT_DIR%\data\omni-presence.log
echo To check health anytime: "%SCRIPT_DIR%\venv\Scripts\python.exe" "%SCRIPT_DIR%\main.py" --doctor
echo To uninstall later, run uninstall.bat.
echo.
pause
