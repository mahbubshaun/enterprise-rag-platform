from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
_BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(_ROOT_ENV), str(_BACKEND_ENV), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AegisRAG Enterprise"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    # Security & JWT
    JWT_SECRET_KEY: str = "aegisrag-super-secret-enterprise-signing-key-change-in-prod-2026"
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

    # Embeddings & LLM Configuration (Google Gemini primary, OpenAI optional fallback)
    GEMINI_API_KEY: str = ""
    GEMINI_CHAT_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"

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


@lru_cache
def get_settings() -> Settings:
    return Settings()

