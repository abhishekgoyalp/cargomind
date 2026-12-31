"""Exact SQLAlchemy 2.x ORM models matching dataset/CargoMind_Sample_Dataset/database/schema.sql."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    CHAR,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.connection import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('ANALYST', 'MANAGER', 'ADMIN', 'AUDITOR')", name="ck_users_role"),
    )

    user_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    assigned_tasks: Mapped[List["OperationalTask"]] = relationship(
        back_populates="assignee", foreign_keys="OperationalTask.assigned_to"
    )
    approved_drafts: Mapped[List["NotificationDraft"]] = relationship(
        back_populates="approver", foreign_keys="NotificationDraft.approved_by"
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship(back_populates="user")


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint("service_tier IN ('STANDARD', 'PRIORITY', 'CRITICAL')", name="ck_customers_tier"),
        CheckConstraint("default_sla_days > 0", name="ck_customers_sla_positive"),
    )

    customer_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    industry: Mapped[str] = mapped_column(String(100), nullable=False)
    contact_email: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(CHAR(2), nullable=False)
    service_tier: Mapped[str] = mapped_column(String(20), nullable=False)
    default_sla_days: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    shipments: Mapped[List["Shipment"]] = relationship(back_populates="customer")


class Shipment(Base):
    __tablename__ = "shipments"
    __table_args__ = (
        CheckConstraint("transport_mode IN ('AIR', 'OCEAN', 'ROAD', 'RAIL')", name="ck_shipments_mode"),
        CheckConstraint("weight_kg > 0", name="ck_shipments_weight"),
        CheckConstraint("declared_value_usd >= 0", name="ck_shipments_value"),
        CheckConstraint(
            "status IN ('BOOKED', 'IN_TRANSIT', 'DELIVERED', 'CUSTOMS_HOLD', 'DELAYED', 'EXCEPTION')",
            name="ck_shipments_status",
        ),
        CheckConstraint("priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')", name="ck_shipments_priority"),
        CheckConstraint(
            "(status = 'DELIVERED' AND actual_delivery_at IS NOT NULL) "
            "OR (status <> 'DELIVERED' AND actual_delivery_at IS NULL)",
            name="chk_delivery_ts_consistency",
        ),
    )

    shipment_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    customer_id: Mapped[str] = mapped_column(String(20), ForeignKey("customers.customer_id"), nullable=False)
    origin_city: Mapped[str] = mapped_column(String(100), nullable=False)
    origin_country: Mapped[str] = mapped_column(CHAR(2), nullable=False)
    destination_city: Mapped[str] = mapped_column(String(100), nullable=False)
    destination_country: Mapped[str] = mapped_column(CHAR(2), nullable=False)
    transport_mode: Mapped[str] = mapped_column(String(10), nullable=False)
    product_category: Mapped[str] = mapped_column(String(100), nullable=False)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    declared_value_usd: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    promised_delivery_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    current_eta: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actual_delivery_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    carrier: Mapped[str] = mapped_column(String(120), nullable=False)
    tracking_reference: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    customer: Mapped["Customer"] = relationship(back_populates="shipments")
    events: Mapped[List["ShipmentEvent"]] = relationship(
        back_populates="shipment",
        cascade="all, delete-orphan",
        order_by="ShipmentEvent.event_time.asc()",
    )
    tasks: Mapped[List["OperationalTask"]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan"
    )
    notification_drafts: Mapped[List["NotificationDraft"]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan"
    )


class ShipmentEvent(Base):
    __tablename__ = "shipment_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ("
            "'BOOKING_CONFIRMED', 'PICKED_UP', 'DEPARTED_ORIGIN', 'IN_TRANSIT', "
            "'ARRIVED_HUB', 'CUSTOMS_CLEARANCE', 'OUT_FOR_DELIVERY', 'DELIVERED', "
            "'CUSTOMS_HOLD', 'DELAY_REPORTED', 'PORT_CONGESTION', 'WEATHER_DELAY', "
            "'DELIVERY_EXCEPTION', 'DOCUMENTATION_REQUIRED')",
            name="ck_events_type",
        ),
        CheckConstraint(
            "source IN ('CARRIER_EDI', 'PORT_SYSTEM', 'CUSTOMS_BROKER', "
            "'TMS_MANUAL', 'IOT_TELEMETRY', 'WAREHOUSE_WMS')",
            name="ck_events_source",
        ),
    )

    event_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    shipment_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("shipments.shipment_id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    location_city: Mapped[str] = mapped_column(String(100), nullable=False)
    location_country: Mapped[str] = mapped_column(CHAR(2), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    shipment: Mapped["Shipment"] = relationship(back_populates="events")


class OperationalTask(Base):
    __tablename__ = "operational_tasks"
    __table_args__ = (
        CheckConstraint(
            "task_type IN ('CONTACT_CARRIER', 'REQUEST_CUSTOMS_UPDATE', 'NOTIFY_CUSTOMER', "
            "'REVIEW_ETA', 'INVESTIGATE_EXCEPTION', 'ESCALATE_SLA_BREACH')",
            name="ck_tasks_type",
        ),
        CheckConstraint("priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')", name="ck_tasks_priority"),
        CheckConstraint(
            "task_status IN ('OPEN', 'IN_PROGRESS', 'WAITING_EXTERNAL', 'COMPLETED', 'CANCELLED')",
            name="ck_tasks_status",
        ),
        CheckConstraint("due_at >= created_at", name="ck_tasks_due_after_created"),
    )

    task_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    shipment_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("shipments.shipment_id", ondelete="CASCADE"), nullable=False
    )
    task_type: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    task_status: Mapped[str] = mapped_column(String(25), nullable=False)
    assigned_to: Mapped[str] = mapped_column(String(64), ForeignKey("users.username"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    shipment: Mapped["Shipment"] = relationship(back_populates="tasks")
    assignee: Mapped["User"] = relationship(back_populates="assigned_tasks", foreign_keys=[assigned_to])


class NotificationDraft(Base):
    __tablename__ = "notification_drafts"
    __table_args__ = (
        CheckConstraint("channel IN ('EMAIL', 'PORTAL_MESSAGE', 'SMS_ALERT')", name="ck_drafts_channel"),
        CheckConstraint(
            "approval_status IN ('PENDING_APPROVAL', 'APPROVED', 'REJECTED')",
            name="ck_drafts_approval_status",
        ),
        CheckConstraint(
            "(approval_status = 'PENDING_APPROVAL' AND approved_by IS NULL) "
            "OR (approval_status IN ('APPROVED', 'REJECTED') AND approved_by IS NOT NULL)",
            name="chk_approval_actor",
        ),
    )

    draft_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    shipment_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("shipments.shipment_id", ondelete="CASCADE"), nullable=False
    )
    channel: Mapped[str] = mapped_column(String(30), nullable=False)
    recipient: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    approval_status: Mapped[str] = mapped_column(String(25), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    approved_by: Mapped[Optional[str]] = mapped_column(String(20), ForeignKey("users.user_id"), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    shipment: Mapped["Shipment"] = relationship(back_populates="notification_drafts")
    approver: Mapped[Optional["User"]] = relationship(
        back_populates="approved_drafts", foreign_keys=[approved_by]
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    audit_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(20), ForeignKey("users.user_id"), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)

    user: Mapped["User"] = relationship(back_populates="audit_logs")


class EvaluationQuestion(Base):
    __tablename__ = "evaluation_questions"
    __table_args__ = (
        CheckConstraint("difficulty IN ('EASY', 'MEDIUM', 'HARD')", name="ck_eval_difficulty"),
    )

    question_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    expected_behavior: Mapped[str] = mapped_column(Text, nullable=False)
    expected_data_source: Mapped[str] = mapped_column(String(120), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(15), nullable=False)


# ---------------------------------------------------------------------------
# Application state tables (persistent conversation history; separate from
# the 8 read-only/seeded synthetic dataset tables above)
# ---------------------------------------------------------------------------

class Conversation(Base):
    __tablename__ = "conversations"

    conversation_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(20), ForeignKey("users.user_id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    messages: Mapped[List["ConversationMessage"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ConversationMessage.created_at.asc()",
    )


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    message_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("conversations.conversation_id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    selected_agents_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    citations_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    execution_mode: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    trace_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    latency_ms: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class AuthCredential(Base):
    """Real bcrypt-hashed authentication credentials (separate from users.csv metadata)."""

    __tablename__ = "auth_credentials"

    user_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
