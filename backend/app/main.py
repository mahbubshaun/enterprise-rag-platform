from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import analytics, auth, chat, documents, evaluations, query
from app.core.config import get_settings
from app.core.database import init_db
from app.core.logging_config import configure_logging, get_logger
from app.services.embeddings import EmbeddingService
from app.services.rag_pipeline import RAGPipeline
from app.services.seed import seed_demo_data
from app.services.vector_store import get_vector_store

logger = get_logger("main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    settings.validate_production_security()
    init_db()
    if settings.ENABLE_DEMO_MODE:
        seed_demo_data()
        logger.info("startup_complete demo_mode=true env=%s", settings.ENVIRONMENT)
    else:
        logger.info("startup_complete demo_mode=false env=%s", settings.ENVIRONMENT)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    settings.validate_production_security()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Multi-Tenant Enterprise RAG & Document Intelligence Platform featuring "
            "JWT RBAC Authentication, EU/Self-Hosted OpenAI-Compatible & Cloud LLMs, "
            "German/English Hybrid BM25 + Dense Reciprocal Rank Fusion, URL Auto-Ingestion, "
            "SSE Streaming, and Automated Faithfulness Evaluation."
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
        expose_headers=["X-Total-Count", "X-Request-ID"],
    )

    @app.middleware("http")
    async def request_context_and_security_headers(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or f"req_{uuid.uuid4().hex[:12]}"
        t0 = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        if request.url.path != "/api/health":
            logger.info(
                "http_request id=%s method=%s path=%s status=%d latency_ms=%.2f",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
                elapsed_ms,
            )
        return response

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
    def health_check() -> dict[str, str | bool]:
        live_settings = get_settings()
        return {
            "status": "healthy",
            "service": live_settings.APP_NAME,
            "version": live_settings.APP_VERSION,
            "vector_provider": get_vector_store().provider_name,
            "embedding_model": EmbeddingService().active_model_name,
            "llm_model": RAGPipeline().active_llm_name,
            "data_residency": live_settings.active_data_residency,
            "demo_mode": live_settings.ENABLE_DEMO_MODE,
            "pii_redaction": live_settings.PII_REDACTION_ENABLED,
        }

    return app


app = create_app()
