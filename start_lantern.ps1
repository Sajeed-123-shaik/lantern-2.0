# Launches both the FastAPI backend (port 8000) and Vite frontend dev server (port 5173)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$PythonExe = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    throw "Backend virtual environment not found at $PythonExe"
}

Write-Host "Starting Lantern 2.0 Backend on http://127.0.0.1:8000 ..." -ForegroundColor Yellow
$backendProc = Start-Process -FilePath $PythonExe `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $BackendDir `
    -PassThru

Write-Host "Starting Lantern 2.0 Frontend on http://localhost:5173 ..." -ForegroundColor Cyan
$frontendProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev", "--", "--port", "5173" `
    -WorkingDirectory $FrontendDir `
    -PassThru

Write-Host ""
Write-Host "Lantern 2.0 is running:" -ForegroundColor Green
Write-Host "  Control Tower UI : http://localhost:5173/"
Write-Host "  Backend API / UI : http://127.0.0.1:8000/"
Write-Host "Press Ctrl+C to stop both servers." -ForegroundColor Gray

try {
    Wait-Process -Id $backendProc.Id, $frontendProc.Id
} finally {
    Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
    Stop-Process -Id $frontendProc.Id -Force -ErrorAction SilentlyContinue
}
