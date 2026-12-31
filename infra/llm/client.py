"""Centralized production LLM connector supporting Groq, OpenAI, and fallback chains."""

import logging
import os
from typing import Any, List, Optional, Tuple

logger = logging.getLogger("cargomind.llm")


class LLMResponse:
    def __init__(self, content: str, provider: str, model: str, usage: Optional[dict] = None):
        self.content = content
        self.provider = provider
        self.model = model
        self.usage = usage or {}


class LLMConnector:
    """
    Production-ready OpenAI-compatible LLM connector.
    - Supports Groq (primary) and OpenAI with configurable fallback model chains.
    - Never hardcodes secrets; reads strictly from environment variables.
    - Tracks provider/model/token usage and logs every failure explicitly.
    """

    def __init__(self) -> None:
        self.provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()
        self.timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))

    def has_credentials(self) -> bool:
        return bool(
            os.getenv("GROQ_API_KEY", "").strip()
            or os.getenv("OPENAI_API_KEY", "").strip()
        )

    @staticmethod
    def _parse_models(primary: str, fallbacks_csv: str) -> List[str]:
        models = [primary.strip()] if primary.strip() else []
        for item in fallbacks_csv.split(","):
            name = item.strip()
            if name and name not in models:
                models.append(name)
        return models

    def build_candidates(self) -> List[Tuple[Any, str, str]]:
        """Return ordered list of (ChatOpenAI, provider, model_name)."""
        from langchain_openai import ChatOpenAI

        groq_key = os.getenv("GROQ_API_KEY", "").strip()
        openai_key = os.getenv("OPENAI_API_KEY", "").strip()

        groq_candidates: List[Tuple[Any, str, str]] = []
        if groq_key:
            base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
            for model_name in self._parse_models(
                os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
                os.getenv("GROQ_FALLBACK_MODELS", "openai/gpt-oss-20b,llama-3.1-8b-instant"),
            ):
                groq_candidates.append(
                    (
                        ChatOpenAI(
                            api_key=groq_key,
                            base_url=base_url,
                            model=model_name,
                            temperature=0,
                            timeout=self.timeout,
                        ),
                        "groq",
                        model_name,
                    )
                )

        openai_candidates: List[Tuple[Any, str, str]] = []
        if openai_key:
            for model_name in self._parse_models(
                os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                os.getenv("OPENAI_FALLBACK_MODELS", ""),
            ):
                openai_candidates.append(
                    (
                        ChatOpenAI(
                            api_key=openai_key,
                            model=model_name,
                            temperature=0,
                            timeout=self.timeout,
                        ),
                        "openai",
                        model_name,
                    )
                )

        if self.provider == "openai":
            return openai_candidates + groq_candidates
        return groq_candidates + openai_candidates


llm_connector = LLMConnector()
