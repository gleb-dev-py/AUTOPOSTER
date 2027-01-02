@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3.13 -m venv .venv 2>nul || python -m venv .venv
    if errorlevel 1 (
        echo Failed to create virtual environment. Install Python 3.13 x64 first.
        exit /b 1
    )
)

echo Installing dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements-desktop.txt
if errorlevel 1 exit /b 1

where ISCC >nul 2>nul
if errorlevel 1 (
    if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" (
        echo Found Inno Setup 6.
    ) else (
        echo Installing Inno Setup 6 via winget...
        winget install --id JRSoftware.InnoSetup -e --silent --accept-package-agreements --accept-source-agreements
    )
)

echo Building PROJ and Windows installer...
".venv\Scripts\python.exe" scripts\build_desktop.py --skip-install --installer --clean
if errorlevel 1 (
    echo Build failed. See messages above.
    exit /b 1
)

echo.
echo Done! Installer is in dist_installer\PROJ-Setup-*.exe
endlocal
