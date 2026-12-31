"""Qdrant vector retrieval with metadata filtering and explicit lexical fallback."""

import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from rag.chunking import chunk_document
from rag.citations import format_citation
from rag.embeddings import EmbeddingService, EmbeddingUnavailableError
from rag.loaders import load_document_content, load_manifest
from shared.schemas import Citation


class KnowledgeRetriever:
    """Semantic Qdrant retriever with transparent local lexical fallback when offline."""

    def __init__(
        self,
        qdrant_url: Optional[str] = None,
        qdrant_api_key: Optional[str] = None,
        collection_name: Optional[str] = None,
        embedding_service: Optional[EmbeddingService] = None,
        dataset_dir: Optional[Path] = None,
    ):
        self.qdrant_url = qdrant_url or os.getenv("QDRANT_URL", "http://localhost:6333")
        self.qdrant_api_key = qdrant_api_key if qdrant_api_key is not None else os.getenv("QDRANT_API_KEY", "")
        self.collection_name = collection_name or os.getenv("QDRANT_COLLECTION_NAME", "cargomind_knowledge")
        self.embedding_service = embedding_service or EmbeddingService()
        self.dataset_dir = dataset_dir

    def _get_qdrant_client(self):
        from qdrant_client import QdrantClient

        return QdrantClient(
            url=self.qdrant_url,
            api_key=self.qdrant_api_key or None,
            timeout=5.0,
        )

    def _build_qdrant_filter(self, filters: Optional[Dict[str, str]]):
        if not filters:
            return None
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        conditions = [
            FieldCondition(key=k, match=MatchValue(value=v))
            for k, v in filters.items()
            if v is not None and str(v).strip() != ""
        ]
        return Filter(must=conditions) if conditions else None

    def search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, str]] = None,
    ) -> Tuple[List[Citation], str]:
        """
        Retrieve relevant SOP/reference chunks.
        Returns (citations, retrieval_backend) where retrieval_backend is
        'qdrant_semantic' or 'lexical_fallback'.
        """
        if self.embedding_service.is_configured:
            try:
                client = self._get_qdrant_client()
                if client.collection_exists(self.collection_name):
                    vector = self.embedding_service.embed_query(query)
                    q_filter = self._build_qdrant_filter(filters)
                    results = client.search(
                        collection_name=self.collection_name,
                        query_vector=vector,
                        query_filter=q_filter,
                        limit=top_k,
                        with_payload=True,
                    )
                    citations = [format_citation(hit.payload or {}, score=hit.score) for hit in results]
                    if citations:
                        return citations, "qdrant_semantic"
            except (EmbeddingUnavailableError, Exception):
                pass

        return self.lexical_search(query=query, top_k=top_k, filters=filters), "lexical_fallback"

    def lexical_search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, str]] = None,
    ) -> List[Citation]:
        """
        Deterministic keyword/BM25-lite fallback directly over the real Markdown corpus.
        Used transparently when Qdrant or OPENAI_API_KEY is unavailable.
        """
        query_terms = [t for t in re.findall(r"[a-z0-9_-]{2,}", query.lower()) if t not in _STOPWORDS]
        doc_id_mentions = {m.upper() for m in re.findall(r"\b(?:SOP|REF)-\d{3}\b", query, flags=re.IGNORECASE)}
        if not query_terms and not doc_id_mentions:
            return []

        manifest_docs = load_manifest(self.dataset_dir)
        scored: List[Tuple[float, Dict[str, Any]]] = []

        for mdoc in manifest_docs:
            if filters:
                if filters.get("document_id") and mdoc.document_id != filters["document_id"]:
                    continue
                if filters.get("category") and mdoc.category != filters["category"]:
                    continue
                if filters.get("source_type") and mdoc.source_type != filters["source_type"]:
                    continue
                if filters.get("access_level") and mdoc.access_level != filters["access_level"]:
                    continue

            try:
                loaded = load_document_content(mdoc, self.dataset_dir, prefer_markdown=True)
            except FileNotFoundError:
                continue

            chunks = chunk_document(loaded)
            tags_lower = " ".join(mdoc.tags).lower()
            title_lower = mdoc.title.lower()
            for chunk in chunks:
                hay = chunk.text.lower()
                section_lower = str(chunk.metadata.get("section", "")).lower()
                score = 0.0
                if mdoc.document_id in doc_id_mentions:
                    score += 5.0
                for term in query_terms:
                    if term in hay:
                        score += min(hay.count(term), 4) * 1.0
                    if term in section_lower:
                        score += 2.0
                    if term in title_lower:
                        score += 1.5
                    if term in tags_lower:
                        score += 1.5
                if score > 0:
                    scored.append((score, chunk.metadata))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [format_citation(meta, score=round(sc / 10.0, 4)) for sc, meta in scored[:top_k]]


_STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "what", "when", "where", "which",
    "who", "how", "why", "are", "was", "were", "can", "could", "should", "would",
    "does", "did", "from", "into", "about", "our", "you", "your", "have", "has",
    "not", "but", "all", "any", "been", "being", "than", "then",
})
