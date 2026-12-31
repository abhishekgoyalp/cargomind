"""Pydantic request and response schemas for CargoMind REST API."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class UserSummary(BaseModel):
    user_id: str
    username: str
    email: str
    role: str
    is_active: bool


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary
    permissions: List[str] = Field(default_factory=list)


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(..., pattern="^(ANALYST|MANAGER|ADMIN|AUDITOR)$")


class UserUpdateRequest(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(ANALYST|MANAGER|ADMIN|AUDITOR)$")
    is_active: Optional[bool] = None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = None


class TaskCreateRequest(BaseModel):
    shipment_id: str
    task_type: str
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=3)
    priority: str = "HIGH"
    assigned_to: str = "elena.rossi"
    due_at: Optional[datetime] = None


class TaskUpdateRequest(BaseModel):
    task_status: Optional[str] = None
    priority: Optional[str] = None
    assigned_to: Optional[str] = None


class NotificationDraftCreateRequest(BaseModel):
    shipment_id: str
    channel: str = "EMAIL"
    subject: str = Field(..., min_length=3, max_length=255)
    body: str = Field(..., min_length=10)


class ApprovalDecisionRequest(BaseModel):
    comment: Optional[str] = None


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    category: Optional[str] = None
    document_id: Optional[str] = None
    source_type: Optional[str] = None
    access_level: Optional[str] = None
