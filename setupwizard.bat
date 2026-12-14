@echo off
setlocal

set "SCRIPT_DIR=%~dp0"

where py >nul 2>&1
if %errorlevel%==0 (
    py -3 "%SCRIPT_DIR%setupwizard.py" %*
    goto :done
)

where python >nul 2>&1
if %errorlevel%==0 (
    python "%SCRIPT_DIR%setupwizard.py" %*
    goto :done
)

where python3 >nul 2>&1
if %errorlevel%==0 (
    python3 "%SCRIPT_DIR%setupwizard.py" %*
    goto :done
)

echo Error: Python 3 was not found in PATH.
echo Download Python 3.8+ from https://www.python.org/downloads/ and check "Add Python to PATH".

:done
echo.
pause
