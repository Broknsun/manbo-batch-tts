@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Manbo Batch TTS

echo ============================================
echo   Manbo Batch TTS - txt to MP3 Generator
echo ============================================
echo.

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)
echo [OK] Python found

:: Check & install requirements
pip show requests >nul 2>&1
if %errorlevel% neq 0 (
    echo [INSTALL] Installing dependencies...
    pip install -r requirements.txt -q
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install requirements
        pause
        exit /b 1
    )
    echo [OK] Dependencies installed
) else (
    echo [OK] Dependencies ready
)

:: If txt file dragged onto bat, use it directly
if not "%~1"=="" (
    echo.
    echo [RUN] Processing: %~1
    python batch_tts.py "%~1" %2 %3 %4 %5 %6 %7 %8 %9
    pause
    exit /b
)

:: Otherwise enter interactive mode
echo.
echo ----------------------------------------------------------------------
echo   Drop a .txt file here, or type its path below.
echo   (Each line in the file = one audio clip)
echo ----------------------------------------------------------------------
echo.

set /p INPUT_FILE="Text file path: "

:: Remove surrounding quotes if user typed them
set INPUT_FILE=%INPUT_FILE:"=%

if "%INPUT_FILE%"=="" (
    echo No file specified, exiting.
    pause
    exit /b
)

if not exist "%INPUT_FILE%" (
    echo [ERROR] File not found: %INPUT_FILE%
    pause
    exit /b 1
)

echo.
echo [RUN] Processing: %INPUT_FILE%
python batch_tts.py "%INPUT_FILE%"
pause
