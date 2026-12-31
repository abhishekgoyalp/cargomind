"""Shared pytest fixtures seeding the exact CargoMind dataset into an in-memory SQLite DB."""

import os
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("DATASET_DIR", "dataset/CargoMind_Sample_Dataset")

from database.connection import Base, configure_database, get_engine, get_session_factory
from database.init_db import seed_from_csv


@pytest.fixture(scope="session")
def dataset_dir() -> Path:
    return Path("dataset/CargoMind_Sample_Dataset")


@pytest.fixture(scope="session")
def seeded_session_factory(dataset_dir: Path):
    configure_database("sqlite:///:memory:")
    engine = get_engine()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    factory = get_session_factory()
    db: Session = factory()
    try:
        seed_from_csv(dataset_dir, db)
        db.commit()
    finally:
        db.close()
    return factory


@pytest.fixture()
def db_session(seeded_session_factory) -> Session:
    db = seeded_session_factory()
    try:
        yield db
    finally:
        db.rollback()
        db.close()
