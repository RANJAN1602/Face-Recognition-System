@echo off
setlocal enabledelayedexpansion

:: ============================================
:: FaceWatch - Setup Only Script
:: This script only installs dependencies without running the app
:: ============================================

title FaceWatch - Setup Only
color 0B

echo.
echo ============================================
echo    FaceWatch - Setup Only
echo    (Install Dependencies)
echo ============================================
echo.

set "PROJECT_DIR=%~dp0"
cd /d "%PROJECT_DIR%"

:: Check Python
echo [STEP 1/5] Checking Python...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found! Please install Python 3.8+ and add to PATH.
    pause
    exit /b 1
)
for /f "tokens=2" %%i in ('python --version 2^>^&1') do echo [OK] Python %%i found
echo.

:: Create virtual environment
echo [STEP 2/5] Setting up virtual environment...
if not exist "venv\Scripts\activate.bat" (
    python -m venv venv
    echo [OK] Virtual environment created
) else (
    echo [OK] Virtual environment exists
)
call venv\Scripts\activate.bat
echo.

:: Upgrade pip
echo [STEP 3/5] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo [OK] pip upgraded
echo.

:: Install dependencies
echo [STEP 4/5] Installing dependencies...
echo This may take a few minutes...
echo.

pip install Flask Flask-SQLAlchemy Flask-Login Flask-WTF Flask-Mail Flask-Migrate --quiet
pip install Werkzeug WTForms SQLAlchemy bcrypt itsdangerous --quiet
pip install opencv-python numpy Pillow imutils --quiet
pip install python-dotenv python-dateutil requests email-validator --quiet

echo.
echo [OK] All dependencies installed
echo.

:: Setup database
echo [STEP 5/5] Setting up database...

:: Create directories
if not exist "app\static\uploads\photos" mkdir "app\static\uploads\photos"
if not exist "app\static\uploads\captures" mkdir "app\static\uploads\captures"
if not exist "instance" mkdir "instance"
if not exist "logs" mkdir "logs"

:: Create .env
if not exist ".env" (
    (
        echo FLASK_APP=run.py
        echo FLASK_ENV=development
        echo FLASK_DEBUG=1
        echo SECRET_KEY=facewatch-secret-key-%RANDOM%%RANDOM%
        echo DATABASE_URL=sqlite:///facewatch.db
    ) > .env
)

:: Initialize database
set FLASK_APP=run.py
if not exist "instance\facewatch.db" (
    python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()" 2>nul
    flask seed-db 2>nul
    echo [OK] Database initialized
) else (
    echo [OK] Database exists
)

echo.
echo ============================================
echo    Setup Complete!
echo ============================================
echo.
echo To start the application, run:
echo    run.bat     (Quick start)
echo    OR
echo    start.bat   (Full check + start)
echo.
echo Default Login:
echo    Username: admin
echo    Password: admin123
echo.
pause
