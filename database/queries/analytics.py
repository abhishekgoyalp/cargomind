"""Authoritative SOP-007 heuristic risk scoring & analytical query functions."""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from database.schema.models import (
    Customer,
    NotificationDraft,
    OperationalTask,
    Shipment,
    ShipmentEvent,
)
from shared.constants import (
    DISRUPTED_SHIPMENT_STATUSES,
    DISRUPTION_EVENT_TYPES,
    OPEN_TASK_STATUSES,
    RISK_DISCLAIMER,
    RISK_HIGH_THRESHOLD,
    RISK_MEDIUM_THRESHOLD,
    RISK_POINTS_CRITICAL_TIER,
    RISK_POINTS_DELAY_OR_EXCEPTION,
    RISK_POINTS_ETA_LATER_THAN_PROMISED,
    RISK_POINTS_PAST_PROMISED,
    RISK_POINTS_STALE_TRACKING,
    RISK_STALE_HOURS_THRESHOLD,
    SNAPSHOT_TIMESTAMP,
)
from shared.schemas import RiskAssessment, RiskFactor
from shared.utilities import ensure_utc


def compute_shipment_risk(
    shipment: Shipment,
    customer: Customer,
    events: List[ShipmentEvent],
    evaluation_time: Optional[datetime] = None,
) -> RiskAssessment:
    """
    Compute the exact deterministic SOP-007 heuristic risk score for a shipment.
    Delivered shipments (actual_delivery_at IS NOT NULL) receive raw score 0 (LOW / Closed).
    """
    eval_ts = ensure_utc(evaluation_time or SNAPSHOT_TIMESTAMP)
    promised_ts = ensure_utc(shipment.promised_delivery_at)
    eta_ts = ensure_utc(shipment.current_eta)

    is_delivered = shipment.actual_delivery_at is not None or shipment.status == "DELIVERED"

    if is_delivered:
        return RiskAssessment(
            shipment_id=shipment.shipment_id,
            raw_risk_score=0,
            display_score=0,
            risk_category="LOW",
            is_heuristic=True,
            disclaimer=RISK_DISCLAIMER,
            triggered_factors=[
                RiskFactor(
                    rule="Delivered / Closed Shipment",
                    points=0,
                    triggered=False,
                    evidence=f"Delivered at {shipment.actual_delivery_at.isoformat() if shipment.actual_delivery_at else 'N/A'}.",
                )
            ],
            evidence_summary="Shipment is delivered and closed; active risk scoring is 0 (LOW).",
            recommended_actions=["No operational action required; retain POD per SOP-005."],
            evaluation_timestamp=eval_ts,
        )

    factors: List[RiskFactor] = []
    score = 0

    # Rule 1: Past promised delivery date and not delivered (+50)
    past_promised = eval_ts > promised_ts
    if past_promised:
        score += RISK_POINTS_PAST_PROMISED
    factors.append(
        RiskFactor(
            rule="Past promised delivery date and not delivered",
            points=RISK_POINTS_PAST_PROMISED,
            triggered=past_promised,
            evidence=(
                f"Evaluation {eval_ts.isoformat()} > promised {promised_ts.isoformat()}"
                if past_promised
                else f"Promised {promised_ts.isoformat()} has not passed yet."
            ),
        )
    )

    # Rule 2: Delay or exception event / status (+25)
    disruption_events = [e.event_type for e in events if e.event_type in DISRUPTION_EVENT_TYPES]
    has_disruption = bool(disruption_events) or shipment.status in DISRUPTED_SHIPMENT_STATUSES
    if has_disruption:
        score += RISK_POINTS_DELAY_OR_EXCEPTION
    ev_list = ", ".join(sorted(set(disruption_events))) if disruption_events else "none"
    factors.append(
        RiskFactor(
            rule="Delay or exception event/status",
            points=RISK_POINTS_DELAY_OR_EXCEPTION,
            triggered=has_disruption,
            evidence=(
                f"Status={shipment.status}; disruption events=[{ev_list}]."
                if has_disruption
                else f"Status={shipment.status}; no disruption events recorded."
            ),
        )
    )

    # Rule 3: Stale tracking (>48h since latest event on active non-BOOKED shipment) (+15)
    latest_event_time = max((ensure_utc(e.event_time) for e in events), default=None)
    is_stale = False
    stale_evidence = "No events recorded."
    if shipment.status != "BOOKED" and latest_event_time is not None:
        hours_since = (eval_ts - latest_event_time).total_seconds() / 3600.0
        is_stale = hours_since > RISK_STALE_HOURS_THRESHOLD
        stale_evidence = (
            f"Last event {hours_since:.1f}h before snapshot ({latest_event_time.isoformat()}); "
            f"threshold is {RISK_STALE_HOURS_THRESHOLD}h."
        )
    elif shipment.status == "BOOKED":
        stale_evidence = "Shipment status is BOOKED (exempt from stale tracking rule)."
    if is_stale:
        score += RISK_POINTS_STALE_TRACKING
    factors.append(
        RiskFactor(
            rule="Stale tracking event (>48h)",
            points=RISK_POINTS_STALE_TRACKING,
            triggered=is_stale,
            evidence=stale_evidence,
        )
    )

    # Rule 4: ETA later than promised delivery (+20)
    eta_late = eta_ts > promised_ts
    if eta_late:
        score += RISK_POINTS_ETA_LATER_THAN_PROMISED
    variance_hours = (eta_ts - promised_ts).total_seconds() / 3600.0
    factors.append(
        RiskFactor(
            rule="ETA later than promised delivery",
            points=RISK_POINTS_ETA_LATER_THAN_PROMISED,
            triggered=eta_late,
            evidence=f"ETA {eta_ts.isoformat()} vs promised {promised_ts.isoformat()} (variance: {variance_hours:+.1f}h).",
        )
    )

    # Rule 5: Critical customer tier (+10)
    is_critical = customer.service_tier == "CRITICAL"
    if is_critical:
        score += RISK_POINTS_CRITICAL_TIER
    factors.append(
        RiskFactor(
            rule="Critical customer tier",
            points=RISK_POINTS_CRITICAL_TIER,
            triggered=is_critical,
            evidence=f"Customer {customer.customer_id} ({customer.customer_name}) tier is {customer.service_tier}.",
        )
    )

    if score >= RISK_HIGH_THRESHOLD:
        category = "HIGH"
        actions = [
            "Open ESCALATE_SLA_BREACH task for CRITICAL/PRIORITY accounts (SOP-003).",
            "Contact carrier/customs broker immediately to validate ETA (SOP-001 / SOP-002).",
            "Prepare PENDING_APPROVAL customer notification draft without internal numeric risk score (SOP-004).",
        ]
    elif score >= RISK_MEDIUM_THRESHOLD:
        category = "MEDIUM"
        actions = [
            "Open REVIEW_ETA or INVESTIGATE_EXCEPTION task.",
            "Verify latest authoritative tracking event source (SOP-005).",
            "Re-evaluate within 4–8 hours.",
        ]
    else:
        category = "LOW"
        actions = ["Continue standard EDI/port automated tracking cadence."]

    triggered_names = [f.rule for f in factors if f.triggered]
    evidence_summary = (
        f"Raw heuristic score {score} ({category}) driven by {len(triggered_names)} triggered rule(s): "
        + (", ".join(triggered_names) if triggered_names else "none")
        + "."
    )

    return RiskAssessment(
        shipment_id=shipment.shipment_id,
        raw_risk_score=score,
        display_score=min(score, 100),
        risk_category=category,
        is_heuristic=True,
        disclaimer=RISK_DISCLAIMER,
        triggered_factors=factors,
        evidence_summary=evidence_summary,
        recommended_actions=actions,
        evaluation_timestamp=eval_ts,
    )


def get_overview_metrics(db: Session, evaluation_time: Optional[datetime] = None) -> Dict[str, Any]:
    """Compute core dashboard KPIs directly from database tables."""
    eval_ts = ensure_utc(evaluation_time or SNAPSHOT_TIMESTAMP)

    total = db.scalar(select(func.count()).select_from(Shipment)) or 0
    status_rows = db.execute(select(Shipment.status, func.count()).group_by(Shipment.status)).all()
    by_status = {row[0]: int(row[1]) for row in status_rows}

    open_tasks = (
        db.scalar(
            select(func.count())
            .select_from(OperationalTask)
            .where(OperationalTask.task_status.in_(OPEN_TASK_STATUSES))
        )
        or 0
    )
    pending_drafts = (
        db.scalar(
            select(func.count())
            .select_from(NotificationDraft)
            .where(NotificationDraft.approval_status == "PENDING_APPROVAL")
        )
        or 0
    )

    delivered_shipments = db.scalars(select(Shipment).where(Shipment.status == "DELIVERED")).all()
    on_time = sum(
        1
        for s in delivered_shipments
        if ensure_utc(s.actual_delivery_at) <= ensure_utc(s.promised_delivery_at)
    )
    otd_pct = round(100.0 * on_time / len(delivered_shipments), 2) if delivered_shipments else 0.0

    # Active risk distribution
    risk_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    high_risk_shipments: List[Dict[str, Any]] = []
    active_shipments = db.scalars(select(Shipment).where(Shipment.actual_delivery_at.is_(None))).all()
    for s in active_shipments:
        r = compute_shipment_risk(s, s.customer, s.events, eval_ts)
        risk_counts[r.risk_category] += 1
        if r.risk_category == "HIGH":
            high_risk_shipments.append(
                {
                    "shipment_id": s.shipment_id,
                    "customer_id": s.customer_id,
                    "customer_name": s.customer.customer_name,
                    "service_tier": s.customer.service_tier,
                    "carrier": s.carrier,
                    "transport_mode": s.transport_mode,
                    "status": s.status,
                    "promised_delivery_at": s.promised_delivery_at.isoformat(),
                    "current_eta": s.current_eta.isoformat(),
                    "raw_risk_score": r.raw_risk_score,
                    "risk_category": r.risk_category,
                }
            )
    high_risk_shipments.sort(key=lambda x: x["raw_risk_score"], reverse=True)

    return {
        "snapshot_timestamp": eval_ts.isoformat(),
        "total_shipments": int(total),
        "in_transit": by_status.get("IN_TRANSIT", 0),
        "delivered": by_status.get("DELIVERED", 0),
        "delayed": by_status.get("DELAYED", 0),
        "customs_hold": by_status.get("CUSTOMS_HOLD", 0),
        "exception": by_status.get("EXCEPTION", 0),
        "booked": by_status.get("BOOKED", 0),
        "high_risk_shipments": risk_counts["HIGH"],
        "risk_distribution": risk_counts,
        "status_distribution": by_status,
        "open_tasks": int(open_tasks),
        "pending_approvals": int(pending_drafts),
        "on_time_delivery_pct": otd_pct,
        "top_high_risk": high_risk_shipments[:10],
        "is_synthetic": True,
    }


def get_carrier_metrics(db: Session) -> List[Dict[str, Any]]:
    """Aggregate carrier volume, disruption rates, and critical-tier delay rates."""
    shipments = db.scalars(select(Shipment)).all()
    buckets: Dict[str, Dict[str, Any]] = {}
    for s in shipments:
        b = buckets.setdefault(
            s.carrier,
            {
                "carrier": s.carrier,
                "total_shipments": 0,
                "delivered": 0,
                "delayed": 0,
                "customs_hold": 0,
                "exception": 0,
                "critical_shipments": 0,
                "critical_delayed_or_breached": 0,
            },
        )
        b["total_shipments"] += 1
        if s.status == "DELIVERED":
            b["delivered"] += 1
        if s.status == "DELAYED":
            b["delayed"] += 1
        if s.status == "CUSTOMS_HOLD":
            b["customs_hold"] += 1
        if s.status == "EXCEPTION":
            b["exception"] += 1
        if s.customer.service_tier == "CRITICAL":
            b["critical_shipments"] += 1
            breached = s.actual_delivery_at is not None and (
                ensure_utc(s.actual_delivery_at) > ensure_utc(s.promised_delivery_at)
            )
            if s.status in DISRUPTED_SHIPMENT_STATUSES or breached:
                b["critical_delayed_or_breached"] += 1

    results = []
    for b in buckets.values():
        disrupted = b["delayed"] + b["customs_hold"] + b["exception"]
        b["disruption_rate_pct"] = round(100.0 * disrupted / b["total_shipments"], 2) if b["total_shipments"] else 0.0
        b["critical_delay_rate_pct"] = (
            round(100.0 * b["critical_delayed_or_breached"] / b["critical_shipments"], 2)
            if b["critical_shipments"]
            else 0.0
        )
        results.append(b)

    results.sort(key=lambda x: (x["critical_delay_rate_pct"], x["disruption_rate_pct"]), reverse=True)
    return results


def get_delivery_performance(db: Session, evaluation_time: Optional[datetime] = None) -> Dict[str, Any]:
    """Delivery performance by service tier, transport mode, and active SLA breaches."""
    eval_ts = ensure_utc(evaluation_time or SNAPSHOT_TIMESTAMP)
    shipments = db.scalars(select(Shipment)).all()

    by_tier: Dict[str, Dict[str, int]] = {}
    by_mode: Dict[str, Dict[str, Any]] = {}
    by_customer: Dict[str, Dict[str, Any]] = {}

    for s in shipments:
        tier = s.customer.service_tier
        mode = s.transport_mode
        tb = by_tier.setdefault(tier, {"delivered": 0, "on_time": 0, "late": 0})
        mb = by_mode.setdefault(mode, {"delivered": 0, "total_days": 0.0, "total_shipments": 0, "delayed": 0})
        cb = by_customer.setdefault(
            s.customer_id,
            {
                "customer_id": s.customer_id,
                "customer_name": s.customer.customer_name,
                "service_tier": tier,
                "total_shipments": 0,
                "active_breaches": 0,
                "historical_breaches": 0,
                "at_risk": 0,
            },
        )
        mb["total_shipments"] += 1
        cb["total_shipments"] += 1

        if s.status in DISRUPTED_SHIPMENT_STATUSES:
            mb["delayed"] += 1

        if s.status == "DELIVERED" and s.actual_delivery_at is not None:
            actual = ensure_utc(s.actual_delivery_at)
            promised = ensure_utc(s.promised_delivery_at)
            created = ensure_utc(s.created_at)
            tb["delivered"] += 1
            if actual <= promised:
                tb["on_time"] += 1
            else:
                tb["late"] += 1
                cb["historical_breaches"] += 1
            mb["delivered"] += 1
            mb["total_days"] += (actual - created).total_seconds() / 86400.0
        elif s.actual_delivery_at is None:
            promised = ensure_utc(s.promised_delivery_at)
            eta = ensure_utc(s.current_eta)
            if eval_ts > promised:
                cb["active_breaches"] += 1
            elif eta > promised:
                cb["at_risk"] += 1

    tier_summary = [
        {
            "service_tier": tier,
            "delivered": vals["delivered"],
            "on_time": vals["on_time"],
            "late": vals["late"],
            "on_time_delivery_pct": round(100.0 * vals["on_time"] / vals["delivered"], 2) if vals["delivered"] else 0.0,
        }
        for tier, vals in sorted(by_tier.items())
    ]

    mode_summary = [
        {
            "transport_mode": mode,
            "total_shipments": vals["total_shipments"],
            "delivered": vals["delivered"],
            "delayed": vals["delayed"],
            "avg_delivery_days": round(vals["total_days"] / vals["delivered"], 2) if vals["delivered"] else 0.0,
        }
        for mode, vals in sorted(by_mode.items())
    ]

    breach_customers = [
        c for c in by_customer.values() if c["active_breaches"] > 0 or c["historical_breaches"] > 0
    ]
    breach_customers.sort(key=lambda x: (x["active_breaches"], x["historical_breaches"]), reverse=True)

    return {
        "by_service_tier": tier_summary,
        "by_transport_mode": mode_summary,
        "top_sla_breach_customers": breach_customers[:15],
        "is_synthetic": True,
    }


def get_stale_shipments(
    db: Session, hours: int = RISK_STALE_HOURS_THRESHOLD, evaluation_time: Optional[datetime] = None
) -> List[Dict[str, Any]]:
    """Return active non-BOOKED shipments with latest event older than `hours`."""
    eval_ts = ensure_utc(evaluation_time or SNAPSHOT_TIMESTAMP)
    cutoff = eval_ts - timedelta(hours=hours)
    active = db.scalars(
        select(Shipment).where(Shipment.actual_delivery_at.is_(None), Shipment.status != "BOOKED")
    ).all()
    results = []
    for s in active:
        latest = max((ensure_utc(e.event_time) for e in s.events), default=None)
        if latest and latest < cutoff:
            age_h = round((eval_ts - latest).total_seconds() / 3600.0, 1)
            results.append(
                {
                    "shipment_id": s.shipment_id,
                    "customer_name": s.customer.customer_name,
                    "service_tier": s.customer.service_tier,
                    "carrier": s.carrier,
                    "transport_mode": s.transport_mode,
                    "status": s.status,
                    "last_event_time": latest.isoformat(),
                    "hours_since_last_event": age_h,
                }
            )
    results.sort(key=lambda x: x["hours_since_last_event"], reverse=True)
    return results
