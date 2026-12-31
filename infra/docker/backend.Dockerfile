# ============================================================================
# CargoMind Backend — Production Multi-Stage Dockerfile
# ============================================================================
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./requirements.txt
RUN pip install --prefix=/install -r requirements.txt

# ----------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser \
    && apt-get update && apt-get install -y --no-install-recommends libpq5 curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /install /usr/local

COPY --chown=appuser:appgroup shared ./shared
COPY --chown=appuser:appgroup database ./database
COPY --chown=appuser:appgroup infra/llm ./infra/llm
COPY --chown=appuser:appgroup rag ./rag
COPY --chown=appuser:appgroup mcp_server ./mcp_server
COPY --chown=appuser:appgroup agents ./agents
COPY --chown=appuser:appgroup backend ./backend
COPY --chown=appuser:appgroup tests ./tests
COPY --chown=appuser:appgroup pytest.ini ./pytest.ini
COPY --chown=appuser:appgroup dataset/CargoMind_Sample_Dataset ./dataset/CargoMind_Sample_Dataset

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=20s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/v1/health || exit 1

# Single worker required while evaluation results are stored in process-local memory.
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
