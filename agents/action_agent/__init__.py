"""Action Agent preparing HITL-gated task proposals and PENDING_APPROVAL notification drafts."""

import time
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from agents.graph.state import CargoMindState
from agents.tools import get_shipment_details


def run_action_agent(state: CargoMindState, db: Session) -> Dict[str, Any]:
    t0 = time.perf_counter()
    q = state.get("query", "").lower()
    shipment_ids = state.get("shipment_ids", [])
    traces = list(state.get("tool_traces", []))

    proposed_tasks: List[Dict[str, str]] = []
    notification_drafts: List[Dict[str, str]] = []

    for sid in shipment_ids[:2]:
        s = get_shipment_details(db, sid)
        if not s:
            continue
        status = s["status"]
        if status == "CUSTOMS_HOLD":
            proposed_tasks.extend([
                {
                    "shipment_id": sid,
                    "task_type": "REQUEST_CUSTOMS_UPDATE",
                    "priority": "CRITICAL" if s["service_tier"] == "CRITICAL" else "HIGH",
                    "title": f"Request customs broker status & missing document update for {sid}",
                    "sop_ref": "SOP-002",
                },
                {
                    "shipment_id": sid,
                    "task_type": "ESCALATE_SLA_BREACH",
                    "priority": "CRITICAL",
                    "title": f"Escalate customs hold on {sid} to L2/L3 per SOP-002 Section 5",
                    "sop_ref": "SOP-002 / SOP-003",
                },
            ])
        elif status == "EXCEPTION":
            proposed_tasks.extend([
                {
                    "shipment_id": sid,
                    "task_type": "INVESTIGATE_EXCEPTION",
                    "priority": "HIGH",
                    "title": f"Collect delivery exception photos & POD notes for {sid}",
                    "sop_ref": "SOP-006",
                },
                {
                    "shipment_id": sid,
                    "task_type": "CONTACT_CARRIER",
                    "priority": "HIGH",
                    "title": f"File carrier notice of claim within 48h window for {sid}",
                    "sop_ref": "SOP-006",
                },
            ])
        else:
            proposed_tasks.extend([
                {
                    "shipment_id": sid,
                    "task_type": "CONTACT_CARRIER",
                    "priority": "HIGH",
                    "title": f"Validate revised ETA with {s['carrier']} for {sid}",
                    "sop_ref": "SOP-001",
                },
                {
                    "shipment_id": sid,
                    "task_type": "ESCALATE_SLA_BREACH",
                    "priority": "CRITICAL" if s["service_tier"] == "CRITICAL" else "HIGH",
                    "title": f"Review SLA escalation tier for {sid} ({s['service_tier']})",
                    "sop_ref": "SOP-003",
                },
            ])

        if any(k in q for k in ("draft", "email", "notify", "notification", "sms", "message")):
            subject = f"Update on Shipment {sid} ({s['origin_city']} to {s['destination_city']})"
            body = (
                f"Dear {s['customer_name']} Operations Team,\n\n"
                f"We are writing to share an active update regarding shipment {sid} "
                f"(carrier: {s['carrier']}, tracking: {s['tracking_reference']}). "
                f"Its current operational status is {s['status']}, with a latest forecasted arrival "
                f"of {s['current_eta']}.\n\n"
                f"Our team is actively coordinating with the carrier to expedite delivery and will "
                f"provide the next milestone update as soon as confirmed.\n\n"
                f"Note: This is a DRAFT pending MANAGER/ADMIN review (SOP-004 / SOP-009). "
                f"It has NOT been sent automatically."
            )
            draft_record: Dict[str, Any] = {
                "shipment_id": sid,
                "customer_name": s["customer_name"],
                "channel": "EMAIL",
                "recipient": s["contact_email"],
                "approval_status": "PENDING_APPROVAL",
                "subject": subject,
                "body": body,
                "guardrails_applied": [
                    "No internal numeric risk score included (SOP-004).",
                    "No unauthorized SLA credit commitment included (SOP-004).",
                    "Status strictly PENDING_APPROVAL; requires MANAGER or ADMIN approval (SOP-009).",
                ],
            }
            # Persist real PENDING_APPROVAL draft in PostgreSQL via MCP tool helper
            try:
                from mcp_server.server import mcp_create_notification_draft

                persisted = mcp_create_notification_draft(
                    shipment_id=sid,
                    subject=subject,
                    body=body,
                    channel="EMAIL",
                    actor_user_id=state.get("user_id", "USR-001"),
                )
                if persisted.get("ok"):
                    draft_record["draft_id"] = persisted["draft_id"]
                    draft_record["persisted"] = True
            except Exception:
                draft_record["persisted"] = False
            notification_drafts.append(draft_record)

    traces.append({
        "tool_name": "propose_hitl_actions",
        "agent": "action_agent",
        "status": "ok",
        "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
        "summary": (
            f"Prepared {len(proposed_tasks)} task proposal(s) and "
            f"{len(notification_drafts)} PENDING_APPROVAL draft(s). Zero auto-sends executed."
        ),
    })

    completed = list(state.get("completed_agents", []))
    completed.append("action_agent")
    return {
        "action_data": {
            "proposed_tasks": proposed_tasks,
            "notification_drafts": notification_drafts,
            "auto_send_allowed": False,
            "approval_required_roles": ["MANAGER", "ADMIN"],
        },
        "tool_traces": traces,
        "completed_agents": completed,
        "step_count": state.get("step_count", 0) + 1,
    }
