"""Repository classes for clean data access separation."""

from datetime import datetime, timezone
from typing import List, Optional, Tuple
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from database.schema.models import (
    AuditLog,
    Customer,
    EvaluationQuestion,
    NotificationDraft,
    OperationalTask,
    Shipment,
    ShipmentEvent,
    User,
)


class ShipmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, shipment_id: str) -> Optional[Shipment]:
        return self.db.get(Shipment, shipment_id.strip().upper())

    def get_events(self, shipment_id: str) -> List[ShipmentEvent]:
        stmt = (
            select(ShipmentEvent)
            .where(ShipmentEvent.shipment_id == shipment_id.strip().upper())
            .order_by(ShipmentEvent.event_time.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_latest_event(self, shipment_id: str) -> Optional[ShipmentEvent]:
        stmt = (
            select(ShipmentEvent)
            .where(ShipmentEvent.shipment_id == shipment_id.strip().upper())
            .order_by(ShipmentEvent.event_time.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def search(
        self,
        *,
        query: Optional[str] = None,
        status: Optional[str] = None,
        carrier: Optional[str] = None,
        priority: Optional[str] = None,
        transport_mode: Optional[str] = None,
        customer_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> Tuple[List[Shipment], int]:
        stmt = select(Shipment).join(Customer, Shipment.customer_id == Customer.customer_id)
        if query:
            like = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Shipment.shipment_id.ilike(like),
                    Shipment.tracking_reference.ilike(like),
                    Shipment.carrier.ilike(like),
                    Shipment.origin_city.ilike(like),
                    Shipment.destination_city.ilike(like),
                    Customer.customer_name.ilike(like),
                )
            )
        if status:
            stmt = stmt.where(Shipment.status == status.upper())
        if carrier:
            stmt = stmt.where(Shipment.carrier == carrier)
        if priority:
            stmt = stmt.where(Shipment.priority == priority.upper())
        if transport_mode:
            stmt = stmt.where(Shipment.transport_mode == transport_mode.upper())
        if customer_id:
            stmt = stmt.where(Shipment.customer_id == customer_id.upper())

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        offset = max(page - 1, 0) * page_size
        items = list(
            self.db.scalars(stmt.order_by(Shipment.promised_delivery_at.asc()).offset(offset).limit(page_size)).all()
        )
        return items, int(total)


class CustomerRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, customer_id: str) -> Optional[Customer]:
        return self.db.get(Customer, customer_id.strip().upper())

    def search_by_name(self, name: str) -> List[Customer]:
        stmt = select(Customer).where(Customer.customer_name.ilike(f"%{name.strip()}%"))
        return list(self.db.scalars(stmt).all())


class TaskRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, task_id: str) -> Optional[OperationalTask]:
        return self.db.get(OperationalTask, task_id)

    def list_tasks(
        self,
        *,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        shipment_id: Optional[str] = None,
        assigned_to: Optional[str] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> Tuple[List[OperationalTask], int]:
        stmt = select(OperationalTask)
        if status:
            stmt = stmt.where(OperationalTask.task_status == status.upper())
        if priority:
            stmt = stmt.where(OperationalTask.priority == priority.upper())
        if shipment_id:
            stmt = stmt.where(OperationalTask.shipment_id == shipment_id.upper())
        if assigned_to:
            stmt = stmt.where(OperationalTask.assigned_to == assigned_to)

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        offset = max(page - 1, 0) * page_size
        items = list(
            self.db.scalars(stmt.order_by(OperationalTask.due_at.asc()).offset(offset).limit(page_size)).all()
        )
        return items, int(total)

    def create(self, task: OperationalTask) -> OperationalTask:
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, draft_id: str) -> Optional[NotificationDraft]:
        return self.db.get(NotificationDraft, draft_id)

    def list_drafts(
        self,
        *,
        approval_status: Optional[str] = None,
        shipment_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> Tuple[List[NotificationDraft], int]:
        stmt = select(NotificationDraft)
        if approval_status:
            stmt = stmt.where(NotificationDraft.approval_status == approval_status.upper())
        if shipment_id:
            stmt = stmt.where(NotificationDraft.shipment_id == shipment_id.upper())

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        offset = max(page - 1, 0) * page_size
        items = list(
            self.db.scalars(stmt.order_by(NotificationDraft.created_at.desc()).offset(offset).limit(page_size)).all()
        )
        return items, int(total)

    def create(self, draft: NotificationDraft) -> NotificationDraft:
        self.db.add(draft)
        self.db.commit()
        self.db.refresh(draft)
        return draft


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: str) -> Optional[User]:
        return self.db.get(User, user_id)

    def get_by_username(self, username: str) -> Optional[User]:
        return self.db.scalar(select(User).where(User.username == username))

    def list_all(self) -> List[User]:
        return list(self.db.scalars(select(User).order_by(User.user_id.asc())).all())


class AuditRepository:
    def __init__(self, db: Session):
        self.db = db

    def record(self, user_id: str, action: str, resource_id: str, details: str) -> AuditLog:
        audit_id = f"AUD-{uuid.uuid4().hex[:10].upper()}"
        entry = AuditLog(
            audit_id=audit_id,
            user_id=user_id,
            action=action,
            resource_id=resource_id,
            created_at=datetime.now(timezone.utc),
            details=details,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def list_logs(
        self,
        *,
        action: Optional[str] = None,
        user_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[AuditLog]:
        stmt = select(AuditLog)
        if action:
            stmt = stmt.where(AuditLog.action == action.upper())
        if user_id:
            stmt = stmt.where(AuditLog.user_id == user_id)
        return list(self.db.scalars(stmt.order_by(AuditLog.created_at.desc()).limit(limit)).all())


class EvaluationRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_questions(self, category: Optional[str] = None) -> List[EvaluationQuestion]:
        stmt = select(EvaluationQuestion)
        if category:
            stmt = stmt.where(EvaluationQuestion.category == category.upper())
        return list(self.db.scalars(stmt.order_by(EvaluationQuestion.question_id.asc())).all())
