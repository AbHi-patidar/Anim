$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "=== Anim Studio Team Setup ===" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: Python 3.11+ not found on PATH. Install Python first." -ForegroundColor Red
    exit 1
}

$backend = Join-Path $root "backend"
$venvPy = Join-Path $backend ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Host "Creating Python virtual environment in backend\.venv..." -ForegroundColor Yellow
    python -m venv (Join-Path $backend ".venv")
}

Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
& $venvPy -m pip install --upgrade pip
& $venvPy -m pip install -r (Join-Path $backend "requirements.txt")

$distIndex = Join-Path $root "frontend\dist\index.html"
if (-not (Test-Path $distIndex) -and (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "Building frontend production bundle..." -ForegroundColor Yellow
    Push-Location (Join-Path $root "frontend")
    npm install
    npm run build
    Pop-Location
}

Write-Host ""
Write-Host "Checking Rhubarb Lip Sync:" -ForegroundColor Cyan
$rhubarbExe = Join-Path $root "tools\rhubarb\Rhubarb-Lip-Sync-1.14.0-Windows\rhubarb.exe"
if (Test-Path $rhubarbExe) {
    Write-Host "  [OK] Rhubarb Lip Sync already present" -ForegroundColor Green
} else {
    $rhubarbDir = Join-Path $root "tools\rhubarb"
    $rhubarbZip = Join-Path $rhubarbDir "rhubarb.zip"
    $rhubarbUrl = "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Windows.zip"
    New-Item -ItemType Directory -Force -Path $rhubarbDir | Out-Null
    try {
        Write-Host "  Downloading Rhubarb Lip Sync v1.14.0..." -ForegroundColor Yellow
        Invoke-WebRequest -UseBasicParsing -Uri $rhubarbUrl -OutFile $rhubarbZip -TimeoutSec 60
        Expand-Archive -Path $rhubarbZip -DestinationPath $rhubarbDir -Force
        Remove-Item $rhubarbZip -Force -ErrorAction SilentlyContinue
        Write-Host "  [OK] Rhubarb Lip Sync installed" -ForegroundColor Green
    } catch {
        Remove-Item $rhubarbZip -Force -ErrorAction SilentlyContinue
        Write-Host "  [INFO] Could not download Rhubarb Lip Sync (built-in RMS lip-sync fallback will be used)" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "Checking external tools:" -ForegroundColor Cyan
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) {
    Write-Host "  [OK] FFmpeg found" -ForegroundColor Green
} else {
    Write-Host "  [WARN] FFmpeg not found on PATH. Install with: winget install Gyan.FFmpeg" -ForegroundColor Yellow
}
if (Test-Path "C:\Program Files\Blender Foundation") {
    Write-Host "  [OK] Blender folder found (optional - needed only for 3D renders)" -ForegroundColor Green
} else {
    Write-Host "  [INFO] Blender not found (2D Storytime still works fast without Blender)" -ForegroundColor Gray
}
Write-Host ""
Write-Host "Setup complete! Double-click start_studio.bat or run .\start_studio.ps1" -ForegroundColor Green
