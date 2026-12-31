# CargoMind one-command bootstrap script (PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "1/4 Building and starting Docker Compose services..." -ForegroundColor Cyan
docker compose up --build -d
if ($LASTEXITCODE -ne 0) { throw "docker compose up failed with exit code $LASTEXITCODE" }

Write-Host "2/4 Initializing PostgreSQL schema, dataset, and FK verification inside backend..." -ForegroundColor Cyan
docker compose exec -T backend python -m database.init_db --reset --seed --verify
if ($LASTEXITCODE -ne 0) { throw "database.init_db failed with exit code $LASTEXITCODE" }

Write-Host "3/4 Running idempotent RAG ingestion into Qdrant inside backend..." -ForegroundColor Cyan
docker compose exec -T backend python -m rag.ingestion.run
if ($LASTEXITCODE -ne 0) { throw "rag.ingestion.run failed with exit code $LASTEXITCODE" }

Write-Host "4/4 Checking backend readiness..." -ForegroundColor Cyan
$ready = $false
for ($i = 0; $i -lt 15; $i++) {
    try {
        $resp = Invoke-RestMethod http://localhost:8000/api/v1/health/ready -TimeoutSec 5
        if ($resp.status -eq "ready") {
            Write-Host "Backend ready: $($resp | ConvertTo-Json -Compress)" -ForegroundColor Green
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 2
    }
}
if (-not $ready) { throw "Backend did not report ready at http://localhost:8000/api/v1/health/ready" }
