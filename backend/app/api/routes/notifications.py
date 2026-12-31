"""Notification drafts and HITL approval/rejection endpoints (strictly draft-only)."""

from datetime import datetime, timezone
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.security import AuthenticatedUser, require_permission
from backend.app.schemas import ApprovalDecisionRequest, NotificationDraftCreateRequest
from database.connection import get_db
from database.repositories import AuditRepository, NotificationRepository, ShipmentRepository
from database.schema.models import NotificationDraft

router = APIRouter(prefix="/notifications", tags=["Notifications & Approvals"])


@router.get("")
def list_notifications(
    approval_status: Optional[str] = Query(default=None),
    shipment_id: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("notifications:read")),
):
    items, total = NotificationRepository(db).list_drafts(
        approval_status=approval_status, shipment_id=shipment_id, page=page, page_size=page_size
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "draft_id": d.draft_id,
                "shipment_id": d.shipment_id,
                "customer_name": d.shipment.customer.customer_name,
                "service_tier": d.shipment.customer.service_tier,
                "channel": d.channel,
                "recipient": d.recipient,
                "subject": d.subject,
                "body": d.body,
                "approval_status": d.approval_status,
                "created_at": d.created_at.isoformat(),
                "approved_by": d.approved_by,
                "is_synthetic": d.is_synthetic,
                "delivery_note": "DRAFT-ONLY: Never sent automatically.",
            }
            for d in items
        ],
    }


@router.post("/drafts", status_code=201)
def create_draft(
    payload: NotificationDraftCreateRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("notifications:draft")),
):
    shipment = ShipmentRepository(db).get_by_id(payload.shipment_id)
    if not shipment:
        raise HTTPException(status_code=404, detail=f"Shipment '{payload.shipment_id}' not found.")

    draft = NotificationDraft(
        draft_id=f"DRF-{uuid.uuid4().hex[:8].upper()}",
        shipment_id=shipment.shipment_id,
        channel=payload.channel.upper(),
        recipient=shipment.customer.contact_email,  # Always enforce authoritative customer email
        subject=payload.subject,
        body=payload.body,
        approval_status="PENDING_APPROVAL",
        created_at=datetime.now(timezone.utc),
        approved_by=None,
        is_synthetic=True,
    )
    created = NotificationRepository(db).create(draft)
    AuditRepository(db).record(
        user_id=user.user_id,
        action="CREATE_NOTIFICATION_DRAFT",
        resource_id=created.draft_id,
        details=f"Created PENDING_APPROVAL {created.channel} draft for {created.shipment_id}.",
    )
    return {
        "draft_id": created.draft_id,
        "shipment_id": created.shipment_id,
        "recipient": created.recipient,
        "approval_status": created.approval_status,
        "delivery_note": "Draft created only; requires MANAGER/ADMIN approval.",
    }


@router.post("/{draft_id}/approve")
def approve_draft(
    draft_id: str,
    payload: ApprovalDecisionRequest = ApprovalDecisionRequest(),
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("notifications:approve")),
):
    draft = NotificationRepository(db).get_by_id(draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail=f"Draft '{draft_id}' not found.")
    if draft.approval_status != "PENDING_APPROVAL":
        raise HTTPException(status_code=409, detail=f"Draft is already {draft.approval_status}.")

    draft.approval_status = "APPROVED"
    draft.approved_by = user.user_id
    db.commit()
    db.refresh(draft)
    AuditRepository(db).record(
        user_id=user.user_id,
        action="APPROVE_NOTIFICATION",
        resource_id=draft.draft_id,
        details=f"Approved draft {draft.draft_id} for {draft.shipment_id}. {payload.comment or ''}".strip(),
    )
    return {
        "draft_id": draft.draft_id,
        "approval_status": draft.approval_status,
        "approved_by": draft.approved_by,
        "delivery_note": "Prototype approval recorded. No external email/SMS was transmitted.",
    }


@router.post("/{draft_id}/reject")
def reject_draft(
    draft_id: str,
    payload: ApprovalDecisionRequest = ApprovalDecisionRequest(),
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("notifications:reject")),
):
    draft = NotificationRepository(db).get_by_id(draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail=f"Draft '{draft_id}' not found.")
    if draft.approval_status != "PENDING_APPROVAL":
        raise HTTPException(status_code=409, detail=f"Draft is already {draft.approval_status}.")

    draft.approval_status = "REJECTED"
    draft.approved_by = user.user_id
    db.commit()
    db.refresh(draft)
    AuditRepository(db).record(
        user_id=user.user_id,
        action="REJECT_NOTIFICATION",
        resource_id=draft.draft_id,
        details=f"Rejected draft {draft.draft_id} for {draft.shipment_id}. {payload.comment or ''}".strip(),
    )
    return {
        "draft_id": draft.draft_id,
        "approval_status": draft.approval_status,
        "approved_by": draft.approved_by,
    }
