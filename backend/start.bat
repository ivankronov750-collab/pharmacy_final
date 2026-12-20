@echo off
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo Virtual environment not found!
    pause
    exit /b 1
)

echo Starting pharmacy...
"venv\Scripts\python.exe" manage.py runserver

pause