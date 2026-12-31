"""Risk Analysis Agent implementing the exact SOP-007 heuristic."""

import time
from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.orm import Session

from agents.graph.state import CargoMindState
from agents.tools import calculate_shipment_risk_tool, get_stale_shipments
from database.queries.analytics import compute_shipment_risk
from database.schema.models import Shipment
from shared.constants import RISK_DISCLAIMER, SNAPSHOT_TIMESTAMP
from shared.utilities import ensure_utc


def run_risk_agent(state: CargoMindState, db: Session) -> Dict[str, Any]:
    t0 = time.perf_counter()
    query_lower = state.get("query", "").lower()
    shipment_ids = state.get("shipment_ids", [])
    traces = list(state.get("tool_traces", []))
    risk_output: Dict[str, Any] = {"disclaimer": RISK_DISCLAIMER, "assessments": []}

    for sid in shipment_ids[:5]:
        assessment = calculate_shipment_risk_tool(db, sid)
        if assessment:
            risk_output["assessments"].append(assessment)
            traces.append({
                "tool_name": "calculate_shipment_risk",
                "agent": "risk_agent",
                "status": "ok",
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
                "summary": f"{sid}: raw score {assessment['raw_risk_score']} ({assessment['risk_category']}).",
            })

    history_text = " ".join(str(t.get("content", "")).lower() for t in (state.get("conversation_history") or [])[-2:])
    if "stale" in query_lower or "48" in query_lower or ("stale" in history_text and not shipment_ids):
        stale = get_stale_shipments(db, hours=48, evaluation_time=SNAPSHOT_TIMESTAMP)
        risk_output["stale_shipments"] = stale[:15]
        risk_output["stale_count"] = len(stale)
        traces.append({
            "tool_name": "get_stale_shipments",
            "agent": "risk_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Found {len(stale)} active shipments with tracking older than 48h.",
        })

    if (
        "at risk" in query_lower
        or "high-risk" in query_lower
        or "high risk" in query_lower
        or ("critical" in query_lower and not shipment_ids)
    ):
        active = db.scalars(select(Shipment).where(Shipment.actual_delivery_at.is_(None))).all()
        scored = []
        by_carrier: Dict[str, int] = {}
        for s in active:
            r = compute_shipment_risk(s, s.customer, s.events, SNAPSHOT_TIMESTAMP)
            if r.risk_category == "HIGH":
                by_carrier[s.carrier] = by_carrier.get(s.carrier, 0) + 1
            if s.customer.service_tier == "CRITICAL" and r.raw_risk_score >= 30:
                not_yet_past = ensure_utc(s.promised_delivery_at) >= SNAPSHOT_TIMESTAMP
                scored.append({
                    "shipment_id": s.shipment_id,
                    "customer_name": s.customer.customer_name,
                    "carrier": s.carrier,
                    "status": s.status,
                    "raw_risk_score": r.raw_risk_score,
                    "risk_category": r.risk_category,
                    "not_yet_past_promised": not_yet_past,
                    "promised_delivery_at": s.promised_delivery_at.isoformat(),
                    "current_eta": s.current_eta.isoformat(),
                })
        scored.sort(key=lambda x: x["raw_risk_score"], reverse=True)
        risk_output["critical_at_risk"] = scored[:15]
        risk_output["high_risk_by_carrier"] = sorted(by_carrier.items(), key=lambda x: x[1], reverse=True)
        traces.append({
            "tool_name": "scan_active_risk_portfolio",
            "agent": "risk_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Evaluated {len(active)} active shipments; surfaced {len(scored)} critical at-risk.",
        })

    completed = list(state.get("completed_agents", []))
    completed.append("risk_agent")
    return {
        "risk_data": risk_output,
        "tool_traces": traces,
        "completed_agents": completed,
        "step_count": state.get("step_count", 0) + 1,
    }
