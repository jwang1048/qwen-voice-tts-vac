@echo off
REM setup.bat - Verify VB-Cable installation and detect audio devices
REM This script checks for VB-Cable and lists available Windows audio devices

echo.
echo ====================================
echo VoiceClone Windows Setup - VB-Cable
echo ====================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.7 or later from https://python.org
    pause
    exit /b 1
)

echo [OK] Python found
echo.

REM Check if we're in the right directory
if not exist "src\audio_utils.py" (
    echo [WARNING] Not in voiceclone root directory
    echo Searching for voiceclone directory...
    cd /d "%~dp0"
    if exist "..\src\audio_utils.py" (
        cd ..
        echo [OK] Found voiceclone directory
    ) else (
        echo [ERROR] Cannot find voiceclone directory
        pause
        exit /b 1
    )
)

REM Install required Python packages
echo.
echo [INFO] Checking Python dependencies...
python -c "import sounddevice" 2>nul
if errorlevel 1 (
    echo [INFO] Installing sounddevice...
    pip install sounddevice
)

echo [OK] Python dependencies ready
echo.

REM Run the Python setup checker
echo [INFO] Running VB-Cable installation checker...
echo.
python windows\setup.py

if errorlevel 1 (
    echo.
    echo [WARNING] Setup check encountered issues
    echo Please review the warnings above
) else (
    echo.
    echo [SUCCESS] Setup check completed successfully
)

echo.
echo ====================================
echo Setup Complete
echo ====================================
echo.
echo Next steps:
echo   1. If VB-Cable is not installed, see windows/VB_CABLE_SETUP.md
echo   2. Run: python windows/status.py
echo   3. Test routing: python windows/route_audio.py --test
echo.
pause
