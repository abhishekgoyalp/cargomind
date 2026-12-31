"""RAG Knowledge Agent backed by Qdrant semantic search with explicit lexical fallback."""

import time
from typing import Any, Dict

from agents.graph.state import CargoMindState
from rag.citations import deduplicate_citations
from rag.retrieval import KnowledgeRetriever


def run_rag_agent(state: CargoMindState, retriever: KnowledgeRetriever | None = None) -> Dict[str, Any]:
    t0 = time.perf_counter()
    retr = retriever or KnowledgeRetriever()
    query = state.get("query", "")
    citations, backend = retr.search(query=query, top_k=5)
    citations = deduplicate_citations(citations)

    existing_citations = list(state.get("citations", []))
    existing_citations.extend([c.model_dump(mode="json") for c in citations])

    traces = list(state.get("tool_traces", []))
    doc_ids = sorted({c.document_id for c in citations})
    traces.append({
        "tool_name": f"knowledge_search ({backend})",
        "agent": "rag_agent",
        "status": "ok" if citations else "no_results",
        "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
        "summary": f"Retrieved {len(citations)} chunks from {doc_ids or 'none'} via {backend}.",
    })

    completed = list(state.get("completed_agents", []))
    completed.append("rag_agent")
    return {
        "rag_data": {
            "backend": backend,
            "document_ids": doc_ids,
            "chunks": [c.model_dump(mode="json") for c in citations],
        },
        "citations": existing_citations,
        "tool_traces": traces,
        "completed_agents": completed,
        "step_count": state.get("step_count", 0) + 1,
    }
