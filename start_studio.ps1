$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPy = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Host "Virtual environment not found. Running setup_team.ps1..." -ForegroundColor Yellow
    & (Join-Path $root "setup_team.ps1")
}

Write-Host "Starting Anim Studio on http://127.0.0.1:8000 (and LAN IP:8000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:8000"
