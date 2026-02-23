@echo off
REM test_audio.bat - Test audio routing to VB-Cable with various options

echo.
echo ====================================
echo VoiceClone Audio Routing Tests
echo ====================================
echo.

REM Check Python availability
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Change to project root
cd /d "%~dp0"
if exist "..\windows\route_audio.py" (
    cd ..
) else if exist "windows\route_audio.py" (
    REM Already in root
) else (
    echo [ERROR] Cannot find voiceclone directory
    pause
    exit /b 1
)

echo [INFO] Running audio routing tests...
echo.

REM Test 1: Test tone
echo.
echo ====================================
echo Test 1: Test Tone (440Hz, 2 seconds)
echo ====================================
python windows\route_audio.py --test
if errorlevel 1 (
    echo [ERROR] Test tone failed
) else (
    echo [OK] Test tone completed
)
echo.

REM Test 2: List devices
echo.
echo ====================================
echo Test 2: List Available Devices
echo ====================================
python windows\route_audio.py --list
echo.

REM Test 3: Status check
echo.
echo ====================================
echo Test 3: Check System Status
echo ====================================
python windows\status.py
echo.

REM Test 4: Check for test audio files
echo.
echo ====================================
echo Test 4: Test File Playback
echo ====================================

if exist "test_voice_sample.wav" (
    echo [INFO] Found test_voice_sample.wav
    echo [INFO] Playing test audio file...
    python windows\route_audio.py test_voice_sample.wav
    if errorlevel 1 (
        echo [WARNING] File playback failed
    ) else (
        echo [OK] File playback completed
    )
) else (
    echo [INFO] No test_audio.wav found, skipping file test
)
echo.

REM Test 5: Generate and play a longer test tone
echo.
echo ====================================
echo Test 5: Extended Test (1000Hz, 3 seconds)
echo ====================================
python -c "from windows.route_audio import AudioRouter; router = AudioRouter(); router.play_audio(router.generate_test_tone(1000.0, 3.0), router.sample_rate, verbose=True)"
echo.

echo.
echo ====================================
echo Test Suite Complete
echo ====================================
echo.
echo Summary:
echo   If you heard tones during the tests, audio routing is working!
echo   If Discord was configured with "CABLE Output", the mic indicator should have reacted.
echo.
echo Next steps:
echo   1. Configure Discord: Settings -> Voice & Video -> Input Device = "CABLE Output (VB-Audio Virtual Cable)"
echo   2. Run: python windows/route_audio.py --test
echo   3. Speak or route audio - Discord should hear it
echo.
pause
