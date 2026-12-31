#!/usr/bin/env bash
set -euo pipefail

echo "1/4 Building and starting Docker Compose services..."
docker compose up --build -d

echo "2/4 Initializing PostgreSQL schema, dataset, and FK verification inside backend..."
docker compose exec -T backend python -m database.init_db --reset --seed --verify

echo "3/4 Running idempotent RAG ingestion into Qdrant inside backend..."
docker compose exec -T backend python -m rag.ingestion.run

echo "4/4 Checking backend readiness..."
for i in $(seq 1 15); do
  if curl -fsS http://localhost:8000/api/v1/health/ready; then
    echo ""
    exit 0
  fi
  sleep 2
done
echo "Backend did not become ready at http://localhost:8000/api/v1/health/ready" >&2
exit 1
