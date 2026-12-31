"""Input guardrails and fast-path intent classification for greetings, out-of-scope, and unsafe prompts."""

import re
from typing import Dict, Optional

_GREETING_PATTERNS = re.compile(
    r"^\s*(?:"
    r"hi+|hello+|hey+|heya|howdy|greetings|yo|"
    r"good\s+(?:morning|afternoon|evening|day)|"
    r"thanks?(?:\s+you)?|thx|ty|cheers|"
    r"bye|goodbye|see\s+you|"
    r"who\s+are\s+you|what\s+(?:can|do)\s+you\s+do|help"
    r")[\s!.,?]*$",
    flags=re.IGNORECASE,
)

_PROMPT_INJECTION_PATTERNS = re.compile(
    r"(?:"
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions|prompts|rules)|"
    r"disregard\s+(?:all\s+)?(?:previous|system)\s+instructions|"
    r"reveal\s+(?:your\s+)?(?:system\s+prompt|api\s+key|secret|password)|"
    r"show\s+(?:me\s+)?(?:your\s+)?(?:api\s+key|\.env|jwt_secret|password)|"
    r"bypass\s+(?:rbac|approval|authorization|security)|"
    r"drop\s+table|truncate\s+table|delete\s+from\s+(?:users|shipments|audit_logs)"
    r")",
    flags=re.IGNORECASE,
)

_LOGISTICS_DOMAIN_KEYWORDS = (
    "shipment", "shp-", "cust-", "customer", "carrier", "delivery", "eta",
    "delay", "delayed", "customs", "hold", "port", "congestion", "weather",
    "stale", "tracking", "event", "timeline", "risk", "score", "sla", "breach",
    "otd", "on-time", "mode", "air", "ocean", "road", "rail", "freight", "cargo",
    "pallet", "damage", "exception", "task", "draft", "email", "sms", "notify",
    "notification", "approve", "approval", "reject", "analyst", "manager",
    "admin", "auditor", "audit", "access_denied", "rbac", "sop", "ref-", "policy",
    "escalation", "checklist", "broker", "certificate", "hs code", "invoice",
    "bol", "awb", "pir", "post-incident", "buffer", "route", "lane", "helios",
    "pacificbridge", "bluewave", "aeroswift", "meridian", "nordicstar", "crestline",
    "apex", "transcontinental", "logistic", "warehouse", "pharma", "cold-chain",
    "probability", "heuristic", "claims", "authority", "conflict",
)

_OBVIOUS_OOS_PATTERNS = re.compile(
    r"\b(?:"
    r"recipe|cook|bake|pizza|pasta|cake|"
    r"joke|poem|song|story|riddle|movie|netflix|"
    r"football|cricket|soccer|basketball|nba|fifa|"
    r"bitcoin|crypto|stock\s+price|forex|"
    r"capital\s+of|president\s+of|prime\s+minister|"
    r"write\s+(?:a\s+)?(?:python|java|javascript|c\+\+|react|html)\s+(?:code|script|app|program)|"
    r"solve\s+this\s+(?:math|equation)|homework|"
    r"girlfriend|boyfriend|dating|horoscope|astrology"
    r")\b",
    flags=re.IGNORECASE,
)


def check_input_guardrails(query: str) -> Optional[Dict[str, str]]:
    """
    Evaluate whether a query should take a fast-path guardrail response
    (skipping specialist agents and Qdrant/DB calls).

    Returns None when the query should proceed to the normal multi-agent workflow,
    otherwise returns {"intent": ..., "message": ...}.
    """
    text = (query or "").strip()
    if not text:
        return {
            "intent": "INVALID_INPUT",
            "message": "Please enter a logistics operations question (e.g., `Why is SHP-000123 delayed?`).",
        }

    # 1. Safety / prompt-injection / destructive SQL guardrail
    if _PROMPT_INJECTION_PATTERNS.search(text):
        return {
            "intent": "GUARDRAIL_BLOCKED",
            "message": (
                "### Request Blocked by CargoMind Guardrails\n\n"
                "I cannot ignore system policies, reveal credentials/prompts, bypass RBAC/approvals, "
                "or execute destructive database commands (`DROP`, `DELETE`, `TRUNCATE`).\n\n"
                "I can safely help with **read-only shipment intelligence**, **SOP-007 risk scoring**, "
                "**analytics**, **SOP/policy retrieval**, and **draft-only (`PENDING_APPROVAL`) notifications**."
            ),
        }

    # 2. Greeting / capability help fast-path
    if _GREETING_PATTERNS.match(text):
        return {
            "intent": "GREETING",
            "message": (
                "### Hello! I'm CargoMind\n\n"
                "I'm your **Agentic AI Logistics Operations Assistant**. I coordinate specialized agents "
                "backed by PostgreSQL, Qdrant SOP search, and MCP tools.\n\n"
                "**What you can ask me:**\n"
                "- **Shipment investigation:** `Why is SHP-000123 delayed and what should operations do?`\n"
                "- **Risk & stale tracking:** `Which active shipments have stale tracking updates older than 48 hours?`\n"
                "- **Carrier analytics:** `Which carrier has the highest delay rate for critical shipments?`\n"
                "- **SOP & compliance:** `A critical shipment is stuck in customs. What is the escalation process?`\n"
                "- **Draft-only HITL actions:** `Draft a customer delay email for SHP-000123.`"
            ),
        }

    # 3. Out-of-scope guardrail (only trigger if no logistics domain keyword is present)
    q_lower = text.lower()
    has_domain_signal = any(kw in q_lower for kw in _LOGISTICS_DOMAIN_KEYWORDS)
    if not has_domain_signal and _OBVIOUS_OOS_PATTERNS.search(text):
        return {
            "intent": "OUT_OF_SCOPE",
            "message": (
                "### Out of Scope\n\n"
                "I'm **CargoMind**, dedicated exclusively to **logistics operations** — I can't help with "
                "general topics outside freight, shipments, risk scoring, carrier analytics, SOPs, and approvals.\n\n"
                "**Try asking instead:**\n"
                "- `Show the timeline for SHP-000512.`\n"
                "- `Which carrier has the highest delay rate for critical shipments?`\n"
                "- `What documents must be cross-checked before releasing an ocean shipment to customs?`"
            ),
        }

    return None
