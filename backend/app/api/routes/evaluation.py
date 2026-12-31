"""Evaluation runner and results endpoints using evaluation_questions.csv."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from backend.app.core.security import AuthenticatedUser, require_permission
from database.connection import get_db
from database.repositories import AuditRepository, EvaluationRepository
from tests.evaluation.run_evaluation import evaluate_dataset

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])

_last_results: dict | None = None


@router.post("/run")
def run_evaluation(
    category: Optional[str] = Query(default=None),
    limit: int = Query(default=36, ge=1, le=36),
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(require_permission("evaluation:run")),
):
    global _last_results
    _last_results = evaluate_dataset(db=db, category=category, limit=limit)
    AuditRepository(db).record(
        user_id=user.user_id,
        action="RUN_EVALUATION",
        resource_id="evaluation_questions",
        details=f"Evaluated {_last_results['total_evaluated']} questions.",
    )
    return _last_results


@router.get("/results")
def get_evaluation_results(
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("evaluation:read")),
):
    if _last_results is not None:
        return _last_results
    questions = EvaluationRepository(db).list_questions()
    return {
        "status": "not_run_yet",
        "available_questions": len(questions),
        "results": [],
    }


@router.get("/audit-logs")
def get_audit_logs(
    action: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: AuthenticatedUser = Depends(require_permission("audit:read")),
):
    logs = AuditRepository(db).list_logs(action=action, limit=limit)
    return {
        "count": len(logs),
        "items": [
            {
                "audit_id": l.audit_id,
                "user_id": l.user_id,
                "action": l.action,
                "resource_id": l.resource_id,
                "created_at": l.created_at.isoformat(),
                "details": l.details,
            }
            for l in logs
        ],
    }
