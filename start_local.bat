@echo off
title Ucus Sonrasi Telemetri Portali (Yerel Baslatici)
echo [1/2] FastAPI Backend baslatiliyor (http://127.0.0.1:8000)...
start "Telemetry Backend (FastAPI)" cmd /k "cd /d "%~dp0backend" && "%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

echo [2/2] React Frontend baslatiliyor (http://localhost:5173)...
start "Telemetry Frontend (Vite)" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev"

echo.
echo Tarayicinizdan http://localhost:5173 adresine gidebilirsiniz.
echo API dokumantasyonu: http://127.0.0.1:8000/docs
pause
