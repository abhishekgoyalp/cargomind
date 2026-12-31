#!/usr/bin/env bash
set -euo pipefail

echo "1/4 Starting PostgreSQL and Qdrant..."
docker compose up -d postgres qdrant

echo "2/4 Initializing PostgreSQL schema, dataset, and FK verification..."
python -m database.init_db --reset --seed --verify

echo "3/4 Running idempotent RAG ingestion into Qdrant..."
python -m rag.ingestion.run

echo "4/4 Checking backend health..."
curl -fsS http://localhost:8000/api/v1/health/ready
echo ""
