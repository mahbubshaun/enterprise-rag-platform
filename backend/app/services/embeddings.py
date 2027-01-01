from __future__ import annotations

import hashlib
import math
import re
import time
from typing import Sequence

import httpx
import numpy as np

from app.core.config import get_settings
from app.core.logging_config import get_logger

logger = get_logger("embeddings")

# Full Unicode word tokenizer preserving German umlauts & Eszett (ä, ö, ü, ß) and European diacritics
TOKEN_RE = re.compile(r"\w+", re.UNICODE)

# Lightweight bilingual (EN + DE) semantic synonym expansion for deterministic offline dense vectors
SEMANTIC_CLUSTERS: dict[str, str] = {
    # Compliance & DSGVO/GDPR
    "soc2": "compliance_security",
    "hipaa": "compliance_security",
    "gdpr": "compliance_security",
    "dsgvo": "compliance_security",
    "datenschutz": "compliance_security",
    "datenschutzrichtlinie": "compliance_security",
    "auftragsverarbeitung": "compliance_security",
    "avv": "compliance_security",
    "iso27001": "compliance_security",
    "iso9001": "compliance_security",
    "bsi": "compliance_security",
    "audit": "compliance_security",
    "löschfrist": "compliance_security",
    "aufbewahrung": "compliance_security",
    # Cryptography & Security
    "encryption": "security_crypto",
    "verschlüsselung": "security_crypto",
    "aes256": "security_crypto",
    "tls": "security_crypto",
    "schlüssel": "security_crypto",
    # Identity & Access
    "jwt": "auth_identity",
    "oauth": "auth_identity",
    "sso": "auth_identity",
    "rbac": "auth_identity",
    "mfa": "auth_identity",
    "zugriff": "auth_identity",
    "berechtigung": "auth_identity",
    # Finance & Contracts
    "revenue": "finance_metrics",
    "arr": "finance_metrics",
    "ebitda": "finance_metrics",
    "margin": "finance_metrics",
    "churn": "finance_metrics",
    "retention": "finance_metrics",
    "vertrag": "finance_metrics",
    "verträge": "finance_metrics",
    "wartungsvertrag": "finance_metrics",
    "wartungsverträge": "finance_metrics",
    "jahresgebühr": "finance_metrics",
    "kündigungsfrist": "finance_metrics",
    "rechnung": "finance_metrics",
    # Reliability, SLA & Industrial Maintenance
    "sla": "operations_reliability",
    "uptime": "operations_reliability",
    "latency": "operations_reliability",
    "failover": "operations_reliability",
    "rto": "operations_reliability",
    "rpo": "operations_reliability",
    "störung": "operations_reliability",
    "störungscode": "operations_reliability",
    "wartung": "operations_reliability",
    "wartungsintervall": "operations_reliability",
    "reaktionszeit": "operations_reliability",
    "notabschaltung": "operations_reliability",
    "ersatzteil": "operations_reliability",
    "ersatzteile": "operations_reliability",
    "reklamation": "operations_reliability",
    "gewährleistung": "operations_reliability",
    # BioTech
    "clinical": "biotech_research",
    "trial": "biotech_research",
    "fda": "biotech_research",
    "assay": "biotech_research",
    "compound": "biotech_research",
    "dosage": "biotech_research",
    # Database Infra
    "postgres": "database_infra",
    "sql": "database_infra",
    "table": "database_infra",
    "schema": "database_infra",
    "pgvector": "database_infra",
    "pinecone": "database_infra",
}


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text)]


class EmbeddingService:
    """
    Multi-provider embedding service supporting EU/self-hosted, cloud, and zero-config local modes:
    1. OpenAI-Compatible EU / Self-Hosted (Ollama, vLLM, Mistral EU, Azure EU) when
       OPENAI_COMPAT_BASE_URL + OPENAI_COMPAT_EMBEDDING_MODEL are configured.
    2. Google Gemini (`gemini-embedding-001`) when GEMINI_API_KEY is configured.
    3. OpenAI (`text-embedding-3-small`) when OPENAI_API_KEY is configured.
    4. Offline Fallback: Deterministic 384-dim bilingual (EN/DE) hash-projection dense embedder
       so the platform works out-of-the-box with zero external API keys required.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.last_fallback_warning: str | None = None

    @property
    def active_model_name(self) -> str:
        mode = self.settings.LLM_PROVIDER
        if mode == "local":
            return "local-dense-semantic-384d"
        if (
            mode in ("auto", "openai_compat")
            and self.settings.OPENAI_COMPAT_BASE_URL
            and self.settings.OPENAI_COMPAT_EMBEDDING_MODEL
        ):
            return self.settings.OPENAI_COMPAT_EMBEDDING_MODEL
        if mode in ("auto", "gemini") and self.settings.GEMINI_API_KEY:
            return self.settings.GEMINI_EMBEDDING_MODEL
        if mode in ("auto", "openai") and self.settings.OPENAI_API_KEY:
            return self.settings.OPENAI_EMBEDDING_MODEL
        return "local-dense-semantic-384d"

    def embed_texts(
        self,
        texts: Sequence[str],
        task_type: str = "RETRIEVAL_DOCUMENT",
    ) -> list[list[float]]:
        self.last_fallback_warning = None
        if not texts:
            return []

        mode = self.settings.LLM_PROVIDER
        if mode == "local":
            return [self._embed_local(t) for t in texts]

        if (
            mode in ("auto", "openai_compat")
            and self.settings.OPENAI_COMPAT_BASE_URL
            and self.settings.OPENAI_COMPAT_EMBEDDING_MODEL
        ):
            try:
                return self._embed_openai_compat(texts)
            except Exception as exc:
                self.last_fallback_warning = (
                    f"OpenAI-compatible embedding provider failed ({type(exc).__name__}); fell back to local embeddings."
                )
                logger.warning("embedding_fallback provider=openai_compat error=%s", exc)

        if mode in ("auto", "gemini") and self.settings.GEMINI_API_KEY:
            try:
                return self._embed_gemini(texts, task_type=task_type)
            except Exception as exc:
                self.last_fallback_warning = (
                    f"Gemini embedding provider failed ({type(exc).__name__}); fell back to local embeddings."
                )
                logger.warning("embedding_fallback provider=gemini error=%s", exc)

        if mode in ("auto", "openai") and self.settings.OPENAI_API_KEY:
            try:
                return self._embed_openai(texts)
            except Exception as exc:
                self.last_fallback_warning = (
                    f"OpenAI embedding provider failed ({type(exc).__name__}); fell back to local embeddings."
                )
                logger.warning("embedding_fallback provider=openai error=%s", exc)

        return [self._embed_local(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text], task_type="RETRIEVAL_QUERY")[0]

    def _embed_openai_compat(self, texts: Sequence[str]) -> list[list[float]]:
        base = self.settings.OPENAI_COMPAT_BASE_URL.rstrip("/")
        url = f"{base}/embeddings" if not base.endswith("/embeddings") else base
        headers = {"Content-Type": "application/json"}
        if self.settings.OPENAI_COMPAT_API_KEY:
            headers["Authorization"] = f"Bearer {self.settings.OPENAI_COMPAT_API_KEY}"
        payload = {
            "model": self.settings.OPENAI_COMPAT_EMBEDDING_MODEL,
            "input": list(texts),
        }
        with httpx.Client(timeout=25.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()["data"]
            data.sort(key=lambda item: item["index"])
            return [item["embedding"] for item in data]

    def _embed_gemini(
        self,
        texts: Sequence[str],
        task_type: str = "RETRIEVAL_DOCUMENT",
    ) -> list[list[float]]:
        model = self.settings.GEMINI_EMBEDDING_MODEL
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
            f"?key={self.settings.GEMINI_API_KEY}"
        )
        all_embeddings: list[list[float]] = []
        batch_size = 100

        with httpx.Client(timeout=30.0) as client:
            for start in range(0, len(texts), batch_size):
                batch = texts[start : start + batch_size]
                requests_payload = [
                    {
                        "model": f"models/{model}",
                        "content": {"parts": [{"text": t}]},
                        "taskType": task_type,
                        "outputDimensionality": self.settings.EMBEDDING_DIMENSION,
                    }
                    for t in batch
                ]
                resp = None
                for attempt in range(3):
                    resp = client.post(url, json={"requests": requests_payload})
                    if resp.status_code in (429, 503) and attempt < 2:
                        time.sleep(2.0 * (attempt + 1))
                        continue
                    resp.raise_for_status()
                    break
                assert resp is not None
                items = resp.json().get("embeddings", [])
                for item in items:
                    all_embeddings.append(item["values"])

        return all_embeddings

    def _embed_openai(self, texts: Sequence[str]) -> list[list[float]]:
        headers = {
            "Authorization": f"Bearer {self.settings.OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.settings.OPENAI_EMBEDDING_MODEL,
            "input": list(texts),
        }
        with httpx.Client(timeout=20.0) as client:
            resp = client.post("https://api.openai.com/v1/embeddings", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()["data"]
            data.sort(key=lambda item: item["index"])
            return [item["embedding"] for item in data]

    def _embed_local(self, text: str) -> list[float]:
        dim = self.settings.EMBEDDING_DIMENSION
        vec = np.zeros(dim, dtype=np.float32)
        tokens = tokenize(text)
        if not tokens:
            return vec.tolist()

        # 1. Word unigrams with sublinear TF weighting
        counts: dict[str, int] = {}
        for tok in tokens:
            counts[tok] = counts.get(tok, 0) + 1

        for tok, cnt in counts.items():
            weight = 1.0 + math.log(cnt)
            self._project_feature(vec, f"w:{tok}", weight, dim)

            # Stem-like prefix for morphological matching (EN + DE compounds)
            if len(tok) >= 5:
                self._project_feature(vec, f"p:{tok[:5]}", weight * 0.65, dim)

            # Character trigrams for fuzzy/subword & German compound-word similarity
            if len(tok) >= 4:
                for i in range(len(tok) - 2):
                    self._project_feature(vec, f"c:{tok[i:i+3]}", weight * 0.25, dim)

            # Domain semantic cluster projection
            cluster = SEMANTIC_CLUSTERS.get(tok)
            if cluster:
                self._project_feature(vec, f"s:{cluster}", weight * 1.35, dim)

        # 2. Bigrams for phrase awareness
        for i in range(len(tokens) - 1):
            self._project_feature(vec, f"b:{tokens[i]}_{tokens[i+1]}", 0.75, dim)

        norm = float(np.linalg.norm(vec))
        if norm > 0.0:
            vec /= norm
        return vec.tolist()

    @staticmethod
    def _project_feature(vec: np.ndarray, feature: str, weight: float, dim: int) -> None:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little")
        idx = val % dim
        sign = 1.0 if ((val >> 16) & 1) == 0 else -1.0
        vec[idx] += sign * weight
