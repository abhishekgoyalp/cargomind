"""LangGraph StateGraph orchestrator with MemorySaver checkpointing."""

import time
from typing import Any, Dict, Optional
import uuid

from sqlalchemy.orm import Session

from agents.action_agent import run_action_agent
from agents.analytics_agent import run_analytics_agent
from agents.graph.routing import route_next_agent
from agents.graph.state import CargoMindState
from agents.graph.supervisor import classify_and_plan, synthesize_response
from agents.graph.verifier import verify_grounding
from agents.memory import conversation_memory
from agents.rag_agent import run_rag_agent
from agents.risk_agent import run_risk_agent
from agents.shipment_agent import run_shipment_agent
from rag.retrieval import KnowledgeRetriever
from shared.schemas import AgentResponse, Citation, ToolTrace


def _summarize_node_output(name: str, out: Dict[str, Any]) -> Dict[str, Any]:
    """Extract concise, meaningful contribution details for Langfuse span outputs."""
    if name == "supervisor_plan":
        return {
            "intent": out.get("intent"),
            "planned_agents": out.get("planned_agents", []),
            "shipment_ids": out.get("shipment_ids", []),
            "customer_ids": out.get("customer_ids", []),
            "execution_mode": out.get("execution_mode"),
        }
    if name == "agent:shipment_agent":
        sd = out.get("shipment_data") or {}
        return {
            "shipments_found": [
                {
                    "shipment_id": s.get("shipment_id"),
                    "status": s.get("status"),
                    "carrier": s.get("carrier"),
                    "events_count": len(s.get("events", [])),
                    "open_tasks_count": len(s.get("open_tasks", [])),
                    "latest_event": (s.get("latest_event") or {}).get("event_type"),
                }
                for s in sd.get("shipments", [])
            ],
            "missing_shipment_ids": sd.get("missing_shipment_ids", []),
            "customers_found": [c.get("customer_id") for c in sd.get("customers", [])],
        }
    if name == "agent:risk_agent":
        rd = out.get("risk_data") or {}
        return {
            "assessments": [
                {
                    "shipment_id": a.get("shipment_id"),
                    "raw_risk_score": a.get("raw_risk_score"),
                    "risk_category": a.get("risk_category"),
                    "triggered_rules": [f["rule"] for f in a.get("triggered_factors", []) if f.get("triggered")],
                }
                for a in rd.get("assessments", [])
            ],
            "stale_count": rd.get("stale_count"),
            "critical_at_risk_count": len(rd.get("critical_at_risk", [])),
        }
    if name == "agent:analytics_agent":
        ad = out.get("analytics_data") or {}
        return {
            "keys": sorted(ad.keys()),
            "on_time_delivery_pct": ad.get("on_time_delivery_pct"),
            "carriers_count": len(ad.get("carriers", [])) if "carriers" in ad else None,
            "top_carrier": (ad.get("carriers") or [{}])[0].get("carrier") if ad.get("carriers") else None,
        }
    if name == "agent:rag_agent":
        rg = out.get("rag_data") or {}
        return {
            "backend": rg.get("backend"),
            "document_ids": rg.get("document_ids", []),
            "chunks": [
                {
                    "document_id": c.get("document_id"),
                    "section": c.get("section"),
                    "score": c.get("score"),
                }
                for c in rg.get("chunks", [])
            ],
        }
    if name == "agent:action_agent":
        ac = out.get("action_data") or {}
        return {
            "auto_send_allowed": ac.get("auto_send_allowed", False),
            "proposed_tasks": [
                {"shipment_id": t.get("shipment_id"), "task_type": t.get("task_type"), "priority": t.get("priority")}
                for t in ac.get("proposed_tasks", [])
            ],
            "notification_drafts": [
                {
                    "draft_id": d.get("draft_id"),
                    "shipment_id": d.get("shipment_id"),
                    "approval_status": d.get("approval_status"),
                    "persisted": d.get("persisted"),
                }
                for d in ac.get("notification_drafts", [])
            ],
        }
    if name == "synthesizer":
        return {
            "execution_mode": out.get("execution_mode"),
            "message_chars": len(out.get("final_message", "")),
            "message_preview": out.get("final_message", "")[:400],
        }
    if name == "verifier_grounding":
        return (out.get("structured_data") or {}).get("grounding_report", {})
    return {"completed_agents": out.get("completed_agents", []), "step_count": out.get("step_count")}


def _traced_node(name: str, fn):
    def _wrapped(state: CargoMindState):
        try:
            from backend.app.core.observability import observability

            span_input = {
                "query": state.get("query", "")[:300],
                "intent": state.get("intent"),
                "shipment_ids": state.get("shipment_ids", []),
                "customer_ids": state.get("customer_ids", []),
                "planned_agents": state.get("planned_agents", []),
            }
            with observability.child_span(name, as_type="span", span_input=span_input) as span_ctx:
                out = fn(state)
                span_ctx["output"] = _summarize_node_output(name, out)
                return out
        except Exception:
            return fn(state)

    return _wrapped


def build_cargomind_graph(db: Session, retriever: Optional[KnowledgeRetriever] = None):
    """Build and compile the LangGraph multi-agent workflow with verifier & nested spans."""
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.graph import END, StateGraph

    workflow = StateGraph(CargoMindState)

    workflow.add_node("supervisor", _traced_node("supervisor_plan", classify_and_plan))
    workflow.add_node("shipment_agent", _traced_node("agent:shipment_agent", lambda st: run_shipment_agent(st, db)))
    workflow.add_node("risk_agent", _traced_node("agent:risk_agent", lambda st: run_risk_agent(st, db)))
    workflow.add_node("analytics_agent", _traced_node("agent:analytics_agent", lambda st: run_analytics_agent(st, db)))
    workflow.add_node("rag_agent", _traced_node("agent:rag_agent", lambda st: run_rag_agent(st, retriever)))
    workflow.add_node("action_agent", _traced_node("agent:action_agent", lambda st: run_action_agent(st, db)))
    workflow.add_node("synthesizer", _traced_node("synthesizer", synthesize_response))
    workflow.add_node("verifier", _traced_node("verifier_grounding", verify_grounding))

    workflow.set_entry_point("supervisor")

    route_map = {
        "shipment_agent": "shipment_agent",
        "risk_agent": "risk_agent",
        "analytics_agent": "analytics_agent",
        "rag_agent": "rag_agent",
        "action_agent": "action_agent",
        "synthesizer": "synthesizer",
    }

    workflow.add_conditional_edges("supervisor", route_next_agent, route_map)
    for node_name in ("shipment_agent", "risk_agent", "analytics_agent", "rag_agent", "action_agent"):
        workflow.add_conditional_edges(node_name, route_next_agent, route_map)

    workflow.add_edge("synthesizer", "verifier")
    workflow.add_edge("verifier", END)

    checkpointer = MemorySaver()
    return workflow.compile(checkpointer=checkpointer)


def _execute_fallback_pipeline(state: CargoMindState, db: Session, retriever: Optional[KnowledgeRetriever]) -> CargoMindState:
    """Direct sequential execution matching the exact LangGraph routing if langgraph isn't installed."""
    state.update(classify_and_plan(state))
    for _ in range(state.get("max_steps", 8)):
        nxt = route_next_agent(state)
        if nxt == "synthesizer":
            break
        if nxt == "shipment_agent":
            state.update(run_shipment_agent(state, db))
        elif nxt == "risk_agent":
            state.update(run_risk_agent(state, db))
        elif nxt == "analytics_agent":
            state.update(run_analytics_agent(state, db))
        elif nxt == "rag_agent":
            state.update(run_rag_agent(state, retriever))
        elif nxt == "action_agent":
            state.update(run_action_agent(state, db))
    state.update(synthesize_response(state))
    return state


def run_assistant_query(
    query: str,
    db: Session,
    *,
    conversation_id: Optional[str] = None,
    conversation_history: Optional[list] = None,
    user_id: str = "USR-001",
    user_role: str = "ANALYST",
    retriever: Optional[KnowledgeRetriever] = None,
) -> AgentResponse:
    """Execute a multi-agent query via LangGraph and return a structured AgentResponse."""
    t0 = time.perf_counter()
    conv_id = conversation_id or f"conv-{uuid.uuid4().hex[:10]}"
    req_id = f"req-{uuid.uuid4().hex[:10]}"

    initial_state: CargoMindState = {
        "conversation_id": conv_id,
        "request_id": req_id,
        "user_id": user_id,
        "user_role": user_role,
        "query": query,
        "conversation_history": list(conversation_history or []),
        "step_count": 0,
        "max_steps": 8,
        "citations": [],
        "tool_traces": [],
        "errors": [],
    }

    try:
        graph = build_cargomind_graph(db, retriever=retriever)
        final_state = graph.invoke(initial_state, config={"configurable": {"thread_id": conv_id}})
    except ImportError:
        final_state = _execute_fallback_pipeline(initial_state, db, retriever)

    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    response = AgentResponse(
        conversation_id=conv_id,
        request_id=req_id,
        message=final_state.get("final_message", ""),
        selected_agents=final_state.get("completed_agents", []),
        execution_mode=final_state.get("execution_mode", "deterministic_fallback"),
        citations=[Citation(**c) for c in final_state.get("citations", [])],
        tool_traces=[ToolTrace(**t) for t in final_state.get("tool_traces", [])],
        structured_data=final_state.get("structured_data", {}),
        suggested_followups=final_state.get("suggested_followups", []),
        latency_ms=latency_ms,
        is_synthetic=True,
    )

    conversation_memory.append(conv_id, "user", query, {"user_id": user_id, "role": user_role})
    conversation_memory.append(
        conv_id,
        "assistant",
        response.message,
        {"selected_agents": response.selected_agents, "execution_mode": response.execution_mode},
    )
    return response
