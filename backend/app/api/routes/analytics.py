"""Analytics overview, carrier delay comparison, and delivery performance endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.security import AuthenticatedUser, require_permission
from database.connection import get_db
from database.queries.analytics import (
    get_carrier_metrics,
    get_delivery_performance,
    get_overview_metrics,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def overview(
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("analytics:read")),
):
    return get_overview_metrics(db)


@router.get("/carriers")
def carriers(
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("analytics:read")),
):
    return {"carriers": get_carrier_metrics(db), "is_synthetic": True}


@router.get("/delivery-performance")
def delivery_performance(
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("analytics:read")),
):
    return get_delivery_performance(db)
