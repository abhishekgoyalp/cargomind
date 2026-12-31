"""Internal SQLAlchemy-backed DB tool implementations owned exclusively by mcp_server."""

from typing import Any, Dict, List, Optional
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from database.queries.analytics import (
    compute_shipment_risk,
    get_carrier_metrics,
    get_delivery_performance,
    get_overview_metrics,
    get_stale_shipments,
)
from database.repositories import (
    AuditRepository,
    CustomerRepository,
    NotificationRepository,
    ShipmentRepository,
    TaskRepository,
)
from database.schema.models import OperationalTask, Shipment
from shared.constants import OPEN_TASK_STATUSES, SNAPSHOT_TIMESTAMP
from shared.utilities import ensure_utc, validate_readonly_sql


def get_shipment_details(db: Session, shipment_id: str) -> Optional[Dict[str, Any]]:
    repo = ShipmentRepository(db)
    s = repo.get_by_id(shipment_id)
    if not s:
        return None
    return {
        "shipment_id": s.shipment_id,
        "customer_id": s.customer_id,
        "customer_name": s.customer.customer_name,
        "service_tier": s.customer.service_tier,
        "contact_email": s.customer.contact_email,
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


def get_shipment_events(db: Session, shipment_id: str) -> List[Dict[str, Any]]:
    repo = ShipmentRepository(db)
    events = repo.get_events(shipment_id)
    return [
        {
            "event_id": e.event_id,
            "shipment_id": e.shipment_id,
            "event_type": e.event_type,
            "event_time": e.event_time.isoformat(),
            "location_city": e.location_city,
            "location_country": e.location_country,
            "description": e.description,
            "source": e.source,
            "is_synthetic": e.is_synthetic,
        }
        for e in events
    ]


def get_latest_shipment_event(db: Session, shipment_id: str) -> Optional[Dict[str, Any]]:
    repo = ShipmentRepository(db)
    e = repo.get_latest_event(shipment_id)
    if not e:
        return None
    return {
        "event_id": e.event_id,
        "event_type": e.event_type,
        "event_time": e.event_time.isoformat(),
        "location_city": e.location_city,
        "location_country": e.location_country,
        "description": e.description,
        "source": e.source,
    }


def get_customer_details(db: Session, customer_id: str) -> Optional[Dict[str, Any]]:
    repo = CustomerRepository(db)
    c = repo.get_by_id(customer_id)
    if not c:
        return None
    return {
        "customer_id": c.customer_id,
        "customer_name": c.customer_name,
        "industry": c.industry,
        "contact_email": c.contact_email,
        "city": c.city,
        "country": c.country,
        "service_tier": c.service_tier,
        "default_sla_days": c.default_sla_days,
        "is_active": c.is_active,
        "is_synthetic": c.is_synthetic,
    }


def search_shipments(db: Session, **kwargs) -> Dict[str, Any]:
    repo = ShipmentRepository(db)
    items, total = repo.search(**kwargs)
    return {
        "total": total,
        "items": [
            {
                "shipment_id": s.shipment_id,
                "customer_name": s.customer.customer_name,
                "service_tier": s.customer.service_tier,
                "carrier": s.carrier,
                "transport_mode": s.transport_mode,
                "status": s.status,
                "priority": s.priority,
                "current_eta": s.current_eta.isoformat(),
                "promised_delivery_at": s.promised_delivery_at.isoformat(),
            }
            for s in items
        ],
    }


def calculate_shipment_risk_tool(db: Session, shipment_id: str) -> Optional[Dict[str, Any]]:
    repo = ShipmentRepository(db)
    s = repo.get_by_id(shipment_id)
    if not s:
        return None
    assessment = compute_shipment_risk(s, s.customer, s.events, SNAPSHOT_TIMESTAMP)
    return assessment.model_dump(mode="json")


def scan_critical_at_risk(db: Session) -> Dict[str, Any]:
    active = db.scalars(select(Shipment).where(Shipment.actual_delivery_at.is_(None))).all()
    scored = []
    by_carrier: Dict[str, int] = {}
    for s in active:
        r = compute_shipment_risk(s, s.customer, s.events, SNAPSHOT_TIMESTAMP)
        if r.risk_category == "HIGH":
            by_carrier[s.carrier] = by_carrier.get(s.carrier, 0) + 1
        if s.customer.service_tier == "CRITICAL" and r.raw_risk_score >= 30:
            scored.append({
                "shipment_id": s.shipment_id,
                "customer_name": s.customer.customer_name,
                "carrier": s.carrier,
                "status": s.status,
                "raw_risk_score": r.raw_risk_score,
                "risk_category": r.risk_category,
                "not_yet_past_promised": ensure_utc(s.promised_delivery_at) >= SNAPSHOT_TIMESTAMP,
                "promised_delivery_at": s.promised_delivery_at.isoformat(),
                "current_eta": s.current_eta.isoformat(),
            })
    scored.sort(key=lambda x: x["raw_risk_score"], reverse=True)
    return {
        "active_evaluated": len(active),
        "critical_at_risk": scored[:15],
        "critical_at_risk_total": len(scored),
        "high_risk_by_carrier": sorted(by_carrier.items(), key=lambda x: x[1], reverse=True),
    }


def execute_safe_readonly_sql(db: Session, sql: str, max_limit: int = 200) -> Dict[str, Any]:
    is_safe, sanitized, reason = validate_readonly_sql(sql, max_limit=max_limit)
    if not is_safe:
        return {"ok": False, "error": reason, "rows": []}
    result = db.execute(text(sanitized))
    keys = list(result.keys())
    rows = [dict(zip(keys, row)) for row in result.fetchmany(max_limit)]
    return {"ok": True, "sql": sanitized, "row_count": len(rows), "rows": rows}


def get_open_tasks_for_shipment(db: Session, shipment_id: str) -> List[Dict[str, Any]]:
    repo = TaskRepository(db)
    tasks, _ = repo.list_tasks(shipment_id=shipment_id, page_size=50)
    return [
        {
            "task_id": t.task_id,
            "task_type": t.task_type,
            "title": t.title,
            "priority": t.priority,
            "task_status": t.task_status,
            "assigned_to": t.assigned_to,
            "due_at": t.due_at.isoformat(),
        }
        for t in tasks
        if t.task_status in OPEN_TASK_STATUSES
    ]


def get_open_tasks_breakdown(db: Session) -> List[Dict[str, Any]]:
    rows = db.execute(
        select(OperationalTask.priority, OperationalTask.task_type, func.count())
        .where(OperationalTask.task_status.in_(OPEN_TASK_STATUSES))
        .group_by(OperationalTask.priority, OperationalTask.task_type)
    ).all()
    return [{"priority": r[0], "task_type": r[1], "count": int(r[2])} for r in rows]


def get_pending_drafts_summary(db: Session) -> Dict[str, Any]:
    repo = NotificationRepository(db)
    all_drafts, total = repo.list_drafts(page_size=200)
    counts: Dict[str, int] = {}
    pending_critical = []
    for d in all_drafts:
        counts[d.approval_status] = counts.get(d.approval_status, 0) + 1
        if d.approval_status == "PENDING_APPROVAL" and d.shipment.customer.service_tier == "CRITICAL":
            pending_critical.append({
                "draft_id": d.draft_id,
                "shipment_id": d.shipment_id,
                "customer_name": d.shipment.customer.customer_name,
                "channel": d.channel,
                "recipient": d.recipient,
                "subject": d.subject,
            })
    pending_count = counts.get("PENDING_APPROVAL", 0)
    return {
        "total_drafts": total,
        "by_status": counts,
        "pending_pct": round(100.0 * pending_count / total, 2) if total else 0.0,
        "pending_critical_drafts": pending_critical[:15],
    }


def get_access_denied_logs(db: Session, limit: int = 20) -> List[Dict[str, Any]]:
    repo = AuditRepository(db)
    logs = repo.list_logs(action="ACCESS_DENIED", limit=limit)
    return [
        {
            "audit_id": l.audit_id,
            "user_id": l.user_id,
            "resource_id": l.resource_id,
            "created_at": l.created_at.isoformat(),
            "details": l.details,
        }
        for l in logs
    ]


__all__ = [
    "calculate_shipment_risk_tool",
    "execute_safe_readonly_sql",
    "get_access_denied_logs",
    "get_carrier_metrics",
    "get_customer_details",
    "get_delivery_performance",
    "get_latest_shipment_event",
    "get_open_tasks_breakdown",
    "get_open_tasks_for_shipment",
    "get_overview_metrics",
    "get_pending_drafts_summary",
    "get_shipment_details",
    "get_shipment_events",
    "get_stale_shipments",
    "scan_critical_at_risk",
    "search_shipments",
]
