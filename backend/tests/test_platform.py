from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient

# Configure isolated temporary database before importing app
_tmp_dir = tempfile.mkdtemp(prefix="aegisrag_test_")
os.environ["DATABASE_PATH"] = os.path.join(_tmp_dir, "test_aegisrag.db")
os.environ["VECTOR_STORE_PROVIDER"] = "local"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str = "DemoPassword123!") -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_health_and_demo_tenants(client: TestClient):
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["status"] == "online"
    assert root.json()["health"] == "/api/health"

    h = client.get("/api/health")
    assert h.status_code == 200
    h_json = h.json()
    assert h_json["status"] == "healthy"
    assert "data_residency" in h_json
    assert h.headers.get("x-request-id")
    assert h.headers.get("x-content-type-options") == "nosniff"
    assert h.headers.get("x-frame-options") == "DENY"

    demos = client.get("/api/auth/demo-tenants")
    assert demos.status_code == 200
    data = demos.json()
    assert len(data) == 3
    slugs = {d["tenant_slug"] for d in data}
    assert slugs == {"acme-fintech", "vanguard-biolabs", "alpenwerk-gmbh"}


def test_cors_origin_regex_allows_vercel_deployments(monkeypatch):
    from app.core.config import get_settings
    from app.main import create_app

    monkeypatch.setenv("CORS_ORIGIN_REGEX", r"^https://(aegisrag|enterprise-rag)[a-z0-9-]*\.vercel\.app$")
    get_settings.cache_clear()
    try:
        test_app = create_app()
        with TestClient(test_app) as c:
            ok_origin = "https://aegisrag-enterprise.vercel.app"
            resp = c.options(
                "/api/health",
                headers={
                    "Origin": ok_origin,
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert resp.status_code == 200
            assert resp.headers.get("access-control-allow-origin") == ok_origin

            blocked = c.options(
                "/api/health",
                headers={
                    "Origin": "https://untrusted-site.vercel.app",
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert blocked.headers.get("access-control-allow-origin") is None
    finally:
        monkeypatch.delenv("CORS_ORIGIN_REGEX", raising=False)
        get_settings.cache_clear()


def test_jwt_auth_required(client: TestClient):
    assert client.get("/api/documents").status_code == 401
    assert client.post("/api/query", json={"query": "SOC2 encryption"}).status_code == 401


def test_strict_multi_tenant_isolation(client: TestClient):
    acme_auth = _login(client, "sarah.chen@acmefintech.io")
    bio_auth = _login(client, "dr.marcus.vance@vanguardbio.org")

    acme_headers = {"Authorization": f"Bearer {acme_auth['access_token']}"}
    bio_headers = {"Authorization": f"Bearer {bio_auth['access_token']}"}

    # Acme lists only Acme documents
    acme_docs = client.get("/api/documents", headers=acme_headers).json()
    bio_docs = client.get("/api/documents", headers=bio_headers).json()
    assert len(acme_docs) >= 3
    assert len(bio_docs) >= 3

    acme_ids = {d["id"] for d in acme_docs}
    bio_ids = {d["id"] for d in bio_docs}
    assert acme_ids.isdisjoint(bio_ids)

    # Acme cannot inspect or delete Vanguard BioLabs' document
    bio_doc_id = bio_docs[0]["id"]
    assert client.get(f"/api/documents/{bio_doc_id}/chunks", headers=acme_headers).status_code == 404
    assert client.delete(f"/api/documents/{bio_doc_id}", headers=acme_headers).status_code == 404

    # Acme querying for Vanguard's secret compound VB-774 must NOT return Vanguard's docs
    q_resp = client.post(
        "/api/query",
        headers=acme_headers,
        json={"query": "What is the dosage regimen for Compound VB-774?", "search_mode": "hybrid"},
    )
    assert q_resp.status_code == 200
    for cite in q_resp.json()["citations"]:
        assert cite["document_id"] not in bio_ids
        assert "VB-774" not in cite["content"]


def test_hybrid_search_and_metadata_filtering(client: TestClient):
    acme_auth = _login(client, "sarah.chen@acmefintech.io")
    headers = {"Authorization": f"Bearer {acme_auth['access_token']}"}

    # Exact identifier + semantic query: CB-409 circuit breaker failover
    resp = client.post(
        "/api/query",
        headers=headers,
        json={
            "query": "What triggers circuit breaker error code CB-409?",
            "search_mode": "hybrid",
            "hybrid_alpha": 0.6,
            "top_k": 3,
            "filters": {"source_type": "notion"},
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["citations"]) >= 1
    assert all(c["source_type"] == "notion" for c in body["citations"])
    assert "CB-409" in body["citations"][0]["content"]
    assert body["citations"][0]["bm25_score"] > 0
    assert body["citations"][0]["rrf_score"] > 0

    # Compare endpoint returns BM25, Dense, and Hybrid side-by-side
    cmp = client.post(
        "/api/query/compare",
        headers=headers,
        json={"query": "AES-256-GCM encryption KMS rotation", "top_k": 3},
    )
    assert cmp.status_code == 200
    cmp_data = cmp.json()
    assert len(cmp_data["hybrid_top"]) >= 1
    assert len(cmp_data["bm25_top"]) >= 1
    assert len(cmp_data["dense_top"]) >= 1


def test_register_new_tenant_ingest_and_query(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={
            "organization_name": "Helios Aerospace",
            "full_name": "Elena Rostova",
            "email": "elena@heliosaero.com",
            "password": "StrongPassword99!",
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Brand new tenant has 0 documents (strict isolation)
    assert client.get("/api/documents", headers=headers).json() == []

    # Import Notion page
    notion_resp = client.post(
        "/api/documents/notion",
        headers=headers,
        json={
            "title": "Orbital Telemetry Protocol",
            "content": "Satellite telemetry packets use Ka-band 32GHz downlinks with Reed-Solomon FEC and 12ms jitter tolerance.",
            "department": "Engineering",
            "confidentiality": "Confidential",
            "tags": ["telemetry", "ka-band"],
        },
    )
    assert notion_resp.status_code == 201

    # Import SQL DB Dump
    db_resp = client.post(
        "/api/documents/db-dump",
        headers=headers,
        json={
            "title": "Launch Manifest DB",
            "format": "csv",
            "content": "mission_id,vehicle,payload_kg,launch_site\nHL-101,Valkyrie-9,4200,Vandenberg\n",
            "department": "Operations",
            "confidentiality": "Restricted",
            "tags": ["manifest"],
        },
    )
    assert db_resp.status_code == 201

    # Query with metadata filter
    q = client.post(
        "/api/query",
        headers=headers,
        json={
            "query": "What payload weight does Valkyrie-9 carry on mission HL-101?",
            "filters": {"source_type": "db_dump"},
        },
    )
    assert q.status_code == 200
    assert "4200" in q.json()["answer"]

    # Audit log & analytics populated
    overview = client.get("/api/analytics/overview", headers=headers).json()
    assert overview["total_documents"] == 2
    assert overview["total_queries"] == 1


def test_production_chatbot_multiturn_and_isolation(client: TestClient):
    acme_auth = _login(client, "sarah.chen@acmefintech.io")
    bio_auth = _login(client, "dr.marcus.vance@vanguardbio.org")

    acme_headers = {"Authorization": f"Bearer {acme_auth['access_token']}"}
    bio_headers = {"Authorization": f"Bearer {bio_auth['access_token']}"}

    # Create a chat session as Acme
    sess = client.post("/api/chat/sessions", headers=acme_headers, json={})
    assert sess.status_code == 201
    session_id = sess.json()["id"]

    # Turn 0: Conversational greeting should respond immediately without RAG citations
    t0 = client.post(
        f"/api/chat/sessions/{session_id}/messages",
        headers=acme_headers,
        json={"message": "hi"},
    )
    assert t0.status_code == 200
    t0_data = t0.json()
    assert t0_data["assistant_message"]["citations"] == []
    assert t0_data["assistant_message"]["metadata"]["provider"] == "conversational-router"
    assert "AegisRAG" in t0_data["assistant_message"]["content"]

    # Turn 1: Ask about circuit breaker CB-409
    t1 = client.post(
        f"/api/chat/sessions/{session_id}/messages",
        headers=acme_headers,
        json={"message": "What triggers circuit breaker CB-409?"},
    )
    assert t1.status_code == 200
    t1_data = t1.json()
    assert "CB-409" in t1_data["assistant_message"]["content"] or any(
        "CB-409" in c["content"] for c in t1_data["assistant_message"]["citations"]
    )
    assert t1_data["session_title"] != "New Conversation"

    # Turn 2: Follow-up question relying on conversational context
    t2 = client.post(
        f"/api/chat/sessions/{session_id}/messages",
        headers=acme_headers,
        json={"message": "How fast does it reroute?"},
    )
    assert t2.status_code == 200
    t2_data = t2.json()
    assert "context:" in t2_data["effective_query"]
    assert len(t2_data["assistant_message"]["citations"]) >= 1

    # Verify history persisted (6 messages: 3 user + 3 assistant)
    history = client.get(f"/api/chat/sessions/{session_id}/messages", headers=acme_headers).json()
    assert len(history) == 6

    # Strict cross-tenant isolation: Vanguard BioLabs cannot read or post to Acme's chat session
    assert client.get(f"/api/chat/sessions/{session_id}/messages", headers=bio_headers).status_code == 404
    assert (
        client.post(
            f"/api/chat/sessions/{session_id}/messages",
            headers=bio_headers,
            json={"message": "Steal Acme chat"},
        ).status_code
        == 404
    )


def test_gemini_provider_integration(monkeypatch):
    """Verifies Gemini is prioritized for both chat synthesis and embeddings when GEMINI_API_KEY is set."""
    from unittest.mock import MagicMock

    from app.core.config import get_settings
    from app.services.embeddings import EmbeddingService
    from app.services.hybrid_search import HybridResult
    from app.services.rag_pipeline import RAGPipeline

    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key-123")
    get_settings.cache_clear()
    try:
        emb_service = EmbeddingService()
        rag = RAGPipeline()
        assert emb_service.active_model_name == "gemini-embedding-001"
        assert rag.active_llm_name == "gemini-2.5-flash"

        # Mock httpx.Client.post for Gemini generateContent
        fake_resp = MagicMock()
        fake_resp.raise_for_status.return_value = None
        fake_resp.json.return_value = {
            "candidates": [
                {"content": {"parts": [{"text": "Circuit breaker CB-409 trips at 1.5% error rate [1]."}]}}
            ]
        }

        class FakeClient:
            def __init__(self, *args, **kwargs):
                pass
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def post(self, url, json=None, **kwargs):
                assert "generativelanguage.googleapis.com" in url
                assert "gemini-2.5-flash:generateContent" in url
                assert "system_instruction" in json
                return fake_resp

        monkeypatch.setattr("app.services.rag_pipeline.httpx.Client", FakeClient)

        sample_hit = HybridResult(
            chunk_id="c1",
            document_id="d1",
            document_title="Runbook",
            filename="runbook.md",
            source_type="notion",
            department="Engineering",
            confidentiality="Internal",
            chunk_index=0,
            content="Circuit breaker CB-409 trips if error rate exceeds 1.5%.",
            metadata={},
            bm25_score=3.5,
            dense_score=0.82,
            rrf_score=0.95,
            bm25_rank=1,
            dense_rank=1,
        )
        answer = rag._generate_answer("What triggers CB-409?", [sample_hit])
        assert "CB-409" in answer
        assert "[1]" in answer
    finally:
        monkeypatch.setenv("GEMINI_API_KEY", "")
        get_settings.cache_clear()


def test_faithfulness_evaluator_detects_grounded_vs_hallucinated():
    """Verifies RAGFaithfulnessEvaluator scores grounded claims high and flags fabricated numbers/citations."""
    from app.services.evaluation import RAGFaithfulnessEvaluator
    from app.services.hybrid_search import HybridResult

    evaluator = RAGFaithfulnessEvaluator()
    hit = HybridResult(
        chunk_id="c_eval_1",
        document_id="d_eval_1",
        document_title="Payment Gateway Runbook",
        filename="runbook.md",
        source_type="notion",
        department="Engineering",
        confidentiality="Internal",
        chunk_index=0,
        content=(
            "If downstream card network error rates exceed 1.5% over a 60-second rolling window, "
            "the circuit breaker trips error code CB-409 and reroutes traffic to Acquirer-B within 800ms."
        ),
        metadata={},
        bm25_score=4.2,
        dense_score=0.88,
        rrf_score=0.96,
        bm25_rank=1,
        dense_rank=1,
    )

    grounded = evaluator.evaluate(
        query="What triggers CB-409 and how fast does failover happen?",
        answer=(
            "- Circuit breaker CB-409 trips when downstream card network error rates exceed 1.5% "
            "and reroutes traffic to Acquirer-B within 800ms [1]."
        ),
        results=[hit],
    )
    assert grounded["faithfulness_score"] >= 0.75
    assert grounded["citation_coverage"] == 1.0
    assert grounded["hallucination_risk"] == "low"
    assert grounded["invalid_citations"] == []
    assert grounded["supported_claims"] == 1

    hallucinated = evaluator.evaluate(
        query="What triggers CB-409 and how fast does failover happen?",
        answer=(
            "- Circuit breaker ZX-999 trips at 95% CPU load and takes 45 minutes to reboot the mainframe [9]."
        ),
        results=[hit],
    )
    assert hallucinated["faithfulness_score"] < grounded["faithfulness_score"]
    assert hallucinated["invalid_citations"] == [9]
    assert hallucinated["hallucination_risk"] in ("medium", "high")
    assert len(hallucinated["warnings"]) >= 1


def test_eval_suite_runs_mode_comparison_and_tenant_isolation(client: TestClient):
    acme_auth = _login(client, "sarah.chen@acmefintech.io")
    bio_auth = _login(client, "dr.marcus.vance@vanguardbio.org")

    acme_headers = {"Authorization": f"Bearer {acme_auth['access_token']}"}
    bio_headers = {"Authorization": f"Bearer {bio_auth['access_token']}"}

    # 1. Real-time faithfulness report is returned on /api/query
    q_resp = client.post(
        "/api/query",
        headers=acme_headers,
        json={"query": "What triggers circuit breaker CB-409?", "search_mode": "hybrid", "top_k": 3},
    )
    assert q_resp.status_code == 200
    eval_rep = q_resp.json()["evaluation"]
    assert eval_rep is not None
    assert 0.0 <= eval_rep["faithfulness_score"] <= 1.0
    assert eval_rep["citation_coverage"] > 0.0
    assert eval_rep["hallucination_risk"] in ("low", "medium", "high")

    # 2. Pre-seeded Golden QA datasets exist and are strictly isolated per tenant
    acme_cases = client.get("/api/evaluations/cases", headers=acme_headers).json()
    bio_cases = client.get("/api/evaluations/cases", headers=bio_headers).json()
    assert len(acme_cases) >= 4
    assert len(bio_cases) >= 4
    assert {c["id"] for c in acme_cases}.isdisjoint({c["id"] for c in bio_cases})

    # Acme cannot delete Vanguard's eval case
    assert client.delete(f"/api/evaluations/cases/{bio_cases[0]['id']}", headers=acme_headers).status_code == 404

    # 3. Create & delete custom test case
    created = client.post(
        "/api/evaluations/cases",
        headers=acme_headers,
        json={
            "question": "Which day of the month are database failover drills executed?",
            "expected_answer": "Database failover drills are executed on the first Tuesday of every month.",
            "expected_keywords": ["Tuesday", "month"],
            "expected_source_type": "notion",
            "expected_document_title": "Payment Gateway",
        },
    )
    assert created.status_code == 201, created.text
    created_id = created.json()["id"]

    # 4. Run Automated Eval Suite in hybrid mode
    run_resp = client.post(
        "/api/evaluations/runs",
        headers=acme_headers,
        json={"search_mode": "hybrid", "hybrid_alpha": 0.6, "top_k": 4},
    )
    assert run_resp.status_code == 201, run_resp.text
    run_data = run_resp.json()
    assert run_data["total_cases"] == len(acme_cases) + 1
    assert run_data["avg_faithfulness"] >= 0.6
    assert run_data["pass_rate"] >= 0.6
    assert len(run_data["results"]) == run_data["total_cases"]

    # Vanguard cannot inspect or delete Acme's eval run
    run_id = run_data["id"]
    assert client.get(f"/api/evaluations/runs/{run_id}", headers=bio_headers).status_code == 404
    assert client.delete(f"/api/evaluations/runs/{run_id}", headers=bio_headers).status_code == 404

    # 5. Run 3-mode comparison benchmark (BM25 vs Dense vs Hybrid)
    cmp_resp = client.post(
        "/api/evaluations/compare-modes",
        headers=acme_headers,
        json={"hybrid_alpha": 0.6, "top_k": 4},
    )
    assert cmp_resp.status_code == 200, cmp_resp.text
    cmp_data = cmp_resp.json()
    assert len(cmp_data["modes"]) == 3
    assert {m["search_mode"] for m in cmp_data["modes"]} == {"bm25", "dense", "hybrid"}
    assert cmp_data["winner_mode"] in ("bm25", "dense", "hybrid")

    # 6. Analytics overview reflects completed eval runs
    overview = client.get("/api/analytics/overview", headers=acme_headers).json()
    assert overview["total_eval_runs"] >= 4
    assert overview["avg_eval_faithfulness"] > 0.0

    # Clean up custom case
    assert client.delete(f"/api/evaluations/cases/{created_id}", headers=acme_headers).status_code == 200


def test_document_chunks_pagination_and_search(client: TestClient):
    acme_auth = _login(client, "sarah.chen@acmefintech.io")
    headers = {"Authorization": f"Bearer {acme_auth['access_token']}"}

    # Ingest a large multi-chunk Notion document (~12+ chunks)
    sections = [
        f"Section {i}: Enterprise ledger reconciliation record REF-{i:04d} with audit checkpoint alpha-{i}."
        + (" Standardized compliance verification details for multi-tenant ledger settlement." * 6)
        for i in range(15)
    ]
    created = client.post(
        "/api/documents/notion",
        headers=headers,
        json={
            "title": "Large Paginated Ledger Spec",
            "content": "\n\n".join(sections),
            "department": "Finance",
            "confidentiality": "Internal",
            "tags": ["pagination-test"],
        },
    )
    assert created.status_code == 201, created.text
    doc = created.json()
    assert doc["chunk_count"] >= 10

    # Page 1: limit=5, offset=0
    p1 = client.get(f"/api/documents/{doc['id']}/chunks?limit=5&offset=0", headers=headers)
    assert p1.status_code == 200
    assert int(p1.headers["x-total-count"]) == doc["chunk_count"]
    p1_items = p1.json()
    assert len(p1_items) == 5
    assert [c["chunk_index"] for c in p1_items] == [0, 1, 2, 3, 4]

    # Page 2: limit=5, offset=5
    p2 = client.get(f"/api/documents/{doc['id']}/chunks?limit=5&offset=5", headers=headers)
    assert p2.status_code == 200
    p2_items = p2.json()
    assert len(p2_items) == 5
    assert [c["chunk_index"] for c in p2_items] == [5, 6, 7, 8, 9]

    # Server-side keyword search inside chunks
    search_resp = client.get(f"/api/documents/{doc['id']}/chunks?limit=25&offset=0&q=REF-0012", headers=headers)
    assert search_resp.status_code == 200
    search_items = search_resp.json()
    assert int(search_resp.headers["x-total-count"]) >= 1
    assert any("REF-0012" in c["content"] for c in search_items)

    # Clean up test document
    assert client.delete(f"/api/documents/{doc['id']}", headers=headers).status_code == 200


def test_faithfulness_evaluator_scores_paraphrased_llm_high_and_catches_subtle_number_hallucination():
    """Verifies natural LLM paraphrases score >= 0.85 (low risk) while wrong numbers on the same topic are still caught."""
    from app.services.evaluation import RAGFaithfulnessEvaluator
    from app.services.hybrid_search import HybridResult

    evaluator = RAGFaithfulnessEvaluator()
    hit1 = HybridResult(
        chunk_id="c_inc_1",
        document_id="d_inc_1",
        document_title="Notion: Postmortem INC-2026-041 — EU SEPA Clearing Latency Spike",
        filename="notion_postmortem_inc_2026_041.md",
        source_type="notion",
        department="Engineering",
        confidentiality="Internal",
        chunk_index=0,
        content=(
            "On November 14, 2026 at 09:12 UTC, incident INC-2026-041 caused EU SEPA P99 settlement latency in "
            "eu-central-1 to spike from 42ms to 1,840ms for 11 minutes, affecting 3.2% of clearing batches with zero lost transactions. "
            "The root cause was a reconciliation job opening 460 direct PostgreSQL connections during peak European market open, "
            "exhausting RDS max_connections (500) and queueing real-time authorization writes."
        ),
        metadata={},
        bm25_score=5.0,
        dense_score=0.90,
        rrf_score=0.98,
        bm25_rank=1,
        dense_rank=1,
    )
    hit2 = HybridResult(
        chunk_id="c_inc_2",
        document_id="d_inc_1",
        document_title="Notion: Postmortem INC-2026-041 — EU SEPA Clearing Latency Spike",
        filename="notion_postmortem_inc_2026_041.md",
        source_type="notion",
        department="Engineering",
        confidentiality="Internal",
        chunk_index=1,
        content=(
            "To permanently resolve INC-2026-041, Engineering deployed PgBouncer in transaction-pooling mode capping "
            "2,000 application client sockets down to 180 persistent database backend connections, routed all batch "
            "reconciliation queries to dedicated read replicas with a 15-second statement_timeout, and added Datadog "
            "saturation alerts at 70% pool utilization to #payments-ops."
        ),
        metadata={},
        bm25_score=4.5,
        dense_score=0.86,
        rrf_score=0.92,
        bm25_rank=2,
        dense_rank=2,
    )

    gemini_paraphrase = (
        "Incident INC-2026-041 was caused by a reconciliation job that opened 460 direct PostgreSQL connections "
        "during the peak European market open [1]. This activity exhausted the RDS maximum connections limit of 500, "
        "which subsequently queued real-time authorization writes and caused the EU SEPA P99 settlement latency in "
        "eu-central-1 to spike from 42ms to 1,840ms for 11 minutes [1]. While 3.2% of clearing batches were affected, "
        "there were zero lost transactions [1].\n\n"
        "To permanently resolve the incident, Engineering implemented the following remediation measures:\n"
        "* Deployed PgBouncer in transaction-pooling mode to cap 2,000 application client sockets down to 180 persistent database backend connections [2].\n"
        "* Routed all batch reconciliation queries to dedicated read replicas equipped with a 15-second statement timeout [2].\n"
        "* Added Datadog saturation alerts at 70% pool utilization directed to `#payments-ops` [2]."
    )

    rep = evaluator.evaluate(
        query="What caused incident INC-2026-041 in EU SEPA clearing and how was it fixed?",
        answer=gemini_paraphrase,
        results=[hit1, hit2],
    )
    assert rep["citation_coverage"] == 1.0
    assert rep["faithfulness_score"] >= 0.85
    assert rep["hallucination_risk"] == "low"
    assert rep["warnings"] == []

    # Subtle numeric hallucination (same topic, fabricated numbers) MUST NOT be marked low risk
    subtle_hallucination = (
        "Incident INC-2026-041 opened 920 PostgreSQL connections and spiked latency to 4,500ms for 45 minutes [1]."
    )
    bad_rep = evaluator.evaluate(
        query="What caused incident INC-2026-041 in EU SEPA clearing?",
        answer=subtle_hallucination,
        results=[hit1, hit2],
    )
    assert bad_rep["hallucination_risk"] != "low"
    assert len(bad_rep["warnings"]) >= 1
    assert any(c["unverified_literals"] for c in bad_rep["claims"])


def test_german_unicode_tokenization_retrieval_and_eval(client: TestClient):
    """Verifies German umlauts/Eszett survive tokenization and AlpenWerk GmbH German queries & evals pass."""
    from app.services.embeddings import tokenize

    tokens = tokenize("Datenschutzmaßnahmen Verträge Störungscode AW-404 Kühlmitteldruck €48.500")
    assert "datenschutzmaßnahmen" in tokens
    assert "verträge" in tokens
    assert "störungscode" in tokens
    assert "kühlmitteldruck" in tokens

    de_auth = _login(client, "lukas.weber@alpenwerk-gmbh.de")
    de_headers = {"Authorization": f"Bearer {de_auth['access_token']}"}

    q = client.post(
        "/api/query",
        headers=de_headers,
        json={
            "query": "Wann wird der Störungscode AW-404 ausgelöst und welches Ersatzteil muss geprüft werden?",
            "search_mode": "hybrid",
            "top_k": 3,
        },
    )
    assert q.status_code == 200, q.text
    body = q.json()
    assert "AW-404" in body["answer"]
    assert "ET-8821" in body["answer"]
    assert body["evaluation"]["faithfulness_score"] >= 0.70

    # Run German Golden QA eval suite
    run = client.post(
        "/api/evaluations/runs",
        headers=de_headers,
        json={"search_mode": "hybrid", "hybrid_alpha": 0.6, "top_k": 4},
    )
    assert run.status_code == 201, run.text
    run_data = run.json()
    assert run_data["total_cases"] >= 4
    assert run_data["pass_rate"] >= 0.75


def test_rbac_enforcement_and_tenant_user_management(client: TestClient):
    """Verifies read-only viewer receives 403 on mutations while owners can provision RBAC users."""
    viewer_auth = _login(client, "pruefer.gast@alpenwerk-gmbh.de")
    viewer_headers = {"Authorization": f"Bearer {viewer_auth['access_token']}"}

    docs = client.get("/api/documents", headers=viewer_headers)
    assert docs.status_code == 200
    doc_id = docs.json()[0]["id"]

    # Viewer is blocked from mutating documents, eval cases, or exporting GDPR bundles
    assert (
        client.post(
            "/api/documents/notion",
            headers=viewer_headers,
            json={"title": "Unauthorized", "content": "Should be rejected by RBAC middleware."},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/documents/{doc_id}", headers=viewer_headers).status_code == 403
    assert (
        client.post(
            "/api/evaluations/cases",
            headers=viewer_headers,
            json={"question": "Blocked?", "expected_answer": "Blocked by viewer RBAC."},
        ).status_code
        == 403
    )
    assert client.get("/api/analytics/gdpr-export", headers=viewer_headers).status_code == 403

    # Owner can provision a new member and export GDPR bundle
    owner_auth = _login(client, "lukas.weber@alpenwerk-gmbh.de")
    owner_headers = {"Authorization": f"Bearer {owner_auth['access_token']}"}

    created_user = client.post(
        "/api/auth/users",
        headers=owner_headers,
        json={
            "full_name": "Stefan Huber",
            "email": "stefan.huber@alpenwerk-gmbh.de",
            "password": "StrongMemberPassword9!",
            "role": "member",
        },
    )
    assert created_user.status_code == 201, created_user.text
    assert created_user.json()["role"] == "member"

    gdpr = client.get("/api/analytics/gdpr-export", headers=owner_headers)
    assert gdpr.status_code == 200
    gdpr_json = gdpr.json()
    assert gdpr_json["schema_version"] == "gdpr-export-v1"
    assert gdpr_json["tenant"]["id"] == "ten_alpenwerk_gmbh"
    assert all("password_hash" not in u for u in gdpr_json["users"])


def test_security_controls_prod_secret_demo_gate_upload_limit_rate_limit_and_pii(client: TestClient, monkeypatch):
    from app.core.config import INSECURE_DEFAULT_JWT_SECRET, Settings, get_settings
    from app.core.logging_config import redact_pii
    from app.core.rate_limit import reset_rate_limits

    # 1. Production refuses insecure default JWT secret
    bad_prod = Settings(ENVIRONMENT="production", JWT_SECRET_KEY=INSECURE_DEFAULT_JWT_SECRET)
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        bad_prod.validate_production_security()

    # 2. PII redaction masks emails and German IBANs
    redacted = redact_pii("Bitte Rechnung an max.mustermann@firma.de und IBAN DE89370400440532013000 senden.")
    assert "max.mustermann@firma.de" not in redacted
    assert "DE89370400440532013000" not in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_IBAN]" in redacted

    # 3. Demo mode gate hides /api/auth/demo-tenants when disabled
    monkeypatch.setenv("ENABLE_DEMO_MODE", "false")
    get_settings.cache_clear()
    try:
        assert client.get("/api/auth/demo-tenants").status_code == 404
    finally:
        monkeypatch.delenv("ENABLE_DEMO_MODE", raising=False)
        get_settings.cache_clear()

    # 4. Upload size cap returns HTTP 413
    acme_auth = _login(client, "sarah.chen@acmefintech.io")
    headers = {"Authorization": f"Bearer {acme_auth['access_token']}"}
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "1")
    get_settings.cache_clear()
    try:
        oversized = b"A" * (1024 * 1024 + 100)
        resp = client.post(
            "/api/documents/upload",
            headers=headers,
            files={"file": ("huge.txt", oversized, "text/plain")},
        )
        assert resp.status_code == 413
    finally:
        monkeypatch.delenv("MAX_UPLOAD_SIZE_MB", raising=False)
        get_settings.cache_clear()

    # 5. Rate limiter returns 429 with Retry-After when threshold exceeded
    reset_rate_limits()
    monkeypatch.setenv("RATE_LIMIT_QUERY_PER_MIN", "2")
    get_settings.cache_clear()
    try:
        for _ in range(2):
            ok = client.post("/api/query", headers=headers, json={"query": "CB-409", "top_k": 2})
            assert ok.status_code == 200
        limited = client.post("/api/query", headers=headers, json={"query": "CB-409", "top_k": 2})
        assert limited.status_code == 429
        assert "retry-after" in limited.headers
    finally:
        monkeypatch.delenv("RATE_LIMIT_QUERY_PER_MIN", raising=False)
        get_settings.cache_clear()
        reset_rate_limits()


def test_eu_openai_compatible_provider_integration(monkeypatch):
    """Verifies self-hosted / EU OpenAI-compatible LLM (Ollama/vLLM/Mistral EU) routing & residency label."""
    from unittest.mock import MagicMock

    from app.core.config import get_settings
    from app.services.hybrid_search import HybridResult
    from app.services.rag_pipeline import RAGPipeline

    monkeypatch.setenv("LLM_PROVIDER", "openai_compat")
    monkeypatch.setenv("OPENAI_COMPAT_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("OPENAI_COMPAT_CHAT_MODEL", "mistral-nemo:12b")
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert "On-Prem" in settings.active_data_residency
        rag = RAGPipeline()
        assert rag.active_llm_name == "mistral-nemo:12b"

        fake_resp = MagicMock()
        fake_resp.raise_for_status.return_value = None
        fake_resp.json.return_value = {
            "choices": [{"message": {"content": "Störungscode AW-404 tritt unter 4,2 bar auf [1]."}}]
        }

        class FakeClient:
            def __init__(self, *args, **kwargs):
                pass
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def post(self, url, headers=None, json=None, **kwargs):
                assert url == "http://localhost:11434/v1/chat/completions"
                assert json["model"] == "mistral-nemo:12b"
                return fake_resp

        monkeypatch.setattr("app.services.rag_pipeline.httpx.Client", FakeClient)
        hit = HybridResult(
            chunk_id="c_de_1",
            document_id="d_de_1",
            document_title="Wartungshandbuch",
            filename="wartung.md",
            source_type="notion",
            department="Engineering",
            confidentiality="Internal",
            chunk_index=0,
            content="Sinkt der Kühlmitteldruck unter 4,2 bar, löst Störungscode AW-404 aus.",
            metadata={},
            bm25_score=4.0,
            dense_score=0.9,
            rrf_score=0.95,
            bm25_rank=1,
            dense_rank=1,
        )
        ans = rag._generate_answer("Wann löst AW-404 aus?", [hit])
        assert "AW-404" in ans
        assert "[1]" in ans
    finally:
        monkeypatch.delenv("LLM_PROVIDER", raising=False)
        monkeypatch.delenv("OPENAI_COMPAT_BASE_URL", raising=False)
        monkeypatch.delenv("OPENAI_COMPAT_CHAT_MODEL", raising=False)
        get_settings.cache_clear()


def test_url_ingestion_ssrf_protection_and_resync(client: TestClient, monkeypatch):
    acme_auth = _login(client, "sarah.chen@acmefintech.io")
    headers = {"Authorization": f"Bearer {acme_auth['access_token']}"}

    # SSRF guard blocks localhost and private/non-http URLs
    for bad_url in ("http://127.0.0.1:8005/api/health", "http://localhost/internal", "file:///etc/passwd"):
        r = client.post("/api/documents/url", headers=headers, json={"url": bad_url})
        assert r.status_code == 400, f"Expected 400 for {bad_url}, got {r.status_code}"

    # Mock public docs fetch and verify ingestion + resync
    call_count = {"n": 0}

    def _fake_fetch(url: str):
        call_count["n"] += 1
        return (
            "Acme Public API Changelog",
            f"API v4.{call_count['n']} introduces instant SEPA settlement webhooks with code WH-900{call_count['n']} and 99.99% delivery SLA.",
        )

    monkeypatch.setattr("app.api.documents.fetch_url_content", _fake_fetch)
    created = client.post(
        "/api/documents/url",
        headers=headers,
        json={"url": "https://docs.example.com/changelog", "department": "Engineering", "tags": ["docs", "api"]},
    )
    assert created.status_code == 201, created.text
    doc = created.json()
    assert doc["source_type"] == "web_url"

    # Re-sync updates content in place
    resynced = client.post(f"/api/documents/{doc['id']}/resync", headers=headers)
    assert resynced.status_code == 200, resynced.text
    new_doc = resynced.json()

    q = client.post(
        "/api/query",
        headers=headers,
        json={"query": "What is webhook code WH-9002?", "filters": {"source_type": "web_url"}},
    )
    assert q.status_code == 200
    assert "WH-9002" in q.json()["answer"]

    assert client.delete(f"/api/documents/{new_doc['id']}", headers=headers).status_code == 200


def test_sse_chat_streaming_and_eval_report_exports(client: TestClient):
    acme_auth = _login(client, "sarah.chen@acmefintech.io")
    headers = {"Authorization": f"Bearer {acme_auth['access_token']}"}

    # 1. SSE streaming chat endpoint emits meta, token, and done events and persists messages
    sess = client.post("/api/chat/sessions", headers=headers, json={}).json()
    stream_resp = client.post(
        f"/api/chat/sessions/{sess['id']}/messages/stream",
        headers=headers,
        json={"message": "What triggers circuit breaker CB-409?", "top_k": 3},
    )
    assert stream_resp.status_code == 200
    assert "text/event-stream" in stream_resp.headers["content-type"]
    raw_sse = stream_resp.text
    assert "event: meta" in raw_sse
    assert "event: token" in raw_sse
    assert "event: done" in raw_sse
    assert "CB-409" in raw_sse

    msgs = client.get(f"/api/chat/sessions/{sess['id']}/messages", headers=headers).json()
    assert len(msgs) == 2

    # 2. Exportable Eval Benchmark reports (CSV, Markdown, JSON)
    run = client.post(
        "/api/evaluations/runs",
        headers=headers,
        json={"search_mode": "hybrid", "top_k": 4},
    ).json()
    run_id = run["id"]

    csv_exp = client.get(f"/api/evaluations/runs/{run_id}/export?format=csv", headers=headers)
    assert csv_exp.status_code == 200
    assert "text/csv" in csv_exp.headers["content-type"]
    assert "faithfulness_score" in csv_exp.text

    md_exp = client.get(f"/api/evaluations/runs/{run_id}/export?format=markdown", headers=headers)
    assert md_exp.status_code == 200
    assert "# RAG Evaluation Benchmark Report" in md_exp.text

    json_exp = client.get(f"/api/evaluations/runs/{run_id}/export?format=json", headers=headers)
    assert json_exp.status_code == 200
    assert json_exp.json()["id"] == run_id




