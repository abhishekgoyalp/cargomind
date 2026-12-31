"""Idempotent RAG ingestion pipeline for CargoMind.

Usage:
    python -m rag.ingestion.run
"""

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from typing import Dict, List, Optional

from rag.chunking import chunk_document
from rag.embeddings import EmbeddingService, EmbeddingUnavailableError
from rag.loaders import load_document_content, load_manifest


@dataclass
class IngestionReport:
    documents_discovered: int = 0
    documents_processed: int = 0
    documents_skipped_unchanged: int = 0
    chunks_created: int = 0
    vectors_stored: int = 0
    failed_documents: List[Dict[str, str]] = field(default_factory=list)
    collection_name: str = ""
    status: str = "completed"

    def to_dict(self) -> Dict[str, object]:
        return {
            "documents_discovered": self.documents_discovered,
            "documents_processed": self.documents_processed,
            "documents_skipped_unchanged": self.documents_skipped_unchanged,
            "chunks_created": self.chunks_created,
            "vectors_stored": self.vectors_stored,
            "failed_documents": self.failed_documents,
            "collection_name": self.collection_name,
            "status": self.status,
        }


def run_ingestion(
    dataset_dir: Optional[Path] = None,
    qdrant_url: Optional[str] = None,
    collection_name: Optional[str] = None,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    force: bool = False,
) -> IngestionReport:
    q_url = qdrant_url or os.getenv("QDRANT_URL", "http://localhost:6333")
    q_api_key = os.getenv("QDRANT_API_KEY", "") or None
    c_name = collection_name or os.getenv("QDRANT_COLLECTION_NAME", "cargomind_knowledge")
    c_size = chunk_size or int(os.getenv("RAG_CHUNK_SIZE", "1200"))
    c_overlap = chunk_overlap or int(os.getenv("RAG_CHUNK_OVERLAP", "180"))

    report = IngestionReport(collection_name=c_name)
    manifest_docs = load_manifest(dataset_dir)
    report.documents_discovered = len(manifest_docs)

    embedder = EmbeddingService()
    if not embedder.is_configured:
        report.status = "blocked_missing_embedding_provider"
        report.failed_documents.append({
            "document_id": "ALL",
            "error": (
                f"Embedding provider '{embedder.provider}' is not ready. "
                "Install `fastembed` for EMBEDDING_PROVIDER=local (free, no key needed) "
                "or set OPENAI_API_KEY for EMBEDDING_PROVIDER=openai. "
                "Fake/placeholder embeddings are strictly disabled."
            ),
        })
        return report

    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, FieldCondition, Filter, MatchValue, PointStruct, VectorParams

    client = QdrantClient(url=q_url, api_key=q_api_key, timeout=15.0)
    if not client.collection_exists(c_name):
        client.create_collection(
            collection_name=c_name,
            vectors_config=VectorParams(size=embedder.dimension, distance=Distance.COSINE),
        )

    for mdoc in manifest_docs:
        try:
            loaded = load_document_content(mdoc, dataset_dir=dataset_dir, prefer_markdown=True)
            if not force:
                existing = client.scroll(
                    collection_name=c_name,
                    scroll_filter=Filter(
                        must=[
                            FieldCondition(key="document_id", match=MatchValue(value=mdoc.document_id)),
                            FieldCondition(key="content_hash", match=MatchValue(value=loaded.content_hash)),
                        ]
                    ),
                    limit=1,
                    with_payload=False,
                    with_vectors=False,
                )[0]
                if existing:
                    report.documents_skipped_unchanged += 1
                    continue

            # Delete stale chunks for this document_id before re-upserting
            client.delete(
                collection_name=c_name,
                points_selector=Filter(
                    must=[FieldCondition(key="document_id", match=MatchValue(value=mdoc.document_id))]
                ),
            )

            chunks = chunk_document(loaded, chunk_size=c_size, chunk_overlap=c_overlap)
            vectors = embedder.embed_texts([c.text for c in chunks])
            points = [
                PointStruct(id=c.chunk_id, vector=vec, payload=c.metadata)
                for c, vec in zip(chunks, vectors)
            ]
            client.upsert(collection_name=c_name, points=points)
            report.documents_processed += 1
            report.chunks_created += len(chunks)
            report.vectors_stored += len(points)
        except (EmbeddingUnavailableError, Exception) as exc:
            report.failed_documents.append({"document_id": mdoc.document_id, "error": str(exc)})

    if report.failed_documents and report.documents_processed == 0:
        report.status = "failed"
    elif report.failed_documents:
        report.status = "partial"
    return report


def main() -> None:
    import sys
    from dotenv import load_dotenv
    load_dotenv()
    report = run_ingestion()
    print(json.dumps(report.to_dict(), indent=2))
    if report.status != "completed":
        sys.exit(1)


if __name__ == "__main__":
    main()
