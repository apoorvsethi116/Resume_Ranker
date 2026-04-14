@echo off
echo Starting AI Service...
call .\venv\Scripts\activate
python -m uvicorn main:app --reload --port 8000
pause