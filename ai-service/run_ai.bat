@echo off
echo Starting AI Service...
echo Loading AI model (first start only — subsequent requests are fast)...
echo.

REM Try to activate virtual environment if it exists
if exist ".\venv\Scripts\activate.bat" (
    call .\venv\Scripts\activate.bat
    echo Virtual environment activated.
) else (
    echo No virtual environment found. Using global Python...
)

REM Start the server (force app-dir to this script's folder)
python -m uvicorn main:app --reload --port 8000 --app-dir "%~dp0"

pause