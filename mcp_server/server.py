"""CargoMind Model Context Protocol (MCP) Server.

Exposes typed, guarded logistics operations tools backed by PostgreSQL,
exact SOP-007 heuristic risk scoring, Qdrant semantic search (Gemini embeddings),
and HITL-gated task / notification draft creation.

Supports both stdio (for Cursor / Claude Desktop / Antigravity) and SSE transports:
    python -m mcp_server.server --transport stdio
    python -m mcp_server.server --transport sse --host 0.0.0.0 --port 8001
"""

import argparse
from datetime import datetime, timedelta, timezone
import json
from typing import Any, Dict, List, Optional
import uuid

from dotenv import load_dotenv

load_dotenv()

from database.connection import session_scope
from database.queries.analytics import (
    get_carrier_metrics as _get_carrier_metrics,
    get_delivery_performance as _get_delivery_performance,
    get_overview_metrics as _get_overview_metrics,
    get_stale_shipments as _get_stale_shipments,
)
from database.repositories import AuditRepository, NotificationRepository, ShipmentRepository, TaskRepository
from database.schema.models import NotificationDraft, OperationalTask
from mcp_server.db_tools import (
    calculate_shipment_risk_tool,
    execute_safe_readonly_sql,
    get_access_denied_logs,
    get_customer_details as _get_customer_details,
    get_open_tasks_breakdown as _get_open_tasks_breakdown,
    get_open_tasks_for_shipment,
    get_pending_drafts_summary as _get_pending_drafts_summary,
    get_shipment_details as _get_shipment_details,
    get_shipment_events as _get_shipment_events,
    scan_critical_at_risk as _scan_critical_at_risk,
    search_shipments as _search_shipments,
)
from rag.retrieval import KnowledgeRetriever


# ---------------------------------------------------------------------------
# Pure Python tool registry (also callable directly by LangGraph agents)
# ---------------------------------------------------------------------------

def mcp_get_shipment_details(shipment_id: str) -> Dict[str, Any]:
    with session_scope() as db:
        result = _get_shipment_details(db, shipment_id)
        if not result:
            return {"found": False, "shipment_id": shipment_id.upper(), "error": f"Shipment {shipment_id} not found."}
        result["found"] = True
        result["open_tasks"] = get_open_tasks_for_shipment(db, shipment_id)
        return result


def mcp_get_shipment_events(shipment_id: str) -> Dict[str, Any]:
    with session_scope() as db:
        events = _get_shipment_events(db, shipment_id)
        return {"shipment_id": shipment_id.upper(), "count": len(events), "events": events}


def mcp_get_customer_details(customer_id: str) -> Dict[str, Any]:
    with session_scope() as db:
        cust = _get_customer_details(db, customer_id)
        if not cust:
            return {"found": False, "customer_id": customer_id.upper()}
        portfolio = _search_shipments(db, customer_id=customer_id, page_size=25)
        cust["found"] = True
        cust["total_shipments"] = portfolio["total"]
        cust["shipments"] = portfolio["items"]
        return cust


def mcp_search_shipments(
    query: Optional[str] = None,
    status: Optional[str] = None,
    carrier: Optional[str] = None,
    priority: Optional[str] = None,
    transport_mode: Optional[str] = None,
    customer_id: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    with session_scope() as db:
        return _search_shipments(
            db,
            query=query,
            status=status,
            carrier=carrier,
            priority=priority,
            transport_mode=transport_mode,
            customer_id=customer_id,
            page=page,
            page_size=min(page_size, 50),
        )


def mcp_calculate_shipment_risk(shipment_id: str) -> Dict[str, Any]:
    with session_scope() as db:
        risk = calculate_shipment_risk_tool(db, shipment_id)
        if not risk:
            return {"found": False, "shipment_id": shipment_id.upper(), "error": f"Shipment {shipment_id} not found."}
        risk["found"] = True
        return risk


def mcp_get_stale_shipments(hours: int = 48) -> Dict[str, Any]:
    with session_scope() as db:
        items = _get_stale_shipments(db, hours=hours)
        return {"threshold_hours": hours, "count": len(items), "shipments": items[:20]}


def mcp_scan_critical_at_risk() -> Dict[str, Any]:
    with session_scope() as db:
        return _scan_critical_at_risk(db)


def mcp_get_open_tasks_breakdown() -> List[Dict[str, Any]]:
    with session_scope() as db:
        return _get_open_tasks_breakdown(db)


def mcp_get_pending_drafts_summary() -> Dict[str, Any]:
    with session_scope() as db:
        return _get_pending_drafts_summary(db)


def mcp_get_overview_metrics() -> Dict[str, Any]:
    with session_scope() as db:
        return _get_overview_metrics(db)


def mcp_get_carrier_metrics() -> Dict[str, Any]:
    with session_scope() as db:
        return {"carriers": _get_carrier_metrics(db)}


def mcp_get_delivery_performance() -> Dict[str, Any]:
    with session_scope() as db:
        return _get_delivery_performance(db)


def mcp_run_readonly_sql(sql: str, max_limit: int = 100) -> Dict[str, Any]:
    with session_scope() as db:
        return execute_safe_readonly_sql(db, sql, max_limit=min(max_limit, 200))


def mcp_get_access_denied_logs(limit: int = 20) -> Dict[str, Any]:
    with session_scope() as db:
        return {"logs": get_access_denied_logs(db, limit=min(limit, 50))}


def mcp_search_sops(
    query: str,
    document_id: Optional[str] = None,
    category: Optional[str] = None,
    source_type: Optional[str] = None,
    top_k: int = 4,
) -> Dict[str, Any]:
    filters = {
        k: v
        for k, v in {
            "document_id": document_id,
            "category": category,
            "source_type": source_type,
        }.items()
        if v
    }
    citations, backend = KnowledgeRetriever().search(
        query=query, top_k=min(top_k, 8), filters=filters or None
    )
    return {
        "backend": backend,
        "count": len(citations),
        "results": [c.model_dump(mode="json") for c in citations],
    }


def mcp_create_notification_draft(
    shipment_id: str,
    subject: str,
    body: str,
    channel: str = "EMAIL",
    actor_user_id: str = "USR-001",
) -> Dict[str, Any]:
    """Always creates a PENDING_APPROVAL draft (never sends externally)."""
    with session_scope() as db:
        shipment = ShipmentRepository(db).get_by_id(shipment_id)
        if not shipment:
            return {"ok": False, "error": f"Shipment {shipment_id} not found."}
        draft = NotificationDraft(
            draft_id=f"DRF-{uuid.uuid4().hex[:8].upper()}",
            shipment_id=shipment.shipment_id,
            channel=channel.upper() if channel.upper() in ("EMAIL", "PORTAL_MESSAGE", "SMS_ALERT") else "EMAIL",
            recipient=shipment.customer.contact_email,
            subject=subject[:255],
            body=body,
            approval_status="PENDING_APPROVAL",
            created_at=datetime.now(timezone.utc),
            approved_by=None,
            is_synthetic=True,
        )
        created = NotificationRepository(db).create(draft)
        AuditRepository(db).record(
            user_id=actor_user_id,
            action="MCP_CREATE_NOTIFICATION_DRAFT",
            resource_id=created.draft_id,
            details=f"Agent/MCP created PENDING_APPROVAL {created.channel} draft for {created.shipment_id}.",
        )
        return {
            "ok": True,
            "draft_id": created.draft_id,
            "shipment_id": created.shipment_id,
            "recipient": created.recipient,
            "channel": created.channel,
            "approval_status": created.approval_status,
            "auto_send_allowed": False,
        }


def mcp_create_operational_task(
    shipment_id: str,
    task_type: str,
    title: str,
    description: str,
    priority: str = "HIGH",
    assigned_to: str = "elena.rossi",
    actor_user_id: str = "USR-001",
) -> Dict[str, Any]:
    valid_types = {
        "CONTACT_CARRIER",
        "REQUEST_CUSTOMS_UPDATE",
        "NOTIFY_CUSTOMER",
        "REVIEW_ETA",
        "INVESTIGATE_EXCEPTION",
        "ESCALATE_SLA_BREACH",
    }
    norm_type = task_type.upper() if task_type.upper() in valid_types else "INVESTIGATE_EXCEPTION"
    norm_priority = priority.upper() if priority.upper() in ("LOW", "MEDIUM", "HIGH", "CRITICAL") else "HIGH"
    with session_scope() as db:
        shipment = ShipmentRepository(db).get_by_id(shipment_id)
        if not shipment:
            return {"ok": False, "error": f"Shipment {shipment_id} not found."}
        now = datetime.now(timezone.utc)
        task = OperationalTask(
            task_id=f"TSK-{uuid.uuid4().hex[:8].upper()}",
            shipment_id=shipment.shipment_id,
            task_type=norm_type,
            title=title[:255],
            description=description,
            priority=norm_priority,
            task_status="OPEN",
            assigned_to=assigned_to,
            created_at=now,
            due_at=now + timedelta(hours=24),
            is_synthetic=True,
        )
        created = TaskRepository(db).create(task)
        AuditRepository(db).record(
            user_id=actor_user_id,
            action="MCP_CREATE_TASK",
            resource_id=created.task_id,
            details=f"Agent/MCP created {created.task_type} task for {created.shipment_id} ({created.priority}).",
        )
        return {
            "ok": True,
            "task_id": created.task_id,
            "shipment_id": created.shipment_id,
            "task_type": created.task_type,
            "priority": created.priority,
            "task_status": created.task_status,
            "title": created.title,
        }


def build_fastmcp_server():
    """Create and register all CargoMind tools on an MCPServer (mcp 2.x) / FastMCP (mcp 1.x)."""
    try:
        from mcp.server.mcpserver import MCPServer as _MCPServer
    except ImportError:
        from mcp.server.fastmcp import FastMCP as _MCPServer

    mcp = _MCPServer("CargoMind Logistics MCP Server")

    @mcp.tool()
    def get_shipment_details(shipment_id: str) -> str:
        """Fetch authoritative shipment details, customer tier, ETA, status, and open tasks from PostgreSQL."""
        return json.dumps(mcp_get_shipment_details(shipment_id), default=str)

    @mcp.tool()
    def get_shipment_events(shipment_id: str) -> str:
        """Fetch chronological tracking timeline events for a shipment from PostgreSQL."""
        return json.dumps(mcp_get_shipment_events(shipment_id), default=str)

    @mcp.tool()
    def get_customer_details(customer_id: str) -> str:
        """Fetch customer profile, service tier, SLA days, and shipment portfolio."""
        return json.dumps(mcp_get_customer_details(customer_id), default=str)

    @mcp.tool()
    def search_shipments(
        query: str = "",
        status: str = "",
        carrier: str = "",
        priority: str = "",
        transport_mode: str = "",
        customer_id: str = "",
    ) -> str:
        """Search and filter shipments across PostgreSQL."""
        return json.dumps(
            mcp_search_shipments(
                query=query or None,
                status=status or None,
                carrier=carrier or None,
                priority=priority or None,
                transport_mode=transport_mode or None,
                customer_id=customer_id or None,
            ),
            default=str,
        )

    @mcp.tool()
    def calculate_shipment_risk(shipment_id: str) -> str:
        """Compute the exact deterministic SOP-007 heuristic risk score (0-120) and triggered factors."""
        return json.dumps(mcp_calculate_shipment_risk(shipment_id), default=str)

    @mcp.tool()
    def get_stale_shipments(hours: int = 48) -> str:
        """List active non-BOOKED shipments with no tracking update for more than `hours` hours."""
        return json.dumps(mcp_get_stale_shipments(hours=hours), default=str)

    @mcp.tool()
    def get_overview_metrics() -> str:
        """Get dashboard KPIs, status distribution, risk distribution, and OTD%."""
        return json.dumps(mcp_get_overview_metrics(), default=str)

    @mcp.tool()
    def get_carrier_metrics() -> str:
        """Compare carrier disruption rates and CRITICAL-tier delay rates."""
        return json.dumps(mcp_get_carrier_metrics(), default=str)

    @mcp.tool()
    def get_delivery_performance() -> str:
        """Analyze OTD% by service tier, average days by transport mode, and top SLA breach customers."""
        return json.dumps(mcp_get_delivery_performance(), default=str)

    @mcp.tool()
    def run_readonly_sql(sql: str, max_limit: int = 100) -> str:
        """Execute a validated read-only SELECT/WITH query against PostgreSQL (mutations strictly blocked)."""
        return json.dumps(mcp_run_readonly_sql(sql=sql, max_limit=max_limit), default=str)

    @mcp.tool()
    def get_audit_access_denied(limit: int = 20) -> str:
        """Retrieve recent ACCESS_DENIED audit log entries."""
        return json.dumps(mcp_get_access_denied_logs(limit=limit), default=str)

    @mcp.tool()
    def search_sops(
        query: str,
        document_id: str = "",
        category: str = "",
        source_type: str = "",
        top_k: int = 4,
    ) -> str:
        """Semantic search over SOP-001..SOP-010 and REF-001..REF-007 in Qdrant with metadata filters."""
        return json.dumps(
            mcp_search_sops(
                query=query,
                document_id=document_id or None,
                category=category or None,
                source_type=source_type or None,
                top_k=top_k,
            ),
            default=str,
        )

    @mcp.tool()
    def create_notification_draft(
        shipment_id: str,
        subject: str,
        body: str,
        channel: str = "EMAIL",
    ) -> str:
        """Create a PENDING_APPROVAL customer notification draft in PostgreSQL (never sends externally)."""
        return json.dumps(
            mcp_create_notification_draft(shipment_id=shipment_id, subject=subject, body=body, channel=channel),
            default=str,
        )

    @mcp.tool()
    def create_operational_task(
        shipment_id: str,
        task_type: str,
        title: str,
        description: str,
        priority: str = "HIGH",
    ) -> str:
        """Create an OPEN follow-up operational task linked to a shipment in PostgreSQL."""
        return json.dumps(
            mcp_create_operational_task(
                shipment_id=shipment_id,
                task_type=task_type,
                title=title,
                description=description,
                priority=priority,
            ),
            default=str,
        )

    return mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CargoMind MCP Server.")
    parser.add_argument("--transport", choices=["stdio", "sse"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()

    mcp = build_fastmcp_server()
    if args.transport == "sse":
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        mcp.run(transport="sse")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
