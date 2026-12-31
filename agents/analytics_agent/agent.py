"""Analytics Agent (calls MCP server tools exclusively; zero SQLAlchemy)."""

import time
from typing import Any, Dict

from agents.graph.state import CargoMindState
from agents.tools import (
    mcp_get_access_denied_logs,
    mcp_get_carrier_metrics,
    mcp_get_delivery_performance,
    mcp_get_open_tasks_breakdown,
    mcp_get_overview_metrics,
    mcp_get_pending_drafts_summary,
)


def run_analytics_agent(state: CargoMindState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    q = state.get("query", "").lower()
    traces = list(state.get("tool_traces", []))
    data: Dict[str, Any] = {}

    if "access_denied" in q or "audit" in q:
        denied = mcp_get_access_denied_logs(limit=15)["logs"]
        data["access_denied_logs"] = denied
        traces.append({
            "tool_name": "mcp:get_audit_access_denied",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Retrieved {len(denied)} ACCESS_DENIED audit log records.",
        })
    elif "draft" in q or ("pending" in q and "approval" in q):
        drafts = mcp_get_pending_drafts_summary()
        data["notification_drafts_summary"] = drafts
        traces.append({
            "tool_name": "mcp:get_pending_drafts_summary",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Pending approvals: {drafts['pending_pct']}% of {drafts['total_drafts']} drafts.",
        })
    elif "task" in q:
        rows = mcp_get_open_tasks_breakdown()
        data["open_tasks_breakdown"] = rows
        traces.append({
            "tool_name": "mcp:get_open_tasks_breakdown",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Grouped open tasks into {len(rows)} priority/type buckets.",
        })
    elif "carrier" in q:
        carriers = mcp_get_carrier_metrics()["carriers"]
        data["carriers"] = carriers
        traces.append({
            "tool_name": "mcp:get_carrier_metrics",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Computed delay & critical delay rates across {len(carriers)} carriers.",
        })
    elif "on-time" in q or "otd" in q or "mode" in q or "duration" in q or "sla breach" in q or "customer" in q:
        perf = mcp_get_delivery_performance()
        overview = mcp_get_overview_metrics()
        data["delivery_performance"] = perf
        data["on_time_delivery_pct"] = overview["on_time_delivery_pct"]
        traces.append({
            "tool_name": "mcp:get_delivery_performance",
            "agent": "analytics_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"OTD={overview['on_time_delivery_pct']}%; computed tier, mode & customer SLA metrics.",
        })
    else:
        overview = mcp_get_overview_metrics()
        data["overview"] = overview
        traces.append({
            "tool_name": "mcp:get_overview_metrics",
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
