from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
_BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"

INSECURE_DEFAULT_JWT_SECRET = "aegisrag-super-secret-enterprise-signing-key-change-in-prod-2026"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_ENV), str(_BACKEND_ENV), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AegisRAG Enterprise"
    APP_VERSION: str = "1.2.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # Demo Mode & Compliance Controls
    ENABLE_DEMO_MODE: bool = True
    PII_REDACTION_ENABLED: bool = True
    AUDIT_LOG_RETENTION_DAYS: int = 90
    MAX_UPLOAD_SIZE_MB: int = 15

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_AUTH_PER_MIN: int = 30
    RATE_LIMIT_QUERY_PER_MIN: int = 60

    # Security & JWT
    JWT_SECRET_KEY: str = INSECURE_DEFAULT_JWT_SECRET
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_PATH: str = "./data/aegisrag.db"

    # Vector Store Provider: "local" | "pinecone" | "supabase"
    VECTOR_STORE_PROVIDER: Literal["local", "pinecone", "supabase"] = "local"

    # Pinecone Configuration
    PINECONE_API_KEY: str = ""
    PINECONE_INDEX_HOST: str = ""
    PINECONE_INDEX_NAME: str = "aegisrag-enterprise"

    # Supabase pgvector Configuration
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_RPC_FUNCTION: str = "match_document_chunks"

    # LLM Provider Selection:
    #   "auto"          -> OpenAI-Compatible (EU/Ollama/vLLM) > Gemini > OpenAI > Local Extractive
    #   "openai_compat" -> Force self-hosted / EU OpenAI-compatible endpoint (Ollama, vLLM, Mistral EU, Azure EU)
    #   "gemini"        -> Google Gemini
    #   "openai"        -> OpenAI
    #   "local"         -> Zero-external-call offline grounded synthesizer
    LLM_PROVIDER: Literal["auto", "openai_compat", "gemini", "openai", "local"] = "auto"

    # EU / Self-Hosted OpenAI-Compatible Provider (Ollama, vLLM, Mistral EU, Azure OpenAI Frankfurt)
    OPENAI_COMPAT_BASE_URL: str = ""
    OPENAI_COMPAT_API_KEY: str = ""
    OPENAI_COMPAT_CHAT_MODEL: str = "mistral-small-latest"
    OPENAI_COMPAT_EMBEDDING_MODEL: str = ""
    OPENAI_COMPAT_REGION_LABEL: str = "EU / Self-Hosted"

    # Google Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_CHAT_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"

    # OpenAI (Optional Fallback)
    OPENAI_API_KEY: str = ""
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    EMBEDDING_DIMENSION: int = 384

    # Hybrid Retrieval Defaults
    DEFAULT_HYBRID_ALPHA: float = 0.6  # Weight for dense vs BM25 in RRF
    RRF_K: int = 60
    DEFAULT_TOP_K: int = 5
    CHUNK_SIZE: int = 700
    CHUNK_OVERLAP: int = 120

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
    CORS_ORIGIN_REGEX: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return max(1, self.MAX_UPLOAD_SIZE_MB) * 1024 * 1024

    @property
    def active_data_residency(self) -> str:
        """Describes active inference data residency for DSGVO/GDPR transparency."""
        mode = self.LLM_PROVIDER
        if mode == "local":
            return "Local Offline (Zero External Data Transfer)"
        if (mode in ("auto", "openai_compat")) and self.OPENAI_COMPAT_BASE_URL:
            host = (urlparse(self.OPENAI_COMPAT_BASE_URL).hostname or "").lower()
            if host in ("localhost", "127.0.0.1", "ollama", "vllm", "host.docker.internal") or host.startswith(
                ("10.", "192.168.", "172.")
            ):
                return f"On-Prem / Local VPC ({host} — Zero External Transfer)"
            return f"{self.OPENAI_COMPAT_REGION_LABEL} ({host})"
        if (mode in ("auto", "gemini")) and self.GEMINI_API_KEY:
            return "Cloud API (Google Gemini)"
        if (mode in ("auto", "openai")) and self.OPENAI_API_KEY:
            return "Cloud API (OpenAI)"
        return "Local Offline (Zero External Data Transfer)"

    def validate_production_security(self) -> None:
        """Fails fast on insecure secret configuration when ENVIRONMENT=production."""
        if self.ENVIRONMENT.lower() == "production":
            if (
                not self.JWT_SECRET_KEY
                or self.JWT_SECRET_KEY == INSECURE_DEFAULT_JWT_SECRET
                or len(self.JWT_SECRET_KEY) < 32
            ):
                raise RuntimeError(
                    "Refusing to start in production with default or weak JWT_SECRET_KEY "
                    "(must be >= 32 characters and not the default development secret)."
                )


@lru_cache
def get_settings() -> Settings:
    return Settings()
