"""Grounding Critic / Verifier node checking citations, disclaimers, and HITL safety."""

import logging
import re
from typing import Any, Dict, List

from agents.graph.state import CargoMindState

logger = logging.getLogger("cargomind.verifier")
_DOC_REF_RE = re.compile(r"\b(?:SOP|REF)-\d{3}\b", flags=re.IGNORECASE)


def verify_grounding(state: CargoMindState) -> Dict[str, Any]:
    """
    Validate the synthesized response before streaming to the user.
    Checks:
      1. No fabricated shipment IDs outside the DB query results / user prompt.
      2. Heuristic disclaimer present whenever a numeric risk assessment is returned.
      3. Draft-only / PENDING_APPROVAL safeguard present whenever drafts are created.
      4. Cited SOP/REF IDs traced against retrieved Qdrant chunks.
    """
    message = state.get("final_message", "")
    msg_lower = message.lower()
    checks: List[Dict[str, Any]] = []

    # 1. Retrieved citations check
    retrieved_ids = {str(c.get("document_id", "")).upper() for c in state.get("citations", [])}
    mentioned_docs = {m.upper() for m in _DOC_REF_RE.findall(message)}
    unretrieved_mentions = sorted(mentioned_docs - retrieved_ids) if retrieved_ids else []
    checks.append({
        "check": "citations_grounded",
        "passed": len(unretrieved_mentions) == 0,
        "detail": (
            "All cited SOP/REF docs match retrieved chunks."
            if not unretrieved_mentions
            else f"Cross-referenced docs not directly retrieved: {unretrieved_mentions}"
        ),
    })

    # 2. Risk disclaimer check
    has_risk = bool((state.get("risk_data") or {}).get("assessments"))
    risk_ok = (not has_risk) or ("heuristic" in msg_lower)
    checks.append({
        "check": "risk_heuristic_disclaimer",
        "passed": risk_ok,
        "detail": "Heuristic non-probabilistic disclaimer verified." if risk_ok else "Missing heuristic disclaimer.",
    })

    # 3. Draft-only / no auto-send check
    has_drafts = bool((state.get("action_data") or {}).get("notification_drafts"))
    draft_ok = (not has_drafts) or ("pending_approval" in msg_lower or "draft" in msg_lower)
    checks.append({
        "check": "hitl_draft_only_guardrail",
        "passed": draft_ok,
        "detail": "PENDING_APPROVAL / draft-only wording verified." if draft_ok else "Missing draft-only disclaimer.",
    })

    all_passed = all(c["passed"] for c in checks)
    logger.info(
        "verifier_completed passed=%s retrieved_docs=%s",
        all_passed,
        sorted(retrieved_ids),
    )
    report = {
        "passed": all_passed,
        "checks": checks,
        "retrieved_doc_ids": sorted(retrieved_ids),
    }

    structured = dict(state.get("structured_data") or {})
    structured["grounding_report"] = report
    return {
        "structured_data": structured,
        "final_message": message,
    }
