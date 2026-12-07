$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Error ".venv bulunamadi! Once sanal ortami olusturun."
}

Write-Host "[1/2] FastAPI Backend baslatiliyor (http://127.0.0.1:8000)..." -ForegroundColor Cyan
Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "cd /d `"$Root\backend`" && `"$PythonExe`" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

Write-Host "[2/2] React Frontend baslatiliyor (http://localhost:5173)..." -ForegroundColor Cyan
Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "cd /d `"$Root\frontend`" && npm.cmd run dev"

Write-Host "Portal hazir: http://localhost:5173" -ForegroundColor Green
