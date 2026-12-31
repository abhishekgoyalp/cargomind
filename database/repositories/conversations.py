"""Persistent PostgreSQL repository for multi-turn conversation history."""

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.schema.models import Conversation, ConversationMessage


class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def ensure_conversation(self, conversation_id: str, user_id: str, first_message: str) -> Conversation:
        conv = self.db.get(Conversation, conversation_id)
        now = datetime.now(timezone.utc)
        if conv is None:
            title = (first_message.strip()[:80] + ("…" if len(first_message.strip()) > 80 else "")) or "New Conversation"
            conv = Conversation(
                conversation_id=conversation_id,
                user_id=user_id,
                title=title,
                created_at=now,
                updated_at=now,
            )
            self.db.add(conv)
            self.db.commit()
            self.db.refresh(conv)
        else:
            conv.updated_at = now
            self.db.commit()
        return conv

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        *,
        selected_agents: Optional[List[str]] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
        execution_mode: Optional[str] = None,
        trace_id: Optional[str] = None,
        latency_ms: Optional[float] = None,
    ) -> ConversationMessage:
        now = datetime.now(timezone.utc)
        msg = ConversationMessage(
            message_id=f"MSG-{uuid.uuid4().hex[:12].upper()}",
            conversation_id=conversation_id,
            role=role,
            content=content,
            selected_agents_json=json.dumps(selected_agents) if selected_agents is not None else None,
            citations_json=json.dumps(citations) if citations is not None else None,
            execution_mode=execution_mode,
            trace_id=trace_id,
            latency_ms=latency_ms,
            created_at=now,
        )
        self.db.add(msg)
        conv = self.db.get(Conversation, conversation_id)
        if conv:
            conv.updated_at = now
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def list_conversations(self, user_id: str, limit: int = 30) -> List[Dict[str, Any]]:
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
        )
        rows = self.db.scalars(stmt).all()
        return [
            {
                "conversation_id": c.conversation_id,
                "user_id": c.user_id,
                "title": c.title,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
                "message_count": len(c.messages),
            }
            for c in rows
        ]

    def get_messages(self, conversation_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        stmt = (
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.created_at.asc())
            .limit(limit)
        )
        rows = self.db.scalars(stmt).all()
        return [
            {
                "message_id": m.message_id,
                "role": m.role,
                "content": m.content,
                "selected_agents": json.loads(m.selected_agents_json) if m.selected_agents_json else [],
                "citations": json.loads(m.citations_json) if m.citations_json else [],
                "execution_mode": m.execution_mode,
                "trace_id": m.trace_id,
                "latency_ms": float(m.latency_ms) if m.latency_ms is not None else None,
                "created_at": m.created_at.isoformat(),
            }
            for m in rows
        ]

    def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        conv = self.db.get(Conversation, conversation_id)
        if conv is None or conv.user_id != user_id:
            return False
        self.db.delete(conv)
        self.db.commit()
        return True
