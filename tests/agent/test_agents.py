"""Agent routing, tool execution, RAG retrieval, and HITL guardrail tests."""

from agents.graph.supervisor import classify_and_plan
from agents.graph.workflow import run_assistant_query


def test_supervisor_multi_agent_routing_for_delay_investigation():
    plan = classify_and_plan({"query": "Why is shipment SHP-000123 delayed, and what should operations do?"})
    assert "SHP-000123" in plan["shipment_ids"]
    assert "shipment_agent" in plan["planned_agents"]
    assert "risk_agent" in plan["planned_agents"]
    assert "rag_agent" in plan["planned_agents"]


def test_full_delay_investigation_flow(db_session):
    resp = run_assistant_query(
        query="Why is SHP-000123 delayed and what should operations do? Draft an email.",
        db=db_session,
        user_id="USR-001",
        user_role="ANALYST",
    )
    assert "shipment_agent" in resp.selected_agents
    assert "risk_agent" in resp.selected_agents
    assert "action_agent" in resp.selected_agents
    assert "105" in resp.message
    assert "PENDING_APPROVAL" in resp.message
    assert resp.structured_data["actions"]["auto_send_allowed"] is False
    assert resp.citations


def test_carrier_analytics_identifies_pacificbridge(db_session):
    resp = run_assistant_query(
        query="Which carrier has the highest delay rate for critical shipments?",
        db=db_session,
    )
    normalized = " ".join(resp.message.replace("\u202f", " ").replace("\xa0", " ").split())
    assert "analytics_agent" in resp.selected_agents
    assert "PacificBridge Freight" in normalized
    assert "71.43%" in normalized or "71.4%" in normalized


def test_rag_customs_escalation_citations(db_session):
    resp = run_assistant_query(
        query="A critical shipment is stuck in customs. What is the escalation process according to our SOP?",
        db=db_session,
    )
    assert "rag_agent" in resp.selected_agents
    doc_ids = {c.document_id for c in resp.citations}
    assert "SOP-002" in doc_ids
