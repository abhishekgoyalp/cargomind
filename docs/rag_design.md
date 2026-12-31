# CargoMind RAG Pipeline Design

1. **Manifest Loading:** `rag.loaders.load_manifest()` reads `dataset/CargoMind_Sample_Dataset/rag_manifest.json` (17 docs).
2. **Path Safety:** Every document path is validated via `safe_resolve_path()` to block traversal outside the dataset directory.
3. **Markdown-First Loading:** Prefers structured `.md` files with PDF fallback via `pypdf`.
4. **Heading-Aware Chunking:** `rag.chunking.chunk_document()` preserves heading hierarchies (`# > ## > ###`) and propagates full manifest metadata (`document_id`, `title`, `category`, `version`, `effective_date`, `source_type`, `tags`, `access_level`, `is_synthetic`, `section`, `content_hash`).
5. **Real Embeddings Only:** `rag.embeddings.EmbeddingService` uses OpenAI embeddings (`text-embedding-3-small`) and refuses to generate fake/random vectors.
6. **Idempotent Qdrant Ingestion:** `python -m rag.ingestion.run` hashes each document and skips unchanged entries.
7. **Transparent Lexical Fallback:** When `OPENAI_API_KEY` or Qdrant is unavailable offline, `KnowledgeRetriever` explicitly reports `backend="lexical_fallback"` and searches the real Markdown corpus.
