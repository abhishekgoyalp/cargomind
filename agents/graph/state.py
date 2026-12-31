"""Typed LangGraph shared state for CargoMind multi-agent execution."""

from typing import Any, Dict, List, Optional, TypedDict


class CargoMindState(TypedDict, total=False):
    conversation_id: str
    request_id: str
    user_id: str
    user_role: str
    query: str
    conversation_history: List[Dict[str, str]]
    intent: str
    shipment_ids: List[str]
    customer_ids: List[str]
    planned_agents: List[str]
    completed_agents: List[str]
    execution_mode: str  # "llm" or "deterministic_fallback"
    step_count: int
    max_steps: int

    # Specialist outputs
    shipment_data: Dict[str, Any]
    risk_data: Dict[str, Any]
    analytics_data: Dict[str, Any]
    rag_data: Dict[str, Any]
    action_data: Dict[str, Any]

    # Observability & citations
    citations: List[Dict[str, Any]]
    tool_traces: List[Dict[str, Any]]
    errors: List[str]

    # Final output
    final_message: str
    structured_data: Dict[str, Any]
    suggested_followups: List[str]
