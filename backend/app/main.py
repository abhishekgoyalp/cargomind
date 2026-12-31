"""CargoMind FastAPI application entrypoint."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import (
    analytics,
    assistant,
    auth,
    evaluation,
    health,
    knowledge,
    notifications,
    shipments,
    tasks,
)
from backend.app.config import get_settings
from backend.app.core.exceptions import register_exception_handlers
from backend.app.core.logging import configure_logging
from backend.app.middleware import RequestContextMiddleware

logger = logging.getLogger("cargomind.app")


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    logger.info(
        "cargomind_startup env=%s llm_provider=%s groq_model=%s embedding_provider=%s langfuse_configured=%s",
        settings.app_env,
        settings.llm_provider,
        settings.groq_model,
        "gemini" if getattr(settings, "embedding_model", "").startswith("gemini") else "configured",
        bool(settings.langfuse_public_key and settings.langfuse_secret_key),
    )

    app = FastAPI(
        title="CargoMind – Agentic AI Logistics Operations Assistant",
        version="0.1.0",
        description=(
            "Enterprise prototype API for multi-agent shipment intelligence, "
            "SOP-007 heuristic risk scoring, Qdrant RAG with citations, and HITL approvals."
        ),
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
    )

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(assistant.router, prefix=api_prefix)
    app.include_router(shipments.router, prefix=api_prefix)
    app.include_router(analytics.router, prefix=api_prefix)
    app.include_router(tasks.router, prefix=api_prefix)
    app.include_router(notifications.router, prefix=api_prefix)
    app.include_router(knowledge.router, prefix=api_prefix)
    app.include_router(evaluation.router, prefix=api_prefix)

    return app


app = create_app()
