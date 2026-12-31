"""Knowledge base (RAG) ingestion, search, and document listing endpoints."""

from fastapi import APIRouter, Depends

from backend.app.core.security import AuthenticatedUser, require_permission
from backend.app.schemas import KnowledgeSearchRequest
from rag.ingestion.run import run_ingestion
from rag.loaders import load_manifest
from rag.retrieval import KnowledgeRetriever

router = APIRouter(prefix="/knowledge", tags=["Knowledge / RAG"])


@router.get("/documents")
def list_documents(_: AuthenticatedUser = Depends(require_permission("knowledge:read"))):
    docs = load_manifest()
    return {
        "count": len(docs),
        "documents": [
            {
                "document_id": d.document_id,
                "title": d.title,
                "category": d.category,
                "version": d.version,
                "effective_date": d.effective_date,
                "source_type": d.source_type,
                "tags": d.tags,
                "access_level": d.access_level,
                "filename": d.filename,
                "is_synthetic": d.is_synthetic,
            }
            for d in docs
        ],
    }


@router.post("/search")
def search_knowledge(
    payload: KnowledgeSearchRequest,
    _: AuthenticatedUser = Depends(require_permission("knowledge:read")),
):
    filters = {
        k: v
        for k, v in {
            "category": payload.category,
            "document_id": payload.document_id,
            "source_type": payload.source_type,
            "access_level": payload.access_level,
        }.items()
        if v
    }
    citations, backend = KnowledgeRetriever().search(
        query=payload.query, top_k=payload.top_k, filters=filters or None
    )
    return {
        "query": payload.query,
        "backend": backend,
        "count": len(citations),
        "results": [c.model_dump(mode="json") for c in citations],
    }


@router.post("/ingest")
def trigger_ingestion(_: AuthenticatedUser = Depends(require_permission("knowledge:ingest"))):
    report = run_ingestion()
    return report.to_dict()
