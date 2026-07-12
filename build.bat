@echo off
echo Building executable file with PyInstaller

python --version >nul 2>&1
if errorlevel 1 (
    set PYTHON_CMD=py
) else (
    set PYTHON_CMD=python
)

%PYTHON_CMD% -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo Installing PyInstaller...
    %PYTHON_CMD% -m pip install pyinstaller
)

%PYTHON_CMD% -c "import PIL" 2>nul
if errorlevel 1 (
    echo Installing Pillow...
    %PYTHON_CMD% -m pip install Pillow
)

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist yokero.spec del /q yokero.spec

echo Starting build...

if exist "images\pod.png" (
    %PYTHON_CMD% -c "import PIL" 2>nul
    if not errorlevel 1 (
        %PYTHON_CMD% -m PyInstaller --onefile --windowed --name yokero --add-data "images;images" --icon="images\pod.png" main.py
    ) else (
        %PYTHON_CMD% -m PyInstaller --onefile --windowed --name yokero --add-data "images;images" main.py
    )
) else (
    %PYTHON_CMD% -m PyInstaller --onefile --windowed --name yokero --add-data "images;images" main.py
)

if errorlevel 1 (
    echo Build failed
    pause
    exit /b 1
)

if exist "dist\yokero.exe" (
    copy /Y "dist\yokero.exe" "yokero.exe" >nul
    echo Build completed successfully
    echo Created: yokero.exe
)

pause
