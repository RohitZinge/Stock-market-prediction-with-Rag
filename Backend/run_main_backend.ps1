<#
Start the main backend FastAPI service (Backend/app)
Usage: ./run_main_backend.ps1
#>

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location -Path $scriptDir

Write-Host "Starting main backend (uvicorn app.main:app) on port 8000..."
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
