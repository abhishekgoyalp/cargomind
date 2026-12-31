# CargoMind Setup Guide

1. **Dataset:** Clean dataset is stored in `dataset/CargoMind_Sample_Dataset/` (original untouched).
2. **Environment:** `cp .env.example .env` and configure `OPENAI_API_KEY`, `JWT_SECRET_KEY`, `DEMO_AUTH_PASSWORD`, and optional Langfuse keys.
3. **Start Infrastructure:** `docker compose up --build -d`.
4. **Initialize PostgreSQL:** `docker compose exec backend python -m database.init_db --reset --seed --verify`.
5. **Run RAG Ingestion:** `docker compose exec backend python -m rag.ingestion.run` (requires `OPENAI_API_KEY`).
6. **Verify Health:** `curl http://localhost:8000/api/v1/health/ready`.
7. **Open Frontend:** Navigate to `http://localhost:3000`, go to **Settings**, and sign in as `priya.nair` (`MANAGER`), `elena.rossi` (`ANALYST`), `sofia.alvarez` (`ADMIN`), or `henrik.lind` (`AUDITOR`).
