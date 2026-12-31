"""Database initialization, dataset loading, and integrity verification script.

Usage:
    python -m database.init_db --reset --seed --verify
"""

import argparse
import csv
from decimal import Decimal
import os
from pathlib import Path
from typing import Dict

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from database.connection import Base, configure_database, get_engine, session_scope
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
from shared.constants import EXPECTED_TABLE_COUNTS
from shared.utilities import parse_iso_utc


def _dataset_dir() -> Path:
    configured = os.getenv("DATASET_DIR", "dataset/CargoMind_Sample_Dataset")
    return Path(configured)


def _to_bool(value: str) -> bool:
    return value.strip().lower() in ("true", "1", "yes", "t")


def init_schema_sqlite_or_orm() -> None:
    engine = get_engine()
    Base.metadata.create_all(bind=engine)


def init_postgres_from_sql(dataset_dir: Path) -> None:
    """Execute the authoritative schema.sql, seed_data.sql, and indexes.sql on PostgreSQL."""
    sql_dir = dataset_dir / "database"
    engine = get_engine()
    with engine.begin() as conn:
        for fname in ("schema.sql", "seed_data.sql", "indexes.sql"):
            path = sql_dir / fname
            if not path.exists():
                raise FileNotFoundError(f"Required SQL file not found: {path}")
            sql_text = path.read_text(encoding="utf-8")
            conn.execute(text(sql_text))


def seed_from_csv(dataset_dir: Path, db: Session) -> Dict[str, int]:
    """Load all 8 authoritative CSV files in FK-safe order (ideal for SQLite & ORM seeding)."""
    data_dir = dataset_dir / "data"
    counts: Dict[str, int] = {}

    def _rows(name: str):
        with (data_dir / name).open("r", encoding="utf-8-sig", newline="") as f:
            yield from csv.DictReader(f)

    # 1. users
    users = [
        User(
            user_id=r["user_id"],
            username=r["username"],
            email=r["email"],
            role=r["role"],
            is_active=_to_bool(r["is_active"]),
        )
        for r in _rows("users.csv")
    ]
    db.add_all(users)
    counts["users"] = len(users)

    # 2. customers
    customers = [
        Customer(
            customer_id=r["customer_id"],
            customer_name=r["customer_name"],
            industry=r["industry"],
            contact_email=r["contact_email"],
            city=r["city"],
            country=r["country"],
            service_tier=r["service_tier"],
            default_sla_days=int(r["default_sla_days"]),
            is_active=_to_bool(r["is_active"]),
            is_synthetic=_to_bool(r["is_synthetic"]),
        )
        for r in _rows("customers.csv")
    ]
    db.add_all(customers)
    counts["customers"] = len(customers)

    # 3. shipments
    shipments = [
        Shipment(
            shipment_id=r["shipment_id"],
            customer_id=r["customer_id"],
            origin_city=r["origin_city"],
            origin_country=r["origin_country"],
            destination_city=r["destination_city"],
            destination_country=r["destination_country"],
            transport_mode=r["transport_mode"],
            product_category=r["product_category"],
            weight_kg=Decimal(r["weight_kg"]),
            declared_value_usd=Decimal(r["declared_value_usd"]),
            created_at=parse_iso_utc(r["created_at"]),
            promised_delivery_at=parse_iso_utc(r["promised_delivery_at"]),
            current_eta=parse_iso_utc(r["current_eta"]),
            actual_delivery_at=parse_iso_utc(r["actual_delivery_at"]),
            status=r["status"],
            priority=r["priority"],
            carrier=r["carrier"],
            tracking_reference=r["tracking_reference"],
            is_synthetic=_to_bool(r["is_synthetic"]),
        )
        for r in _rows("shipments.csv")
    ]
    db.add_all(shipments)
    counts["shipments"] = len(shipments)
    db.flush()

    # 4. shipment_events
    events = [
        ShipmentEvent(
            event_id=r["event_id"],
            shipment_id=r["shipment_id"],
            event_type=r["event_type"],
            event_time=parse_iso_utc(r["event_time"]),
            location_city=r["location_city"],
            location_country=r["location_country"],
            description=r["description"],
            source=r["source"],
            is_synthetic=_to_bool(r["is_synthetic"]),
        )
        for r in _rows("shipment_events.csv")
    ]
    db.add_all(events)
    counts["shipment_events"] = len(events)

    # 5. operational_tasks
    tasks = [
        OperationalTask(
            task_id=r["task_id"],
            shipment_id=r["shipment_id"],
            task_type=r["task_type"],
            title=r["title"],
            description=r["description"],
            priority=r["priority"],
            task_status=r["task_status"],
            assigned_to=r["assigned_to"],
            created_at=parse_iso_utc(r["created_at"]),
            due_at=parse_iso_utc(r["due_at"]),
            is_synthetic=_to_bool(r["is_synthetic"]),
        )
        for r in _rows("operational_tasks.csv")
    ]
    db.add_all(tasks)
    counts["operational_tasks"] = len(tasks)

    # 6. notification_drafts
    drafts = [
        NotificationDraft(
            draft_id=r["draft_id"],
            shipment_id=r["shipment_id"],
            channel=r["channel"],
            recipient=r["recipient"],
            subject=r["subject"],
            body=r["body"],
            approval_status=r["approval_status"],
            created_at=parse_iso_utc(r["created_at"]),
            approved_by=r["approved_by"] or None,
            is_synthetic=_to_bool(r["is_synthetic"]),
        )
        for r in _rows("notification_drafts.csv")
    ]
    db.add_all(drafts)
    counts["notification_drafts"] = len(drafts)

    # 7. audit_logs
    logs = [
        AuditLog(
            audit_id=r["audit_id"],
            user_id=r["user_id"],
            action=r["action"],
            resource_id=r["resource_id"],
            created_at=parse_iso_utc(r["created_at"]),
            details=r["details"],
        )
        for r in _rows("audit_logs.csv")
    ]
    db.add_all(logs)
    counts["audit_logs"] = len(logs)

    # 8. evaluation_questions
    questions = [
        EvaluationQuestion(
            question_id=r["question_id"],
            category=r["category"],
            question=r["question"],
            expected_behavior=r["expected_behavior"],
            expected_data_source=r["expected_data_source"],
            difficulty=r["difficulty"],
        )
        for r in _rows("evaluation_questions.csv")
    ]
    db.add_all(questions)
    counts["evaluation_questions"] = len(questions)

    db.flush()
    return counts


def verify_database(db: Session) -> Dict[str, dict]:
    """Verify table counts and key foreign-key relationships."""
    models = {
        "users": User,
        "customers": Customer,
        "shipments": Shipment,
        "shipment_events": ShipmentEvent,
        "operational_tasks": OperationalTask,
        "notification_drafts": NotificationDraft,
        "audit_logs": AuditLog,
        "evaluation_questions": EvaluationQuestion,
    }
    report: Dict[str, dict] = {}
    for table_name, model in models.items():
        actual = db.scalar(select(func.count()).select_from(model)) or 0
        expected = EXPECTED_TABLE_COUNTS[table_name]
        report[table_name] = {
            "actual": int(actual),
            "expected": expected,
            "match": int(actual) >= expected,
        }

    # FK integrity checks
    orphan_shipments = db.scalar(
        select(func.count())
        .select_from(Shipment)
        .where(~Shipment.customer_id.in_(select(Customer.customer_id)))
    ) or 0
    orphan_events = db.scalar(
        select(func.count())
        .select_from(ShipmentEvent)
        .where(~ShipmentEvent.shipment_id.in_(select(Shipment.shipment_id)))
    ) or 0
    orphan_tasks = db.scalar(
        select(func.count())
        .select_from(OperationalTask)
        .where(~OperationalTask.shipment_id.in_(select(Shipment.shipment_id)))
    ) or 0

    report["_fk_integrity"] = {
        "orphan_shipments": int(orphan_shipments),
        "orphan_events": int(orphan_events),
        "orphan_tasks": int(orphan_tasks),
        "ok": (orphan_shipments + orphan_events + orphan_tasks) == 0,
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize and verify CargoMind database.")
    parser.add_argument("--database-url", type=str, default=None, help="Override DATABASE_URL")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate tables")
    parser.add_argument("--seed", action="store_true", help="Seed dataset records")
    parser.add_argument("--verify", action="store_true", help="Verify row counts and FK integrity")
    args = parser.parse_args()

    if args.database_url:
        configure_database(args.database_url)

    dataset_dir = _dataset_dir()
    engine = get_engine()
    is_postgres = engine.dialect.name == "postgresql"

    if is_postgres and args.reset and args.seed:
        print(f"Initializing PostgreSQL from authoritative SQL files in {dataset_dir / 'database'}...")
        init_postgres_from_sql(dataset_dir)
        print("PostgreSQL schema, seed data, and indexes loaded successfully.")
    else:
        if args.reset:
            Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        if args.seed:
            with session_scope() as db:
                counts = seed_from_csv(dataset_dir, db)
                print(f"Seeded tables via ORM from CSVs: {counts}")

    if args.verify:
        with session_scope() as db:
            report = verify_database(db)
            print("Verification report:")
            for k, v in report.items():
                print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
