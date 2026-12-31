"""Shared utility helpers for UTC timestamps, path safety, and SQL validation."""

from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Tuple

from shared.constants import SQL_BLOCKED_KEYWORDS


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Return a timezone-aware UTC datetime, preserving None."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_iso_utc(value: str | None) -> datetime | None:
    """Parse an ISO-8601 UTC timestamp string (e.g. 2026-12-30T12:00:00Z)."""
    if not value or not value.strip():
        return None
    normalized = value.strip().replace("Z", "+00:00")
    return ensure_utc(datetime.fromisoformat(normalized))


def safe_resolve_path(base_dir: Path, relative_path: str) -> Path:
    """Resolve a relative path inside base_dir and reject path traversal attempts."""
    if not relative_path or relative_path.startswith(("/", "\\")):
        raise ValueError(f"Invalid relative path: {relative_path!r}")
    base_resolved = base_dir.resolve()
    candidate = (base_resolved / relative_path).resolve()
    try:
        candidate.relative_to(base_resolved)
    except ValueError as exc:
        raise ValueError(f"Path traversal blocked: {relative_path!r}") from exc
    return candidate


def validate_readonly_sql(sql: str, max_limit: int = 200) -> Tuple[bool, str, str]:
    """
    Validate that a SQL string is a single read-only SELECT/WITH statement.
    Returns (is_safe, sanitized_sql_or_empty, reason).
    """
    if not sql or not sql.strip():
        return False, "", "SQL statement is empty."

    cleaned = sql.strip()
    # Strip trailing single semicolon if present
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()

    # Reject SQL comments to prevent keyword hiding / injection
    if "--" in cleaned or "/*" in cleaned or "*/" in cleaned:
        return False, "", "SQL comments are not permitted."

    # Reject multiple statements
    if ";" in cleaned:
        return False, "", "Multiple SQL statements are not permitted."

    # Strip single-quoted string literals before keyword scanning
    without_literals = re.sub(r"'(?:''|[^'])*'", "''", cleaned)

    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", without_literals.upper())
    if not tokens:
        return False, "", "No valid SQL tokens found."

    if tokens[0] not in ("SELECT", "WITH"):
        return False, "", f"Only SELECT or WITH queries are permitted (got {tokens[0]})."

    for tok in tokens:
        if tok in SQL_BLOCKED_KEYWORDS:
            return False, "", f"Blocked SQL keyword detected: {tok}."

    if "LIMIT" not in tokens:
        cleaned = f"{cleaned} LIMIT {int(max_limit)}"

    return True, cleaned, "OK"
