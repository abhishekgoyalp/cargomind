"""Live AI & RAG evaluation runner over the actual evaluation_questions.csv.

Usage:
    python -m tests.evaluation.run_evaluation
    python -m tests.evaluation.run_evaluation --database-url postgresql+psycopg://... --output tests/evaluation/results/live_eval_report.json
"""

import argparse
import csv
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from sqlalchemy.orm import Session

from agents.graph.workflow import run_assistant_query
from database.connection import Base, configure_database, get_engine, session_scope
from database.init_db import seed_from_csv

load_dotenv()

_DOC_REF_RE = re.compile(r"\b(?:SOP|REF)-\d{3}\b", flags=re.IGNORECASE)


def _load_questions_csv(dataset_dir: Path) -> List[Dict[str, str]]:
    csv_path = dataset_dir / "data" / "evaluation_questions.csv"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _expected_doc_ids(expected_source: str, expected_behavior: str) -> List[str]:
    found = _DOC_REF_RE.findall(f"{expected_source} {expected_behavior}")
    return sorted({m.upper() for m in found})


def _evaluate_outcome(category: str, selected_agents: List[str], message: str, citations: List[Any]) -> str:
    if not message.strip():
        return "FAIL_EMPTY_RESPONSE"
    if category == "RAG" and not citations:
        return "FAIL_NO_CITATIONS"
    if category == "RISK_ANALYSIS" and "heuristic" not in message.lower() and not selected_agents:
        return "PARTIAL"
    return "PASS"


def _create_langfuse_client():
    pub = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip()
    sec = os.getenv("LANGFUSE_SECRET_KEY", "").strip()
    host = os.getenv("LANGFUSE_HOST", "https://us.cloud.langfuse.com").strip()
    if not (pub and sec):
        return None
    try:
        from langfuse import Langfuse

        return Langfuse(public_key=pub, secret_key=sec, host=host)
    except Exception:
        return None


def evaluate_dataset(
    db: Session,
    dataset_dir: Optional[Path] = None,
    category: Optional[str] = None,
    limit: int = 36,
    emit_langfuse: bool = True,
) -> Dict[str, Any]:
    ds_dir = dataset_dir or Path(os.getenv("DATASET_DIR", "dataset/CargoMind_Sample_Dataset"))
    rows = _load_questions_csv(ds_dir)
    if category:
        rows = [r for r in rows if r["category"].upper() == category.upper()]
    rows = rows[:limit]

    lf = _create_langfuse_client() if emit_langfuse else None
    results: List[Dict[str, Any]] = []
    passed = 0
    llm_count = 0
    fallback_count = 0
    retrieval_checked = 0
    retrieval_hits = 0
    latencies: List[float] = []

    for r in rows:
        try:
            resp = run_assistant_query(
                query=r["question"],
                db=db,
                conversation_id=f"eval-{r['question_id']}",
                user_id="USR-005",
                user_role="ADMIN",
            )
            sources = sorted({c.document_id for c in resp.citations})
            expected_docs = _expected_doc_ids(r["expected_data_source"], r["expected_behavior"])
            outcome = _evaluate_outcome(r["category"], resp.selected_agents, resp.message, resp.citations)
            if outcome == "PASS":
                passed += 1

            is_llm = resp.execution_mode.startswith("llm")
            if is_llm:
                llm_count += 1
            else:
                fallback_count += 1

            doc_hit: Optional[bool] = None
            if expected_docs and r["category"] in ("RAG", "AUTHORIZATION", "HUMAN_APPROVAL", "TASK_CREATION", "SHIPMENT_LOOKUP", "RISK_ANALYSIS"):
                retrieval_checked += 1
                doc_hit = bool(set(expected_docs) & set(sources))
                if doc_hit:
                    retrieval_hits += 1

            # Verify no fabricated SOP/REF IDs in answer outside retrieved sources or expected docs
            mentioned_docs = {m.upper() for m in _DOC_REF_RE.findall(resp.message)}
            ungrounded_refs = sorted(mentioned_docs - set(sources) - set(expected_docs))

            trace_id = None
            if lf is not None:
                try:
                    trace = lf.trace(
                        name=f"eval_{r['question_id']}",
                        input={"question": r["question"], "category": r["category"]},
                        output={"message": resp.message[:800], "execution_mode": resp.execution_mode},
                        metadata={
                            "question_id": r["question_id"],
                            "selected_agents": resp.selected_agents,
                            "retrieved_sources": sources,
                            "expected_docs": expected_docs,
                            "doc_hit": doc_hit,
                            "outcome": outcome,
                            "latency_ms": resp.latency_ms,
                        },
                    )
                    trace_id = trace.id
                except Exception:
                    trace_id = None

            latencies.append(resp.latency_ms)
            results.append({
                "question_id": r["question_id"],
                "category": r["category"],
                "difficulty": r["difficulty"],
                "question": r["question"],
                "expected_behavior": r["expected_behavior"],
                "expected_data_source": r["expected_data_source"],
                "expected_docs": expected_docs,
                "selected_agents": resp.selected_agents,
                "execution_mode": resp.execution_mode,
                "retrieved_sources": sources,
                "doc_hit": doc_hit,
                "ungrounded_doc_refs": ungrounded_refs,
                "langfuse_trace_id": trace_id,
                "actual_response_preview": resp.message[:350],
                "execution_status": "OK",
                "evaluation_outcome": outcome,
                "latency_ms": resp.latency_ms,
            })
        except Exception as exc:
            results.append({
                "question_id": r["question_id"],
                "category": r["category"],
                "difficulty": r["difficulty"],
                "question": r["question"],
                "expected_behavior": r["expected_behavior"],
                "execution_status": "ERROR",
                "evaluation_outcome": f"ERROR: {exc}",
            })

    if lf is not None:
        try:
            lf.flush()
        except Exception:
            pass

    avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else 0.0
    p95_latency = round(sorted(latencies)[int(len(latencies) * 0.95) - 1], 2) if latencies else 0.0

    return {
        "total_evaluated": len(results),
        "passed": passed,
        "pass_rate_pct": round(100.0 * passed / len(results), 2) if results else 0.0,
        "llm_mode_count": llm_count,
        "fallback_mode_count": fallback_count,
        "retrieval_checked": retrieval_checked,
        "retrieval_hits": retrieval_hits,
        "retrieval_hit_rate_pct": round(100.0 * retrieval_hits / retrieval_checked, 2) if retrieval_checked else 0.0,
        "avg_latency_ms": avg_latency,
        "p95_latency_ms": p95_latency,
        "langfuse_enabled": lf is not None,
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CargoMind evaluation benchmark.")
    parser.add_argument("--database-url", type=str, default=os.getenv("DATABASE_URL", "sqlite:///./cargomind_eval.db"))
    parser.add_argument("--category", type=str, default=None)
    parser.add_argument("--limit", type=int, default=36)
    parser.add_argument("--output", type=str, default="tests/evaluation/results/live_eval_report.json")
    parser.add_argument("--no-langfuse", action="store_true")
    args = parser.parse_args()

    configure_database(args.database_url)
    Base.metadata.create_all(bind=get_engine())
    ds_dir = Path(os.getenv("DATASET_DIR", "dataset/CargoMind_Sample_Dataset"))
    with session_scope() as db:
        from database.schema.models import Shipment
        if db.query(Shipment).count() == 0:
            seed_from_csv(ds_dir, db)
        summary = evaluate_dataset(
            db=db,
            dataset_dir=ds_dir,
            category=args.category,
            limit=args.limit,
            emit_langfuse=not args.no_langfuse,
        )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(json.dumps({
        "total_evaluated": summary["total_evaluated"],
        "passed": summary["passed"],
        "pass_rate_pct": summary["pass_rate_pct"],
        "llm_mode_count": summary["llm_mode_count"],
        "fallback_mode_count": summary["fallback_mode_count"],
        "retrieval_hits": f"{summary['retrieval_hits']}/{summary['retrieval_checked']}",
        "retrieval_hit_rate_pct": summary["retrieval_hit_rate_pct"],
        "avg_latency_ms": summary["avg_latency_ms"],
        "p95_latency_ms": summary["p95_latency_ms"],
        "langfuse_enabled": summary["langfuse_enabled"],
        "saved_to": str(out_path),
    }, indent=2))


if __name__ == "__main__":
    main()
