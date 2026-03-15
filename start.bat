@echo off
setlocal enabledelayedexpansion

:: ============================================
:: FaceWatch - Face Recognition Surveillance System
:: Automatic Setup and Launcher Script
:: ============================================

title FaceWatch - Setup and Launcher
color 0A

echo.
echo ============================================
echo    FaceWatch - Face Recognition System
echo    Automatic Setup and Launcher
echo ============================================
echo.

:: Set project directory
set "PROJECT_DIR=%~dp0"
cd /d "%PROJECT_DIR%"

echo [INFO] Project Directory: %PROJECT_DIR%
echo.

:: ============================================
:: STEP 1: Check Python Installation
:: ============================================
echo [STEP 1/7] Checking Python installation...
echo --------------------------------------------

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH!
    echo.
    echo Please install Python 3.8 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

:: Get Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo [OK] Python %PYTHON_VERSION% found
echo.

:: ============================================
:: STEP 2: Check/Create Virtual Environment
:: ============================================
echo [STEP 2/7] Checking virtual environment...
echo --------------------------------------------

if exist "venv\Scripts\activate.bat" (
    echo [OK] Virtual environment exists
) else (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment!
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created
)

:: Activate virtual environment
call venv\Scripts\activate.bat
echo [OK] Virtual environment activated
echo.

:: ============================================
:: STEP 3: Upgrade pip
:: ============================================
echo [STEP 3/7] Upgrading pip...
echo --------------------------------------------

python -m pip install --upgrade pip --quiet
if %errorlevel% neq 0 (
    echo [WARNING] Could not upgrade pip, continuing anyway...
) else (
    echo [OK] pip upgraded
)
echo.

:: ============================================
:: STEP 4: Install Dependencies
:: ============================================
echo [STEP 4/7] Installing dependencies...
echo --------------------------------------------

:: Check if requirements.txt exists
if exist "requirements.txt" (
    echo [INFO] Installing from requirements.txt...
    pip install -r requirements.txt --quiet
    if %errorlevel% neq 0 (
        echo [WARNING] Some packages from requirements.txt failed, installing individually...
        goto :install_individual
    )
    echo [OK] Dependencies installed from requirements.txt
) else (
    :install_individual
    echo [INFO] Installing packages individually...
    
    :: Core Flask packages
    echo   - Installing Flask and extensions...
    pip install Flask Flask-SQLAlchemy Flask-Login Flask-WTF Flask-Mail Flask-Migrate --quiet 2>nul
    
    :: Security and utilities
    echo   - Installing security packages...
    pip install Werkzeug WTForms SQLAlchemy bcrypt itsdangerous --quiet 2>nul
    
    :: Image processing
    echo   - Installing image processing packages...
    pip install opencv-python numpy Pillow imutils --quiet 2>nul
    
    :: Other utilities
    echo   - Installing utility packages...
    pip install python-dotenv python-dateutil requests email-validator --quiet 2>nul
    
    echo [OK] Core dependencies installed
)

echo.

:: ============================================
:: STEP 5: Verify Critical Dependencies
:: ============================================
echo [STEP 5/7] Verifying critical dependencies...
echo --------------------------------------------

set MISSING_DEPS=0

:: Check Flask
python -c "import flask" 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Flask not installed
    set MISSING_DEPS=1
) else (
    echo [OK] Flask
)

:: Check OpenCV
python -c "import cv2" 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] OpenCV not installed, installing...
    pip install opencv-python --quiet
) else (
    echo [OK] OpenCV
)

:: Check NumPy
python -c "import numpy" 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] NumPy not installed, installing...
    pip install numpy --quiet
) else (
    echo [OK] NumPy
)

:: Check Pillow
python -c "from PIL import Image" 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] Pillow not installed, installing...
    pip install Pillow --quiet
) else (
    echo [OK] Pillow
)

:: Check Flask-SQLAlchemy
python -c "import flask_sqlalchemy" 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] Flask-SQLAlchemy not installed, installing...
    pip install Flask-SQLAlchemy --quiet
) else (
    echo [OK] Flask-SQLAlchemy
)

:: Check Flask-Login
python -c "import flask_login" 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] Flask-Login not installed, installing...
    pip install Flask-Login --quiet
) else (
    echo [OK] Flask-Login
)

:: Check Flask-WTF
python -c "import flask_wtf" 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] Flask-WTF not installed, installing...
    pip install Flask-WTF --quiet
) else (
    echo [OK] Flask-WTF
)

if %MISSING_DEPS%==1 (
    echo.
    echo [ERROR] Critical dependencies are missing!
    pause
    exit /b 1
)

echo.

:: ============================================
:: STEP 6: Setup Environment and Database
:: ============================================
echo [STEP 6/7] Setting up environment and database...
echo --------------------------------------------

:: Create .env file if it doesn't exist
if not exist ".env" (
    echo [INFO] Creating .env file...
    (
        echo # FaceWatch Configuration
        echo FLASK_APP=run.py
        echo FLASK_ENV=development
        echo FLASK_DEBUG=1
        echo SECRET_KEY=facewatch-secret-key-%RANDOM%%RANDOM%
        echo DATABASE_URL=sqlite:///facewatch.db
    ) > .env
    echo [OK] .env file created
) else (
    echo [OK] .env file exists
)

:: Create necessary directories
echo [INFO] Creating directories...
if not exist "app\static\uploads\photos" mkdir "app\static\uploads\photos"
if not exist "app\static\uploads\captures" mkdir "app\static\uploads\captures"
if not exist "instance" mkdir "instance"
if not exist "logs" mkdir "logs"
echo [OK] Directories created

:: Initialize database
echo [INFO] Initializing database...
set FLASK_APP=run.py

:: Check if database exists
if not exist "instance\facewatch.db" (
    echo [INFO] Creating database tables...
    python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all(); print('[OK] Database created')"
    if %errorlevel% neq 0 (
        echo [WARNING] Could not create database automatically. Trying Flask command...
        flask db init 2>nul
        flask db migrate -m "Initial migration" 2>nul
        flask db upgrade 2>nul
    )
    
    :: Seed database with test data
    echo [INFO] Seeding database with test user...
    flask seed-db 2>nul
    if %errorlevel% neq 0 (
        echo [INFO] Creating default admin user manually...
        python -c "from app import create_app, db; from app.models import User; app = create_app(); app.app_context().push(); u = User(username='admin', email='admin@facewatch.local', role='admin'); u.set_password('admin123'); db.session.add(u); db.session.commit(); print('[OK] Default admin user created')" 2>nul
    )
) else (
    echo [OK] Database already exists
)

echo.

:: ============================================
:: STEP 7: Start Application
:: ============================================
echo [STEP 7/7] Starting FaceWatch Application...
echo --------------------------------------------
echo.
echo ============================================
echo    FaceWatch is starting...
echo ============================================
echo.
echo    URL: http://127.0.0.1:5000
echo.
echo    Default Login:
echo    Username: admin
echo    Password: admin123
echo.
echo    Press Ctrl+C to stop the server
echo ============================================
echo.

:: Start Flask application
python run.py

:: If we get here, the application has stopped
echo.
echo [INFO] Application stopped.
pause
