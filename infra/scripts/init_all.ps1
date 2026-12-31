# CargoMind one-command bootstrap script (PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "1/4 Starting PostgreSQL and Qdrant..." -ForegroundColor Cyan
docker compose up -d postgres qdrant

Write-Host "2/4 Initializing PostgreSQL schema, dataset, and FK verification..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m database.init_db --reset --seed --verify

Write-Host "3/4 Running idempotent RAG ingestion into Qdrant..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m rag.ingestion.run

Write-Host "4/4 Checking backend health..." -ForegroundColor Cyan
Invoke-RestMethod http://localhost:8000/api/v1/health/ready
