"""Risk Analysis Agent (calls MCP server tools exclusively; zero SQLAlchemy)."""

import time
from typing import Any, Dict

from agents.graph.state import CargoMindState
from agents.tools import (
    mcp_calculate_shipment_risk,
    mcp_get_stale_shipments,
    mcp_scan_critical_at_risk,
)
from shared.constants import RISK_DISCLAIMER


def run_risk_agent(state: CargoMindState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    query_lower = state.get("query", "").lower()
    shipment_ids = state.get("shipment_ids", [])
    traces = list(state.get("tool_traces", []))
    risk_output: Dict[str, Any] = {"disclaimer": RISK_DISCLAIMER, "assessments": []}

    for sid in shipment_ids[:5]:
        assessment = mcp_calculate_shipment_risk(sid)
        if assessment.get("found"):
            risk_output["assessments"].append(assessment)
            traces.append({
                "tool_name": "mcp:calculate_shipment_risk",
                "agent": "risk_agent",
                "status": "ok",
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
                "summary": f"{sid}: raw score {assessment['raw_risk_score']} ({assessment['risk_category']}).",
            })

    history_text = " ".join(
        str(t.get("content", "")).lower() for t in (state.get("conversation_history") or [])[-2:]
    )
    if "stale" in query_lower or "48" in query_lower or ("stale" in history_text and not shipment_ids):
        stale = mcp_get_stale_shipments(hours=48)
        risk_output["stale_shipments"] = stale["shipments"][:15]
        risk_output["stale_count"] = stale["count"]
        traces.append({
            "tool_name": "mcp:get_stale_shipments",
            "agent": "risk_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Found {stale['count']} active shipments with tracking older than 48h.",
        })

    if (
        "at risk" in query_lower
        or "high-risk" in query_lower
        or "high risk" in query_lower
        or ("critical" in query_lower and not shipment_ids)
    ):
        scan = mcp_scan_critical_at_risk()
        risk_output["critical_at_risk"] = scan["critical_at_risk"]
        risk_output["high_risk_by_carrier"] = scan["high_risk_by_carrier"]
        traces.append({
            "tool_name": "mcp:scan_critical_at_risk",
            "agent": "risk_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Evaluated {scan['active_evaluated']} active shipments; surfaced {scan['critical_at_risk_total']} critical at-risk.",
        })

    completed = list(state.get("completed_agents", []))
    completed.append("risk_agent")
    return {
        "risk_data": risk_output,
        "tool_traces": traces,
        "completed_agents": completed,
        "step_count": state.get("step_count", 0) + 1,
    }
