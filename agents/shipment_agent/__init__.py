"""Shipment Intelligence Agent."""

import time
from typing import Any, Dict

from sqlalchemy.orm import Session

from agents.graph.state import CargoMindState
from agents.tools import (
    get_customer_details,
    get_open_tasks_for_shipment,
    get_shipment_details,
    get_shipment_events,
    search_shipments,
)


def run_shipment_agent(state: CargoMindState, db: Session) -> Dict[str, Any]:
    t0 = time.perf_counter()
    shipment_ids = state.get("shipment_ids", [])
    customer_ids = state.get("customer_ids", [])
    traces = list(state.get("tool_traces", []))
    results: Dict[str, Any] = {"shipments": [], "missing_shipment_ids": [], "customers": []}

    for sid in shipment_ids[:5]:
        details = get_shipment_details(db, sid)
        if not details:
            results["missing_shipment_ids"].append(sid)
            traces.append({
                "tool_name": "get_shipment_details",
                "agent": "shipment_agent",
                "status": "not_found",
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
                "summary": f"Shipment {sid} not found in database.",
            })
            continue
        events = get_shipment_events(db, sid)
        tasks = get_open_tasks_for_shipment(db, sid)
        details["events"] = events
        details["latest_event"] = events[-1] if events else None
        details["open_tasks"] = tasks
        results["shipments"].append(details)
        traces.append({
            "tool_name": "get_shipment_details+get_shipment_events",
            "agent": "shipment_agent",
            "status": "ok",
            "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
            "summary": f"Loaded {sid} ({details['status']}) with {len(events)} events and {len(tasks)} open tasks.",
        })

    for cid in customer_ids[:3]:
        cust = get_customer_details(db, cid)
        if cust:
            portfolio = search_shipments(db, customer_id=cid, page_size=25)
            cust["shipments"] = portfolio["items"]
            cust["total_shipments"] = portfolio["total"]
            results["customers"].append(cust)
            traces.append({
                "tool_name": "get_customer_details+search_shipments",
                "agent": "shipment_agent",
                "status": "ok",
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
                "summary": f"Loaded customer {cid} ({cust['customer_name']}) with {portfolio['total']} shipments.",
            })

    completed = list(state.get("completed_agents", []))
    completed.append("shipment_agent")
    return {
        "shipment_data": results,
        "tool_traces": traces,
        "completed_agents": completed,
        "step_count": state.get("step_count", 0) + 1,
    }
