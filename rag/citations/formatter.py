"""Citation formatting helpers."""

from typing import Any, Dict, List

from shared.schemas import Citation


def format_citation(payload: Dict[str, Any], score: float | None = None) -> Citation:
    """Build a standardized Citation DTO from a retrieved chunk payload."""
    text = str(payload.get("text", "")).strip()
    excerpt = text[:2000] + ("..." if len(text) > 2000 else "")
    return Citation(
        document_id=str(payload.get("document_id", "UNKNOWN")),
        title=str(payload.get("title", "Untitled Document")),
        category=payload.get("category"),
        version=payload.get("version"),
        source_type=payload.get("source_type"),
        section=payload.get("section"),
        page=payload.get("page"),
        score=round(float(score), 4) if score is not None else None,
        excerpt=excerpt,
        is_synthetic=bool(payload.get("is_synthetic", True)),
    )


def deduplicate_citations(citations: List[Citation]) -> List[Citation]:
    seen = set()
    unique: List[Citation] = []
    for c in citations:
        key = (c.document_id, c.section)
        if key not in seen:
            seen.add(key)
            unique.append(c)
    return unique
