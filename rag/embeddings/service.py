"""Configurable real embedding provider: gemini, local (fastembed), or openai.

Never generates fake/random placeholder vectors.
"""

import os
from typing import List


class EmbeddingUnavailableError(RuntimeError):
    """Raised when no real embedding provider is configured or available."""


class EmbeddingService:
    """Supports Gemini (REST), free local ONNX (fastembed), or OpenAI embeddings API."""

    def __init__(
        self,
        provider: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        dimension: int | None = None,
    ):
        self.provider = (provider or os.getenv("EMBEDDING_PROVIDER", "gemini")).strip().lower()
        if self.provider == "gemini":
            self.api_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")
            self.model = model or os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")
            self.dimension = dimension or int(os.getenv("EMBEDDING_DIMENSION", "3072"))
        elif self.provider == "local":
            self.api_key = ""
            self.model = model or os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
            self.dimension = dimension or int(os.getenv("EMBEDDING_DIMENSION", "384"))
        else:
            self.api_key = api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")
            self.model = model or os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
            self.dimension = dimension or int(os.getenv("EMBEDDING_DIMENSION", "1536"))
        self._client = None
        self._local_model = None

    @property
    def is_configured(self) -> bool:
        if self.provider == "local":
            try:
                import fastembed  # noqa: F401
                return True
            except ImportError:
                return False
        return bool(self.api_key and self.api_key.strip())

    def _get_local_model(self):
        if self._local_model is None:
            try:
                from fastembed import TextEmbedding
            except ImportError as exc:
                raise EmbeddingUnavailableError(
                    "fastembed is not installed. Run `pip install fastembed` for free local embeddings."
                ) from exc
            self._local_model = TextEmbedding(model_name=self.model)
        return self._local_model

    def _get_openai_client(self):
        if not (self.api_key and self.api_key.strip()):
            raise EmbeddingUnavailableError(
                "OPENAI_API_KEY is not configured. Fake/placeholder embeddings are strictly disabled."
            )
        if self._client is None:
            from openai import OpenAI

            self._client = OpenAI(api_key=self.api_key, timeout=30.0)
        return self._client

    def _embed_gemini(self, texts: List[str]) -> List[List[float]]:
        import time
        import httpx

        if not (self.api_key and self.api_key.strip()):
            raise EmbeddingUnavailableError(
                "GEMINI_API_KEY is not configured. Fake/placeholder embeddings are strictly disabled."
            )
        model_path = self.model if self.model.startswith("models/") else f"models/{self.model}"
        url = f"https://generativelanguage.googleapis.com/v1beta/{model_path}:batchEmbedContents"
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        vectors: List[List[float]] = []

        # Batch requests with retry/backoff for Gemini free-tier 429 rate limits
        batch_size = 20
        with httpx.Client(timeout=60.0) as client:
            for i in range(0, len(texts), batch_size):
                batch = texts[i : i + batch_size]
                payload = {
                    "requests": [
                        {
                            "model": model_path,
                            "content": {"parts": [{"text": t}]},
                        }
                        for t in batch
                    ]
                }
                resp = None
                for attempt in range(4):
                    resp = client.post(url, headers=headers, json=payload)
                    if resp.status_code != 429:
                        break
                    wait_s = 15 * (attempt + 1)
                    time.sleep(wait_s)
                if resp is None or resp.status_code != 200:
                    code = resp.status_code if resp is not None else "NO_RESPONSE"
                    body = resp.text[:300] if resp is not None else ""
                    raise EmbeddingUnavailableError(
                        f"Gemini embedding request failed ({code}): {body}"
                    )
                data = resp.json()
                for emb in data.get("embeddings", []):
                    vectors.append(emb["values"])
        return vectors

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        if self.provider == "gemini":
            return self._embed_gemini(texts)
        if self.provider == "local":
            model = self._get_local_model()
            return [vec.tolist() for vec in model.embed(texts)]
        client = self._get_openai_client()
        response = client.embeddings.create(model=self.model, input=texts)
        return [item.embedding for item in response.data]

    def embed_query(self, query: str) -> List[float]:
        return self.embed_texts([query])[0]
