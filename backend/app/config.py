"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"

    dataset_dir: str = "dataset/CargoMind_Sample_Dataset"
    snapshot_timestamp: str = "2026-12-30T12:00:00Z"

    database_url: str = "postgresql+psycopg://cargomind:cargomind_dev_password@localhost:5432/cargomind"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    qdrant_collection_name: str = "cargomind_knowledge"

    llm_provider: str = "groq"  # "groq" or "openai"
    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-120b"
    groq_fallback_models: str = "openai/gpt-oss-20b,llama-3.1-8b-instant"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_fallback_models: str = ""
    embedding_model: str = "text-embedding-3-small"

    jwt_secret_key: str = "change-this-in-production-to-a-long-random-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    demo_auth_password: str = "CargoMindDemo!2026"

    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    otel_enabled: bool = False
    otel_service_name: str = "cargomind-backend"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
