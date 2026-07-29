@echo off
REM Double-clickable launcher (Windows) - NormalObjects Creative Complaint Handler.
REM Runs all four sample complaints with a fixed seed so the tool output is reproducible.
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [fail] Python not found on PATH.
    pause
    exit /b 1
)

python normalobjects_langchain.py --seed 42
echo.
echo [exit %errorlevel%]
pause
