@echo off
:: ============================================
:: FaceWatch - Quick Run Script
:: Use this to quickly start the app after initial setup
:: ============================================

title FaceWatch - Quick Start
color 0A

echo.
echo ============================================
echo    FaceWatch - Quick Start
echo ============================================
echo.

cd /d "%~dp0"

:: Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found!
    echo Please run start.bat first to set up the application.
    pause
    exit /b 1
)

:: Activate virtual environment
call venv\Scripts\activate.bat

echo [OK] Virtual environment activated
echo.
echo ============================================
echo    Starting FaceWatch...
echo ============================================
echo.
echo    URL: http://127.0.0.1:5000
echo.
echo    Press Ctrl+C to stop the server
echo ============================================
echo.

:: Start Flask application
python run.py

pause
