"""Health and readiness endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.core.observability import observability
from database.connection import get_db
from shared.constants import SNAPSHOT_TIMESTAMP_STR, SYNTHETIC_DISCLAIMER

router = APIRouter(tags=["Health"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "service": "cargomind-backend",
        "snapshot_timestamp": SNAPSHOT_TIMESTAMP_STR,
        "observability": observability.status(),
        "is_synthetic": True,
        "disclaimer": SYNTHETIC_DISCLAIMER,
    }


@router.get("/health/ready")
def health_ready(db: Session = Depends(get_db)):
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "ready" if db_ok else "degraded",
        "database": "connected" if db_ok else "unavailable",
        "is_synthetic": True,
    }
