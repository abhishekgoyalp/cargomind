"""Standalone RAG retrieval evaluation helper against evaluation_questions.csv."""

import csv
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

from rag.loaders import get_dataset_dir
from rag.retrieval import KnowledgeRetriever

_DOC_REF_RE = re.compile(r"\b(?:SOP|REF)-\d{3}\b", flags=re.IGNORECASE)


def evaluate_rag_retrieval(
    dataset_dir: Optional[Path] = None,
    top_k: int = 5,
) -> Dict[str, Any]:
    """Measure retrieval hit-rate over RAG questions in evaluation_questions.csv."""
    base_dir = dataset_dir if dataset_dir is not None else get_dataset_dir()
    csv_path = base_dir / "data" / "evaluation_questions.csv"
    retriever = KnowledgeRetriever(dataset_dir=base_dir)
    details: List[Dict[str, Any]] = []
    hits = 0

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("category") == "RAG"]

    for r in rows:
        expected = sorted({m.upper() for m in _DOC_REF_RE.findall(r["expected_data_source"])})
        citations, backend = retriever.search(r["question"], top_k=top_k)
        got = sorted({c.document_id for c in citations})
        hit = bool(set(expected) & set(got))
        if hit:
            hits += 1
        details.append({
            "question_id": r["question_id"],
            "expected_docs": expected,
            "retrieved_docs": got,
            "backend": backend,
            "hit": hit,
        })

    return {
        "total_rag_questions": len(rows),
        "hits": hits,
        "hit_rate_pct": round(100.0 * hits / len(rows), 2) if rows else 0.0,
        "details": details,
    }
