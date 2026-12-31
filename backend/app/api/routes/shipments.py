"""Shipment search, detail, timeline, and SOP-007 risk endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.security import AuthenticatedUser, require_permission
from database.connection import get_db
from database.queries.analytics import compute_shipment_risk
from database.repositories import ShipmentRepository
from shared.constants import SNAPSHOT_TIMESTAMP

router = APIRouter(prefix="/shipments", tags=["Shipments"])


@router.get("")
def list_shipments(
    q: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    carrier: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    transport_mode: Optional[str] = Query(default=None),
    customer_id: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("shipments:read")),
):
    repo = ShipmentRepository(db)
    items, total = repo.search(
        query=q,
        status=status,
        carrier=carrier,
        priority=priority,
        transport_mode=transport_mode,
        customer_id=customer_id,
        page=page,
        page_size=page_size,
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "shipment_id": s.shipment_id,
                "customer_id": s.customer_id,
                "customer_name": s.customer.customer_name,
                "service_tier": s.customer.service_tier,
                "origin_city": s.origin_city,
                "origin_country": s.origin_country,
                "destination_city": s.destination_city,
                "destination_country": s.destination_country,
                "transport_mode": s.transport_mode,
                "product_category": s.product_category,
                "weight_kg": float(s.weight_kg),
                "declared_value_usd": float(s.declared_value_usd),
                "created_at": s.created_at.isoformat(),
                "promised_delivery_at": s.promised_delivery_at.isoformat(),
                "current_eta": s.current_eta.isoformat(),
                "actual_delivery_at": s.actual_delivery_at.isoformat() if s.actual_delivery_at else None,
                "status": s.status,
                "priority": s.priority,
                "carrier": s.carrier,
                "tracking_reference": s.tracking_reference,
                "is_synthetic": s.is_synthetic,
            }
            for s in items
        ],
    }


@router.get("/{shipment_id}")
def get_shipment(
    shipment_id: str,
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("shipments:read")),
):
    s = ShipmentRepository(db).get_by_id(shipment_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Shipment '{shipment_id}' not found.")
    risk = compute_shipment_risk(s, s.customer, s.events, SNAPSHOT_TIMESTAMP)
    return {
        "shipment_id": s.shipment_id,
        "customer": {
            "customer_id": s.customer.customer_id,
            "customer_name": s.customer.customer_name,
            "industry": s.customer.industry,
            "contact_email": s.customer.contact_email,
            "service_tier": s.customer.service_tier,
            "default_sla_days": s.customer.default_sla_days,
        },
        "origin_city": s.origin_city,
        "origin_country": s.origin_country,
        "destination_city": s.destination_city,
        "destination_country": s.destination_country,
        "transport_mode": s.transport_mode,
        "product_category": s.product_category,
        "weight_kg": float(s.weight_kg),
        "declared_value_usd": float(s.declared_value_usd),
        "created_at": s.created_at.isoformat(),
        "promised_delivery_at": s.promised_delivery_at.isoformat(),
        "current_eta": s.current_eta.isoformat(),
        "actual_delivery_at": s.actual_delivery_at.isoformat() if s.actual_delivery_at else None,
        "status": s.status,
        "priority": s.priority,
        "carrier": s.carrier,
        "tracking_reference": s.tracking_reference,
        "risk": risk.model_dump(mode="json"),
        "is_synthetic": s.is_synthetic,
    }


@router.get("/{shipment_id}/events")
def get_shipment_events(
    shipment_id: str,
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("shipments:read")),
):
    repo = ShipmentRepository(db)
    if not repo.get_by_id(shipment_id):
        raise HTTPException(status_code=404, detail=f"Shipment '{shipment_id}' not found.")
    events = repo.get_events(shipment_id)
    return {
        "shipment_id": shipment_id.upper(),
        "count": len(events),
        "events": [
            {
                "event_id": e.event_id,
                "event_type": e.event_type,
                "event_time": e.event_time.isoformat(),
                "location_city": e.location_city,
                "location_country": e.location_country,
                "description": e.description,
                "source": e.source,
                "is_synthetic": e.is_synthetic,
            }
            for e in events
        ],
    }


@router.get("/{shipment_id}/risk")
def get_shipment_risk(
    shipment_id: str,
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("shipments:read")),
):
    s = ShipmentRepository(db).get_by_id(shipment_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Shipment '{shipment_id}' not found.")
    return compute_shipment_risk(s, s.customer, s.events, SNAPSHOT_TIMESTAMP).model_dump(mode="json")
