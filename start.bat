@echo off
echo ==========================================
echo  StadiumIQ AI - Launching Dev Environment
echo ==========================================

:: Enable ANSI color support if possible
echo Starting Backend Server on http://localhost:8000...
start "StadiumIQ Backend" cmd /k "cd backend && python -m uvicorn app.main:app --reload"

echo Starting Frontend Client on http://localhost:5173...
start "StadiumIQ Frontend" cmd /k "cd frontend && npm run dev"

echo Both services launched in separate windows!
echo You can close the separate terminal windows to stop them.
pause
