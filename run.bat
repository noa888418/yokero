@echo off
cd /d "%~dp0"

REM 1. yokero.exe があればそれを起動（Python 不要）
if exist "yokero.exe" (
    echo 実行可能ファイルを起動中...
    start "" "yokero.exe"
    exit /b 0
)

REM 2. Python / py を探す（py を優先）
set "PYTHON_CMD="

py --version >nul 2>&1
if %ERRORLEVEL%==0 (
    set "PYTHON_CMD=py"
) else (
    python --version >nul 2>&1
    if %ERRORLEVEL%==0 (
        set "PYTHON_CMD=python"
    )
)

if "%PYTHON_CMD%"=="" goto NO_PYTHON

REM 3. pygame がインストールされているかチェック
"%PYTHON_CMD%" -c "import pygame" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo pygame をインストール中...
    "%PYTHON_CMD%" -m pip install pygame
    if %ERRORLEVEL% NEQ 0 goto PYGAME_ERROR
)

REM 4. Python でゲームを起動
echo Python でゲームを起動します...
"%PYTHON_CMD%" main.py
goto END

:NO_PYTHON
echo.
echo ========================================
echo Python が見つかりませんでした。
echo ========================================
echo.
echo 公式サイトから Python をインストールしてください:
echo     https://www.python.org/downloads/
echo.
pause
goto END

:PYGAME_ERROR
echo.
echo ========================================
echo pygame のインストールに失敗しました。
echo ========================================
echo.
echo コマンドプロンプトで次を実行してみてください:
echo     %PYTHON_CMD% -m pip install pygame
echo.
pause

:END
exit /b 0