<#
Start all three services (Backend, RAG, Frontend) in separate PowerShell windows.
Usage: ./run_all.ps1
#>

$base = Split-Path -Parent $MyInvocation.MyCommand.Definition
$frontendBase = Split-Path -Parent $base

Write-Host "Starting all services..." -ForegroundColor Green
Write-Host ""

# Prefer project's virtualenv Python if available
$venvPython = Join-Path $base '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
	$venvPython = Join-Path $base 'venv\Scripts\python.exe'
}

function Start-PythonService($workDir, $module, $bindHost, $port) {
	if (Test-Path $venvPython) {
		$cmd = "& '$venvPython' -m uvicorn $module --host $bindHost --port $port --reload"
	} else {
		$cmd = "python -m uvicorn $module --host $bindHost --port $port --reload"
	}
	Start-Process powershell -ArgumentList "-NoExit -Command cd '$workDir'; $cmd"
}

Write-Host "Launching main backend (port 8000) in new window..."
Start-PythonService $base 'app.main:app' '127.0.0.1' 8000

Start-Sleep -Milliseconds 500
Write-Host "Launching RAG backend (port 8100) in new window..."
Start-PythonService (Join-Path $base 'rag\backend') 'app:app' '127.0.0.1' 8100

Start-Sleep -Milliseconds 500
Write-Host "Launching frontend (port 5173) in new window..."
# Frontend uses node/npm; run from repo frontend folder
Start-Process powershell -ArgumentList "-NoExit -Command cd '$frontendBase\frontend'; npm install --no-audit --no-fund; npm run dev"

Write-Host ""
Write-Host "All services started! Check the new terminal windows." -ForegroundColor Green
Write-Host ""
Write-Host "Access the application:" -ForegroundColor Cyan
Write-Host "  Frontend:  http://localhost:5173" -ForegroundColor Yellow
Write-Host "  Backend:   http://localhost:8000" -ForegroundColor Yellow
Write-Host "  RAG API:   http://localhost:8100" -ForegroundColor Yellow
Write-Host "  API Docs:  http://localhost:8000/docs" -ForegroundColor Yellow
