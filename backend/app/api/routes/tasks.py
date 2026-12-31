"""Operational tasks CRUD endpoints with RBAC and audit logging."""

from datetime import datetime, timedelta, timezone
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.security import AuthenticatedUser, require_permission
from backend.app.schemas import TaskCreateRequest, TaskUpdateRequest
from database.connection import get_db
from database.repositories import AuditRepository, ShipmentRepository, TaskRepository
from database.schema.models import OperationalTask

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("")
def list_tasks(
    status: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    shipment_id: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("tasks:read")),
):
    items, total = TaskRepository(db).list_tasks(
        status=status, priority=priority, shipment_id=shipment_id, page=page, page_size=page_size
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "task_id": t.task_id,
                "shipment_id": t.shipment_id,
                "task_type": t.task_type,
                "title": t.title,
                "description": t.description,
                "priority": t.priority,
                "task_status": t.task_status,
                "assigned_to": t.assigned_to,
                "created_at": t.created_at.isoformat(),
                "due_at": t.due_at.isoformat(),
                "is_synthetic": t.is_synthetic,
            }
            for t in items
        ],
    }


@router.post("", status_code=201)
def create_task(
    payload: TaskCreateRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("tasks:create")),
):
    if not ShipmentRepository(db).get_by_id(payload.shipment_id):
        raise HTTPException(status_code=404, detail=f"Shipment '{payload.shipment_id}' not found.")

    now = datetime.now(timezone.utc)
    due = payload.due_at or (now + timedelta(hours=24))
    task = OperationalTask(
        task_id=f"TSK-{uuid.uuid4().hex[:8].upper()}",
        shipment_id=payload.shipment_id.upper(),
        task_type=payload.task_type.upper(),
        title=payload.title,
        description=payload.description,
        priority=payload.priority.upper(),
        task_status="OPEN",
        assigned_to=payload.assigned_to,
        created_at=now,
        due_at=due,
        is_synthetic=True,
    )
    created = TaskRepository(db).create(task)
    AuditRepository(db).record(
        user_id=user.user_id,
        action="CREATE_TASK",
        resource_id=created.task_id,
        details=f"Created {created.task_type} task for {created.shipment_id} ({created.priority}).",
    )
    return {
        "task_id": created.task_id,
        "shipment_id": created.shipment_id,
        "task_status": created.task_status,
        "priority": created.priority,
        "title": created.title,
    }


@router.patch("/{task_id}")
def update_task(
    task_id: str,
    payload: TaskUpdateRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("tasks:update")),
):
    repo = TaskRepository(db)
    task = repo.get_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
    if payload.task_status:
        task.task_status = payload.task_status.upper()
    if payload.priority:
        task.priority = payload.priority.upper()
    if payload.assigned_to:
        task.assigned_to = payload.assigned_to
    db.commit()
    db.refresh(task)
    AuditRepository(db).record(
        user_id=user.user_id,
        action="UPDATE_TASK",
        resource_id=task.task_id,
        details=f"Updated task status={task.task_status}, priority={task.priority}.",
    )
    return {
        "task_id": task.task_id,
        "task_status": task.task_status,
        "priority": task.priority,
        "assigned_to": task.assigned_to,
    }
