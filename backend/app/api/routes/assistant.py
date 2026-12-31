"""AI Assistant chat, SSE streaming, and PostgreSQL-persisted conversation history."""

import json
import logging
import re
from typing import AsyncGenerator
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from agents.graph.supervisor import classify_and_plan
from agents.graph.workflow import run_assistant_query
from backend.app.core.observability import observability
from backend.app.core.security import AuthenticatedUser, require_permission
from backend.app.schemas import ChatRequest
from database.connection import get_db
from database.repositories import AuditRepository
from database.repositories.conversations import ConversationRepository

logger = logging.getLogger("cargomind.assistant")
router = APIRouter(prefix="/assistant", tags=["AI Assistant"])


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/chat")
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("assistant:chat")),
):
    conv_id = payload.conversation_id or f"conv-{uuid.uuid4().hex[:10]}"
    conv_repo = ConversationRepository(db)
    conv_repo.ensure_conversation(conv_id, user.user_id, payload.message)
    prior_turns = conv_repo.get_messages(conv_id, limit=12)

    conv_repo.add_message(conv_id, "user", payload.message)

    with observability.trace_request(
        "assistant_chat",
        user_id=user.user_id,
        session_id=conv_id,
        trace_input={"message": payload.message, "role": user.role, "history_len": len(prior_turns)},
        metadata={"user_id": user.user_id, "role": user.role},
    ) as trace_ctx:
        response = run_assistant_query(
            query=payload.message,
            db=db,
            conversation_id=conv_id,
            conversation_history=prior_turns,
            user_id=user.user_id,
            user_role=user.role,
        )
        trace_ctx["output"] = {
            "message": response.message[:1000],
            "execution_mode": response.execution_mode,
        }
        trace_ctx["metadata"].update({
            "conversation_id": conv_id,
            "selected_agents": response.selected_agents,
            "execution_mode": response.execution_mode,
            "citations": sorted({c.document_id for c in response.citations}),
            "latency_ms": response.latency_ms,
        })

    conv_repo.add_message(
        conv_id,
        "assistant",
        response.message,
        selected_agents=response.selected_agents,
        citations=[c.model_dump(mode="json") for c in response.citations],
        execution_mode=response.execution_mode,
        trace_id=trace_ctx["trace_id"],
        latency_ms=response.latency_ms,
    )
    logger.info(
        "assistant_chat_completed conv=%s mode=%s agents=%s latency_ms=%s trace_id=%s",
        conv_id,
        response.execution_mode,
        response.selected_agents,
        response.latency_ms,
        trace_ctx["trace_id"],
    )
    AuditRepository(db).record(
        user_id=user.user_id,
        action="ASSISTANT_QUERY",
        resource_id=conv_id,
        details=f"Agents={response.selected_agents}, mode={response.execution_mode}, latency={response.latency_ms}ms, trace={trace_ctx['trace_id']}.",
    )
    return response.model_dump(mode="json")


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("assistant:chat")),
):
    """Stream assistant progress, answer tokens, and final metadata via SSE (persisted in PostgreSQL)."""
    conv_id = payload.conversation_id or f"conv-{uuid.uuid4().hex[:10]}"
    conv_repo = ConversationRepository(db)
    conv_repo.ensure_conversation(conv_id, user.user_id, payload.message)
    prior_turns = conv_repo.get_messages(conv_id, limit=12)
    conv_repo.add_message(conv_id, "user", payload.message)

    async def _generator() -> AsyncGenerator[str, None]:
        import asyncio

        plan = classify_and_plan({
            "query": payload.message,
            "conversation_history": prior_turns,
            "step_count": 0,
        })
        planned = plan.get("planned_agents", [])
        yield _sse_event(
            "status",
            {
                "stage": "routing",
                "message": f"Routing to {', '.join(planned) or 'specialist agents'}…",
                "planned_agents": planned,
                "conversation_id": conv_id,
            },
        )
        await asyncio.sleep(0.02)

        with observability.trace_request(
            "assistant_chat_stream",
            user_id=user.user_id,
            session_id=conv_id,
            trace_input={"message": payload.message, "role": user.role, "history_len": len(prior_turns)},
            metadata={"user_id": user.user_id, "role": user.role, "planned_agents": planned},
        ) as trace_ctx:
            response = await asyncio.to_thread(
                run_assistant_query,
                query=payload.message,
                db=db,
                conversation_id=conv_id,
                conversation_history=prior_turns,
                user_id=user.user_id,
                user_role=user.role,
            )
            trace_ctx["output"] = {
                "message": response.message[:1000],
                "execution_mode": response.execution_mode,
            }
            trace_ctx["metadata"].update({
                "conversation_id": conv_id,
                "selected_agents": response.selected_agents,
                "execution_mode": response.execution_mode,
                "citations": sorted({c.document_id for c in response.citations}),
                "latency_ms": response.latency_ms,
            })

        conv_repo.add_message(
            conv_id,
            "assistant",
            response.message,
            selected_agents=response.selected_agents,
            citations=[c.model_dump(mode="json") for c in response.citations],
            execution_mode=response.execution_mode,
            trace_id=trace_ctx["trace_id"],
            latency_ms=response.latency_ms,
        )
        logger.info(
            "assistant_stream_completed conv=%s mode=%s agents=%s latency_ms=%s trace_id=%s",
            conv_id,
            response.execution_mode,
            response.selected_agents,
            response.latency_ms,
            trace_ctx["trace_id"],
        )
        AuditRepository(db).record(
            user_id=user.user_id,
            action="ASSISTANT_QUERY",
            resource_id=conv_id,
            details=f"SSE Agents={response.selected_agents}, mode={response.execution_mode}, latency={response.latency_ms}ms, trace={trace_ctx['trace_id']}.",
        )

        yield _sse_event(
            "status",
            {
                "stage": "synthesizing",
                "message": f"Synthesizing verified evidence via {response.execution_mode}…",
                "selected_agents": response.selected_agents,
            },
        )

        tokens = re.findall(r"\S+\s*|\n+", response.message)
        chunk_size = 3
        for i in range(0, len(tokens), chunk_size):
            piece = "".join(tokens[i : i + chunk_size])
            yield _sse_event("token", {"text": piece})
            await asyncio.sleep(0.012)

        yield _sse_event("done", response.model_dump(mode="json"))

    return StreamingResponse(
        _generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations")
def list_conversations(
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("assistant:chat")),
):
    return {"conversations": ConversationRepository(db).list_conversations(user.user_id)}


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("assistant:chat")),
):
    return {
        "conversation_id": conversation_id,
        "messages": ConversationRepository(db).get_messages(conversation_id),
    }


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("assistant:chat")),
):
    deleted = ConversationRepository(db).delete_conversation(conversation_id, user.user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True, "conversation_id": conversation_id}
