"""Shared Pydantic DTOs used across backend, agents, RAG, and evaluation."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RiskFactor(BaseModel):
    rule: str
    points: int
    triggered: bool
    evidence: str


class RiskAssessment(BaseModel):
    shipment_id: str
    raw_risk_score: int
    display_score: int = Field(description="Capped at 100 for UI display")
    risk_category: str
    is_heuristic: bool = True
    disclaimer: str
    triggered_factors: List[RiskFactor]
    evidence_summary: str
    recommended_actions: List[str]
    evaluation_timestamp: datetime


class Citation(BaseModel):
    document_id: str
    title: str
    category: Optional[str] = None
    version: Optional[str] = None
    source_type: Optional[str] = None
    section: Optional[str] = None
    page: Optional[int] = None
    score: Optional[float] = None
    excerpt: str
    is_synthetic: bool = True


class ToolTrace(BaseModel):
    tool_name: str
    agent: str
    status: str
    duration_ms: float
    summary: str


class AgentResponse(BaseModel):
    conversation_id: str
    request_id: str
    message: str
    selected_agents: List[str] = Field(default_factory=list)
    execution_mode: str = Field(
        default="deterministic_fallback",
        description="'llm' when powered by live OpenAI model, 'deterministic_fallback' otherwise.",
    )
    citations: List[Citation] = Field(default_factory=list)
    tool_traces: List[ToolTrace] = Field(default_factory=list)
    structured_data: Dict[str, Any] = Field(default_factory=dict)
    suggested_followups: List[str] = Field(default_factory=list)
    latency_ms: float = 0.0
    is_synthetic: bool = True
