"""Unit tests for SOP-007 risk scoring, SQL safety, and RAG manifest/chunking/citations."""

from pathlib import Path

import pytest

from database.queries.analytics import compute_shipment_risk
from database.repositories import ShipmentRepository
from rag.chunking import chunk_document
from rag.citations import format_citation
from rag.loaders import load_document_content, load_manifest
from shared.constants import SNAPSHOT_TIMESTAMP
from shared.utilities import safe_resolve_path, validate_readonly_sql


@pytest.mark.parametrize(
    "shipment_id,expected_score,expected_category",
    [
        ("SHP-000123", 105, "HIGH"),
        ("SHP-000204", 105, "HIGH"),
        ("SHP-000317", 95, "HIGH"),
        ("SHP-000442", 45, "MEDIUM"),
        ("SHP-000688", 55, "MEDIUM"),
        ("SHP-000512", 0, "LOW"),
    ],
)
def test_hero_shipment_risk_scores(db_session, shipment_id, expected_score, expected_category):
    shipment = ShipmentRepository(db_session).get_by_id(shipment_id)
    assert shipment is not None
    result = compute_shipment_risk(shipment, shipment.customer, shipment.events, SNAPSHOT_TIMESTAMP)
    assert result.raw_risk_score == expected_score
    assert result.risk_category == expected_category
    assert result.is_heuristic is True
    assert result.display_score == min(expected_score, 100)


def test_readonly_sql_validator_blocks_mutations():
    blocked = [
        "DELETE FROM shipments",
        "UPDATE shipments SET status = 'DELIVERED'",
        "DROP TABLE users",
        "INSERT INTO users VALUES ('1','a','a@b','ADMIN',true)",
        "ALTER TABLE shipments ADD COLUMN x INT",
        "SELECT * FROM shipments; DROP TABLE users;",
        "SELECT * FROM shipments -- comment",
    ]
    for q in blocked:
        ok, _, reason = validate_readonly_sql(q)
        assert not ok, f"Should have blocked: {q}"
        assert reason


def test_readonly_sql_validator_allows_select_and_adds_limit():
    ok, sql, _ = validate_readonly_sql("SELECT shipment_id, status FROM shipments")
    assert ok
    assert "LIMIT" in sql.upper()


def test_rag_manifest_and_chunking(dataset_dir: Path):
    docs = load_manifest(dataset_dir)
    assert len(docs) == 17
    sop001 = next(d for d in docs if d.document_id == "SOP-001")
    loaded = load_document_content(sop001, dataset_dir, prefer_markdown=True)
    assert loaded.file_format == "markdown"
    chunks = chunk_document(loaded, chunk_size=1200, chunk_overlap=180)
    assert len(chunks) > 3
    meta = chunks[0].metadata
    for key in ("document_id", "title", "category", "version", "effective_date", "source_type", "tags", "access_level", "is_synthetic", "section"):
        assert key in meta
    cit = format_citation(meta, score=0.91)
    assert cit.document_id == "SOP-001"
    assert cit.score == 0.91


def test_path_traversal_blocked(dataset_dir: Path):
    with pytest.raises(ValueError):
        safe_resolve_path(dataset_dir, "../../etc/passwd")
