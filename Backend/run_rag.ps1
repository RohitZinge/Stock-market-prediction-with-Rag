<#
Start the RAG FastAPI service from the rag backend folder.
Usage: ./run_rag.ps1
#>

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location -Path (Join-Path $scriptDir 'rag\backend')

Write-Host "Starting RAG service (uvicorn app:app) on port 8100..."
python -m uvicorn app:app --host 127.0.0.1 --port 8100 --reload
