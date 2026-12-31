.PHONY: help up down logs db-init db-verify ingest backend frontend test test-unit test-integration test-agent eval

help:
	@echo "CargoMind Development Commands"
	@echo "  make up                Start postgres, qdrant, backend, and frontend via Docker Compose"
	@echo "  make down              Stop Docker Compose services"
	@echo "  make logs              Tail Docker Compose logs"
	@echo "  make db-init           Initialize PostgreSQL schema, seed sample dataset, and add indexes"
	@echo "  make db-verify         Verify row counts and foreign key integrity"
	@echo "  make ingest            Run idempotent RAG ingestion into Qdrant"
	@echo "  make backend           Start FastAPI backend locally"
	@echo "  make frontend          Start Next.js frontend locally"
	@echo "  make test              Run full pytest suite"
	@echo "  make eval              Run benchmark evaluation over evaluation_questions.csv"

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f

db-init:
	python -m database.init_db --reset --seed --verify

db-verify:
	python -m database.init_db --verify

ingest:
	python -m rag.ingestion.run

backend:
	uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

test:
	pytest -v

test-unit:
	pytest tests/unit -v

test-integration:
	pytest tests/integration -v

test-agent:
	pytest tests/agent -v

eval:
	python -m tests.evaluation.run_evaluation
