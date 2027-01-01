from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analytics, auth, chat, documents, evaluations, query
from app.core.config import get_settings
from app.core.database import init_db
from app.services.embeddings import EmbeddingService
from app.services.seed import seed_demo_data
from app.services.vector_store import get_vector_store


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    seed_demo_data()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Multi-Tenant Enterprise RAG & Document Intelligence Platform featuring "
            "JWT RBAC Authentication, Pinecone/Supabase pgvector Metadata Filtering, "
            "and Hybrid BM25 + Dense Reciprocal Rank Fusion."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=settings.CORS_ORIGIN_REGEX or None,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Total-Count"],
    )

    app.include_router(auth.router)
    app.include_router(documents.router)
    app.include_router(query.router)
    app.include_router(chat.router)
    app.include_router(evaluations.router)
    app.include_router(analytics.router)

    @app.get("/", tags=["System"])
    def root() -> dict[str, str]:
        return {
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "status": "online",
            "docs": "/docs",
            "health": "/api/health",
        }

    @app.get("/api/health", tags=["System"])
    def health_check() -> dict[str, str]:
        return {
            "status": "healthy",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "vector_provider": get_vector_store().provider_name,
            "embedding_model": EmbeddingService().active_model_name,
        }

    return app


app = create_app()

