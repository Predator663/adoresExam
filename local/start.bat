@echo off
cd /d "%~dp0.."
if not exist venv (echo Run local\setup.bat first. & pause & exit /b 1)
start "API (Django) - close this window to stop" cmd /k "call local\env.bat && call venv\Scripts\activate && python manage.py runserver 8000"
start "WEB (Next.js) - close this window to stop" cmd /k "call local\env.bat && cd frontend && npm run dev"
echo Starting... the first page can take half a minute to compile.
timeout /t 12 >nul
start "" http://localhost:3000/welcome/
