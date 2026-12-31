"""Supervisor intent classification, entity extraction, and grounded response synthesis."""

import logging
import os
import re
from typing import Any, Dict, List

from agents.graph.guardrails import check_input_guardrails
from agents.graph.state import CargoMindState
from shared.constants import RISK_DISCLAIMER

logger = logging.getLogger("cargomind.supervisor")

def _has_llm_credentials() -> bool:
    provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    if provider == "groq" and os.getenv("GROQ_API_KEY", "").strip():
        return True
    if provider == "openai" and os.getenv("OPENAI_API_KEY", "").strip():
        return True
    # Auto-detect whichever key is configured
    return bool(os.getenv("GROQ_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip())


def _build_llm_candidates():
    """Return ordered list of (ChatOpenAI, provider, model_name) including fallback models."""
    from langchain_openai import ChatOpenAI

    timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))
    provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    candidates = []

    def _parse_models(primary: str, fallbacks_csv: str) -> List[str]:
        models = [primary.strip()] if primary.strip() else []
        for m in fallbacks_csv.split(","):
            name = m.strip()
            if name and name not in models:
                models.append(name)
        return models

    groq_candidates = []
    if groq_key:
        base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
        for model_name in _parse_models(
            os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            os.getenv("GROQ_FALLBACK_MODELS", "openai/gpt-oss-20b,llama-3.1-8b-instant"),
        ):
            groq_candidates.append(
                (
                    ChatOpenAI(api_key=groq_key, base_url=base_url, model=model_name, temperature=0, timeout=timeout),
                    "groq",
                    model_name,
                )
            )

    openai_candidates = []
    if openai_key:
        for model_name in _parse_models(
            os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            os.getenv("OPENAI_FALLBACK_MODELS", ""),
        ):
            openai_candidates.append(
                (
                    ChatOpenAI(api_key=openai_key, model=model_name, temperature=0, timeout=timeout),
                    "openai",
                    model_name,
                )
            )

    if provider == "openai":
        candidates.extend(openai_candidates)
        candidates.extend(groq_candidates)
    else:
        candidates.extend(groq_candidates)
        candidates.extend(openai_candidates)

    return candidates


_SHIPMENT_RE = re.compile(r"\bSHP-\d{6}\b", flags=re.IGNORECASE)
_CUSTOMER_RE = re.compile(r"\bCUST-\d{3}\b", flags=re.IGNORECASE)


def classify_and_plan(state: CargoMindState) -> Dict[str, Any]:
    """
    Classify user intent and determine which specialist agents to invoke.
    Uses deterministic routing rules (fast, reproducible, zero hallucinated tool names).
    """
    query = state.get("query", "")

    # Fast-path guardrails: handle greetings, prompt injections, and out-of-scope queries
    # immediately without invoking specialist agents, DB queries, or Qdrant.
    guard = check_input_guardrails(query)
    if guard is not None:
        logger.info("guardrail_short_circuit intent=%s", guard["intent"])
        return {
            "intent": guard["intent"],
            "shipment_ids": [],
            "customer_ids": [],
            "planned_agents": [],
            "completed_agents": [],
            "execution_mode": f"guardrail:{guard['intent'].lower()}",
            "final_message": guard["message"],
            "step_count": state.get("step_count", 0) + 1,
        }

    q = query.lower()
    history = state.get("conversation_history") or []
    shipment_ids = sorted({m.upper() for m in _SHIPMENT_RE.findall(query)})
    customer_ids = sorted({m.upper() for m in _CUSTOMER_RE.findall(query)})

    # Multi-turn follow-up resolution: if current message references singular/plural
    # pronouns without an explicit ID, inherit the recent shipment/customer context.
    tokens_lower = set(re.findall(r"[a-z]+", q))
    is_followup = bool(tokens_lower & {"it", "its", "this", "that", "those", "these", "them", "same", "above", "all"})
    if not shipment_ids and history and is_followup:
        for turn in reversed(history):
            t_content = turn.get("content", "")
            found_shp = list(dict.fromkeys(m.upper() for m in _SHIPMENT_RE.findall(t_content)))
            if found_shp:
                if tokens_lower & {"those", "these", "them", "all", "list", "names"}:
                    shipment_ids = found_shp[:5]
                else:
                    shipment_ids = [found_shp[-1]]
                break
        # If the previous turn was a stale-tracking list, re-run risk_agent's stale scan
        if any("stale" in turn.get("content", "").lower() for turn in history[-2:]):
            if "risk_agent" not in planned:
                planned.append("risk_agent")
            intent = "RISK_ANALYSIS"
    if not customer_ids and not shipment_ids and history and any(
        pron in q.split() for pron in ("it", "its", "this", "that", "customer")
    ):
        for turn in reversed(history):
            found_cust = _CUSTOMER_RE.findall(turn.get("content", ""))
            if found_cust:
                customer_ids = [found_cust[-1].upper()]
                break

    planned: List[str] = []
    intent = "GENERAL"

    # Shipment lookup / investigation
    if shipment_ids or customer_ids or "helios" in q:
        if "helios" in q and "CUST-001" not in customer_ids:
            customer_ids.append("CUST-001")
        planned.append("shipment_agent")
        intent = "SHIPMENT_INVESTIGATION"

    # Risk analysis (do NOT unconditionally pull rag_agent for pure DB lookups like stale shipments)
    if any(k in q for k in ("risk", "stale", "48 hour", "48h", "delayed", "delay", "why is", "at risk", "sla breach")):
        if "risk_agent" not in planned:
            planned.append("risk_agent")
        if not shipment_ids and not customer_ids:
            intent = "RISK_ANALYSIS"

    # Analytics (exclude carrier contact/emergency directory questions meant for REF-001)
    is_carrier_contact_question = any(
        k in q for k in ("contact", "emergency", "pharma", "escalation desk", "directory", "within what sla")
    )
    if any(
        k in q
        for k in (
            "which carrier",
            "highest delay",
            "on-time",
            "otd",
            "average",
            "compare",
            "how many",
            "break down",
            "percentage",
            "trade lane",
            "access_denied",
            "audit log",
            "open operational tasks",
            "sla breaches",
        )
    ) and not (is_carrier_contact_question and "highest delay" not in q and "delay rate" not in q):
        planned.append("analytics_agent")
        if intent == "GENERAL":
            intent = "ANALYTICS"

    # Policy / SOP / RAG / Authorization
    if any(
        k in q
        for k in (
            "sop",
            "ref-",
            "policy",
            "escalation",
            "customs",
            "checklist",
            "authority",
            "conflict",
            "claims",
            "concealed damage",
            "buffer",
            "sla target",
            "sla",
            "contact",
            "emergency",
            "pharma",
            "directory",
            "pir",
            "post-incident",
            "approve",
            "auditor",
            "analyst",
            "automatically send",
            "probability",
            "what should",
            "do",
        )
    ):
        planned.append("rag_agent")
        if intent == "GENERAL":
            intent = "POLICY_RAG"

    # Action proposals / drafts (also pull communication/approval SOPs)
    if any(k in q for k in ("task", "follow-up", "draft", "email", "notify", "notification", "sms", "what should operations do", "plan")):
        if "action_agent" not in planned and (shipment_ids or any(k in q for k in ("draft", "sms", "email", "automatically"))):
            planned.append("action_agent")
        if "rag_agent" not in planned:
            planned.append("rag_agent")
        if intent == "GENERAL":
            intent = "ACTION_PLANNING"

    if not planned:
        planned = ["rag_agent", "analytics_agent"]

    has_llm = _has_llm_credentials()
    routing_source = "deterministic"

    # Step 2: Try real LLM Supervisor planning when credentials are present.
    # When the LLM selects a valid minimal set of agents, trust it directly instead
    # of greedily unioning extra agents; keep deterministic rules strictly as fallback.
    if has_llm and not state.get("skip_llm_router"):
        try:
            import json as _json
            from langchain_core.messages import HumanMessage, SystemMessage

            history_snippet = "\n".join(
                f"{t.get('role', 'user')}: {str(t.get('content', ''))[:160]}"
                for t in history[-4:]
            )
            router_prompt = (
                "You are CargoMind's Supervisor router. Pick the ABSOLUTE MINIMAL set of agents needed "
                "from ONLY: shipment_agent, risk_agent, analytics_agent, rag_agent, action_agent.\n"
                "Guidelines:\n"
                "- Pure stale tracking or risk score lookup -> ['risk_agent'] only.\n"
                "- Pure carrier delay / OTD / counts / SLA breach metrics -> ['analytics_agent'] only.\n"
                "- Pure shipment status/timeline lookup -> ['shipment_agent'] only.\n"
                "- Pure SOP/policy/escalation/RBAC/contact directory question -> ['rag_agent'] only.\n"
                "- Add 'rag_agent' ONLY if the user asks for policy, SOP, escalation, or what to do.\n"
                "- Add 'action_agent' ONLY if the user asks to draft an email/notification or create tasks.\n"
                "Respond with strict JSON only: "
                '{"intent": "...", "agents": [...], "shipment_ids": [...], "customer_ids": [...], "reasoning": "..."}\n'
                f"Recent history:\n{history_snippet or '(none)'}\n\n"
                f"User query: {query}"
            )
            allowed_agents = {"shipment_agent", "risk_agent", "analytics_agent", "rag_agent", "action_agent"}
            for llm, prov, mname in _build_llm_candidates()[:2]:
                try:
                    raw = llm.invoke([
                        SystemMessage(content="Return ONLY valid JSON matching the schema."),
                        HumanMessage(content=router_prompt),
                    ])
                    text = str(getattr(raw, "content", "")).strip()
                    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
                    if not m:
                        continue
                    parsed = _json.loads(m.group(0))
                    llm_agents = list(dict.fromkeys(a for a in parsed.get("agents", []) if a in allowed_agents))
                    if llm_agents:
                        planned = llm_agents
                        for sid in parsed.get("shipment_ids", []):
                            if isinstance(sid, str) and _SHIPMENT_RE.fullmatch(sid.strip()):
                                s_up = sid.strip().upper()
                                if s_up not in shipment_ids:
                                    shipment_ids.append(s_up)
                        routing_source = f"llm:{prov}:{mname}"
                        logger.info(
                            "supervisor_llm_route source=%s agents=%s reasoning=%s",
                            routing_source,
                            planned,
                            str(parsed.get("reasoning", ""))[:160],
                        )
                        break
                except Exception as exc:
                    logger.warning("supervisor_llm_route_failed model=%s err=%s", mname, str(exc)[:120])
                    continue
        except Exception as exc:
            logger.warning("supervisor_llm_router_error: %s", exc)

    # Deduplicate planned_agents while preserving execution order
    planned = list(dict.fromkeys(planned))

    logger.info(
        "supervisor_plan intent=%s routing=%s shipment_ids=%s customer_ids=%s planned_agents=%s has_llm=%s",
        intent,
        routing_source,
        shipment_ids,
        customer_ids,
        planned,
        has_llm,
    )
    return {
        "intent": intent,
        "shipment_ids": shipment_ids,
        "customer_ids": customer_ids,
        "planned_agents": planned,
        "completed_agents": [],
        "execution_mode": "llm" if has_llm else "deterministic_fallback",
        "step_count": state.get("step_count", 0) + 1,
    }


def synthesize_response(state: CargoMindState) -> Dict[str, Any]:
    """Combine specialist agent outputs into a concise, cited, evidence-backed response."""
    # Preserve fast-path guardrail responses verbatim (0 agent/LLM overhead)
    intent = state.get("intent", "")
    if intent in ("GREETING", "OUT_OF_SCOPE", "GUARDRAIL_BLOCKED", "INVALID_INPUT") and state.get("final_message"):
        return {
            "final_message": state["final_message"],
            "execution_mode": state.get("execution_mode", f"guardrail:{intent.lower()}"),
            "structured_data": {"guardrail_intent": intent},
            "suggested_followups": [
                "Why is SHP-000123 delayed and what should operations do?",
                "Which carrier has the highest delay rate for critical shipments?",
                "A critical shipment is stuck in customs. What is the escalation process?",
            ],
        }

    sections: List[str] = []
    structured: Dict[str, Any] = {}

    shipment_data = state.get("shipment_data") or {}
    if shipment_data.get("shipments"):
        structured["shipments"] = shipment_data["shipments"]
        for s in shipment_data["shipments"]:
            latest = s.get("latest_event")
            latest_str = (
                f"{latest['event_type']} at {latest['location_city']} ({latest['event_time']})"
                if latest
                else "none recorded"
            )
            sections.append(
                f"### Shipment `{s['shipment_id']}` ({s['status']})\n"
                f"- **Customer:** {s['customer_name']} (`{s['customer_id']}`, tier `{s['service_tier']}`)\n"
                f"- **Carrier / Mode:** {s['carrier']} · `{s['transport_mode']}`\n"
                f"- **Route:** {s['origin_city']}, {s['origin_country']} → {s['destination_city']}, {s['destination_country']}\n"
                f"- **Promised Delivery:** `{s['promised_delivery_at']}` | **Current ETA:** `{s['current_eta']}`\n"
                f"- **Actual Delivery:** `{s['actual_delivery_at'] or 'NULL (not delivered)'}`\n"
                f"- **Latest Event:** {latest_str}\n"
                f"- **Open Tasks:** {len(s.get('open_tasks', []))}"
            )

    if shipment_data.get("missing_shipment_ids"):
        sections.append(
            f"**Not Found:** {', '.join(shipment_data['missing_shipment_ids'])} could not be found in PostgreSQL."
        )

    if shipment_data.get("customers"):
        structured["customers"] = shipment_data["customers"]
        for c in shipment_data["customers"]:
            sections.append(
                f"### Customer `{c['customer_id']}` – {c['customer_name']} (`{c['service_tier']}`)\n"
                f"- Total shipments found: **{c['total_shipments']}**"
            )

    risk_data = state.get("risk_data") or {}
    if risk_data.get("assessments"):
        structured["risk_assessments"] = risk_data["assessments"]
        for r in risk_data["assessments"]:
            triggered = [f"+{f['points']} {f['rule']}" for f in r["triggered_factors"] if f["triggered"]]
            sections.append(
                f"### Risk Assessment (SOP-007 Heuristic) – `{r['shipment_id']}`\n"
                f"- **Raw Score:** **{r['raw_risk_score']}** (`{r['risk_category']}`)\n"
                f"- **Triggered Factors:** {', '.join(triggered) if triggered else 'None'}\n"
                f"- _{RISK_DISCLAIMER}_"
            )
    if risk_data.get("stale_shipments"):
        structured["stale_shipments"] = risk_data["stale_shipments"]
        rows = "\n".join(
            f"| `{x['shipment_id']}` | {x['customer_name']} | `{x['service_tier']}` | {x['carrier']} | `{x['transport_mode']}` | `{x['status']}` | {x['hours_since_last_event']}h |"
            for x in risk_data["stale_shipments"][:15]
        )
        sections.append(
            f"### Stale Tracking (>48h)\n"
            f"- Found **{risk_data['stale_count']}** active shipments with stale tracking updates (showing top {min(len(risk_data['stale_shipments']), 15)}).\n"
            f"- _Note: Shipments do not have a `shipment_name` column in the schema; they are identified by `shipment_id`, `customer_name`, `carrier`, and `tracking_reference`._\n\n"
            f"| Shipment ID | Customer | Tier | Carrier | Mode | Status | Hours Stale |\n"
            f"|---|---|---|---|---|---|---|\n"
            f"{rows}"
        )
    if risk_data.get("critical_at_risk"):
        structured["critical_at_risk"] = risk_data["critical_at_risk"]
        top = risk_data["critical_at_risk"][:5]
        lines = "\n".join(
            f"  - `{x['shipment_id']}` ({x['carrier']}, {x['status']}): score **{x['raw_risk_score']}** ({x['risk_category']})"
            for x in top
        )
        sections.append(f"### Critical Shipments at Risk\n{lines}")

    analytics_data = state.get("analytics_data") or {}
    if analytics_data:
        structured["analytics"] = analytics_data
        if "carriers" in analytics_data and analytics_data["carriers"]:
            top_c = analytics_data["carriers"][0]
            sections.append(
                f"### Carrier Performance (Critical Tier Leader)\n"
                f"- Highest critical delay rate: **{top_c['carrier']}** at "
                f"**{top_c['critical_delay_rate_pct']}%** "
                f"({top_c['critical_delayed_or_breached']}/{top_c['critical_shipments']} critical shipments)."
            )
        if "on_time_delivery_pct" in analytics_data:
            sections.append(
                f"### Delivery Performance\n"
                f"- Overall delivered On-Time Delivery (OTD): **{analytics_data['on_time_delivery_pct']}%**"
            )
        if "notification_drafts_summary" in analytics_data:
            ds = analytics_data["notification_drafts_summary"]
            sections.append(
                f"### Notification Drafts Summary\n"
                f"- Pending approval: **{ds['by_status'].get('PENDING_APPROVAL', 0)} / {ds['total_drafts']} "
                f"({ds['pending_pct']}%)**"
            )
        if "access_denied_logs" in analytics_data:
            sections.append(
                f"### Audit Logs (`ACCESS_DENIED`)\n"
                f"- Retrieved **{len(analytics_data['access_denied_logs'])}** recent access-denied records."
            )

    rag_data = state.get("rag_data") or {}
    if rag_data.get("chunks"):
        doc_refs = ", ".join(rag_data.get("document_ids", []))
        top_chunks = rag_data["chunks"][:4]
        chunk_blocks = "\n\n---\n\n".join(
            f"**{c['document_id']} – {c['title']}** (`{c.get('section', 'N/A')}`, score: `{c.get('score')}`)\n\n{c['excerpt']}"
            for c in top_chunks
        )
        sections.append(
            f"### Policy & SOP Guidance ({doc_refs})\n"
            f"- Retrieval source: `{rag_data.get('backend', 'unknown')}`\n\n"
            f"{chunk_blocks}"
        )

    action_data = state.get("action_data") or {}
    if action_data.get("proposed_tasks") or action_data.get("notification_drafts"):
        structured["actions"] = action_data
        lines = []
        for t in action_data.get("proposed_tasks", []):
            lines.append(f"- **[{t['priority']}]** `{t['task_type']}`: {t['title']} ({t['sop_ref']})")
        for d in action_data.get("notification_drafts", []):
            lines.append(
                f"- **Draft ({d['approval_status']}):** `{d['channel']}` to `{d['recipient']}` — "
                f"*{d['subject']}* (requires MANAGER/ADMIN approval; NOT sent automatically)."
            )
        sections.append("### Proposed Operational Actions (HITL-Gated)\n" + "\n".join(lines))

    if not sections:
        sections.append(
            "I could not find matching operational records or SOP sections for your query. "
            "Try asking about a specific shipment (e.g. `SHP-000123`), carrier delay metrics, or an SOP topic."
        )

    mode = state.get("execution_mode", "deterministic_fallback")
    final_text = "\n\n".join(sections)

    if mode == "llm" and _has_llm_credentials():
        resolved = False
        try:
            from langchain_core.messages import HumanMessage, SystemMessage

            prompt = (
                "You are CargoMind's Supervisor Agent for logistics operations. Produce a polished, "
                "executive-ready Markdown answer using ONLY the verified evidence below.\n"
                "Formatting rules:\n"
                "- Start with a short `### Summary` (1–2 sentences).\n"
                "- Present structured data, timelines, or escalation tiers in clean Markdown tables (`| col | col |`) when present in the evidence—include ALL rows from the evidence without truncating.\n"
                "- Use bullet points for key details and `### Recommended Actions` when applicable.\n"
                "- Use inline backticks for IDs, statuses, and codes (`SHP-000123`, `CUSTOMS_HOLD`, `SOP-002`).\n"
                "- Do NOT emit raw bracket tags like `【Verified Evidence】`; cite document IDs naturally (e.g., `SOP-002, Section 5`).\n"
                "- Never invent facts, dates, risk scores, probabilities, or citations. Preserve synthetic-data disclaimers and `PENDING_APPROVAL` / draft-only wording.\n\n"
                f"USER QUESTION:\n{state.get('query', '')}\n\n"
                f"VERIFIED EVIDENCE:\n{final_text}"
            )
            messages = [
                SystemMessage(content="Answer strictly from verified evidence with citations."),
                HumanMessage(content=prompt),
            ]
            for llm, active_provider, model_name in _build_llm_candidates():
                try:
                    logger.info("llm_invoke_attempt provider=%s model=%s", active_provider, model_name)
                    from backend.app.core.observability import observability

                    with observability.child_span(
                        f"generation:{active_provider}:{model_name}",
                        as_type="generation",
                        span_input=prompt[:1500],
                        metadata={"provider": active_provider, "model": model_name},
                    ) as gen_ctx:
                        ai_msg = llm.invoke(messages)
                        gen_ctx["model"] = model_name
                        usage = getattr(ai_msg, "usage_metadata", None) or {}
                        if usage:
                            gen_ctx["usage_details"] = {
                                "input": int(usage.get("input_tokens", 0)),
                                "output": int(usage.get("output_tokens", 0)),
                                "total": int(usage.get("total_tokens", 0)),
                            }
                        if getattr(ai_msg, "content", None):
                            gen_ctx["output"] = str(ai_msg.content)[:1200]
                    if getattr(ai_msg, "content", None):
                        final_text = str(ai_msg.content)
                        mode = f"llm:{active_provider}:{model_name}"
                        logger.info("llm_invoke_success provider=%s model=%s", active_provider, model_name)
                        resolved = True
                        break
                except Exception as exc:
                    logger.warning(
                        "llm_invoke_failed provider=%s model=%s error=%s",
                        active_provider,
                        model_name,
                        str(exc)[:200],
                    )
                    continue
        except Exception as exc:
            logger.exception("llm_synthesis_outer_error: %s", exc)
            resolved = False
        if not resolved:
            logger.warning("llm_all_candidates_failed falling back to deterministic_fallback")
            mode = "deterministic_fallback"

    if not mode.startswith("llm"):
        final_text = (
            final_text
            + "\n\n_Note: Running in transparent `deterministic_fallback` mode because no LLM API key "
            "(`GROQ_API_KEY` or `OPENAI_API_KEY`) is configured or the LLM call failed. "
            "All shipment data, SOP-007 risk scores, and SOP citations above come directly from the actual dataset._"
        )

    followups = [
        "Why is SHP-000123 delayed and what should operations do?",
        "Which carrier has the highest delay rate for critical shipments?",
        "What is the escalation process for a customs hold?",
    ]
    return {
        "final_message": final_text,
        "execution_mode": mode,
        "structured_data": structured,
        "suggested_followups": followups,
    }
