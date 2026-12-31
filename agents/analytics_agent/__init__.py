"""Analytics Agent using predefined safe parameterized queries."""

import time
from typing import Any, Dict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from agents.graph.state import CargoMindState
from agents.tools import (
    get_access_denied_logs,
    get_carrier_metrics,
    get_delivery_performance,
    get_overview_metrics,
    get_pending_drafts_summary,
)
from database.schema.models import OperationalTask
from shared.constants import OPEN_TASK_STATUSES


def run_analytics_agent(state: CargoMindState, db: Session) -> Dict[str, Any]:
    t0 = time.perf_counter()
    q = state.get("query", "").lower()
    traces = list(state.get("tool_traces", []))
    data: Dict[str, Any] = {}

    if "access_denied" in q or "audit" in q:
        denied = get_access_denied_logs(db, limit=15)
        data["access_denied_logs"] = denied
        traces.append({
            "tool_name": "get_access_denied_logs",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Retrieved {len(denied)} ACCESS_DENIED audit log records.",
        })
    elif "draft" in q or "pending" in q and "approval" in q:
        drafts = get_pending_drafts_summary(db)
        data["notification_drafts_summary"] = drafts
        traces.append({
            "tool_name": "get_pending_drafts_summary",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Pending approvals: {drafts['pending_pct']}% of {drafts['total_drafts']} drafts.",
        })
    elif "task" in q:
        rows = db.execute(
            select(OperationalTask.priority, OperationalTask.task_type, func.count())
            .where(OperationalTask.task_status.in_(OPEN_TASK_STATUSES))
            .group_by(OperationalTask.priority, OperationalTask.task_type)
        ).all()
        data["open_tasks_breakdown"] = [
            {"priority": r[0], "task_type": r[1], "count": int(r[2])} for r in rows
        ]
        traces.append({
            "tool_name": "open_tasks_breakdown",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Grouped open tasks into {len(rows)} priority/type buckets.",
        })
    elif "carrier" in q:
        carriers = get_carrier_metrics(db)
        data["carriers"] = carriers
        traces.append({
            "tool_name": "get_carrier_metrics",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Computed delay & critical delay rates across {len(carriers)} carriers.",
        })
    elif "on-time" in q or "otd" in q or "mode" in q or "duration" in q or "sla breach" in q or "customer" in q:
        perf = get_delivery_performance(db)
        overview = get_overview_metrics(db)
        data["delivery_performance"] = perf
        data["on_time_delivery_pct"] = overview["on_time_delivery_pct"]
        traces.append({
            "tool_name": "get_delivery_performance",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"OTD={overview['on_time_delivery_pct']}%; computed tier, mode & customer SLA metrics.",
        })
    else:
        overview = get_overview_metrics(db)
        data["overview"] = overview
        traces.append({
            "tool_name": "get_overview_metrics",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Computed overview for {overview['total_shipments']} shipments.",
        })

    completed = list(state.get("completed_agents", []))
    completed.append("analytics_agent")
    return {
        "analytics_data": data,
        "tool_traces": traces,
        "completed_agents": completed,
        "step_count": state.get("step_count", 0) + 1,
    }
