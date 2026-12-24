@echo off
setlocal
cd /d "%~dp0"
echo Building yokero from the current source, settings, images and sounds...
set "PYTHON_CMD=python"
python --version >nul 2>&1
if errorlevel 1 set "PYTHON_CMD=py"
%PYTHON_CMD% -c "import pygame, PyInstaller, PIL" >nul 2>&1
if errorlevel 1 (
    echo Install build dependencies first:
    echo   %PYTHON_CMD% -m pip install -r requirements.txt pyinstaller Pillow
    goto FAILED
)
echo Checking settings.toml...
%PYTHON_CMD% -c "import game_settings"
if errorlevel 1 goto FAILED
%PYTHON_CMD% -m PyInstaller --noconfirm --clean yokero.spec
if errorlevel 1 goto FAILED
echo Checking the packaged settings, images, sound effects and music...
pushd "dist" || goto FAILED
start "" /wait ".\yokero.exe" --check-assets
if errorlevel 1 (
    popd
    echo Packaged game check failed. Check settings, images and sounds before distributing.
    goto FAILED
)
popd
copy /Y "dist\yokero.exe" "yokero.exe" >nul
if errorlevel 1 goto FAILED
echo Build completed: %~dp0yokero.exe
if /I not "%~1"=="--no-pause" pause
exit /b 0
:FAILED
echo Build failed. Close the game before rebuilding; the root executable was not updated.
if /I not "%~1"=="--no-pause" pause
exit /b 1
