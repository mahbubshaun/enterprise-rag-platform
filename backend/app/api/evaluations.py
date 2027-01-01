from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.query import _to_retrieved_chunks
from app.core.database import get_db_connection
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.models.schemas import (
    EvalCaseResult,
    EvalModeComparisonRequest,
    EvalModeComparisonResponse,
    EvalModeComparisonRow,
    EvalRunDetail,
    EvalRunRequest,
    EvalRunSummary,
    EvalTestCaseBulkImport,
    EvalTestCaseCreate,
    EvalTestCaseOut,
    FaithfulnessReport,
    RetrievedChunk,
)
from app.services.evaluation import score_eval_case
from app.services.rag_pipeline import RAGPipeline

router = APIRouter(prefix="/api/evaluations", tags=["RAG Faithfulness & Eval Suite"])


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_case(r) -> EvalTestCaseOut:
    return EvalTestCaseOut(
        id=r["id"],
        tenant_id=r["tenant_id"],
        question=r["question"],
        expected_answer=r["expected_answer"],
        expected_keywords=json.loads(r["expected_keywords_json"]),
        expected_source_type=r["expected_source_type"],
        expected_document_title=r["expected_document_title"],
        created_by=r["created_by"],
        created_at=r["created_at"],
    )


def _row_to_run_summary(r) -> EvalRunSummary:
    return EvalRunSummary(
        id=r["id"],
        tenant_id=r["tenant_id"],
        user_email=r["user_email"],
        name=r["name"],
        search_mode=r["search_mode"],
        hybrid_alpha=r["hybrid_alpha"],
        top_k=r["top_k"],
        total_cases=r["total_cases"],
        passed_cases=r["passed_cases"],
        pass_rate=r["pass_rate"],
        avg_faithfulness=r["avg_faithfulness"],
        avg_citation_coverage=r["avg_citation_coverage"],
        avg_answer_relevance=r["avg_answer_relevance"],
        avg_context_recall=r["avg_context_recall"],
        avg_keyword_recall=r["avg_keyword_recall"],
        avg_latency_ms=r["avg_latency_ms"],
        created_at=r["created_at"],
    )


def _execute_suite_run(
    *,
    user: AuthenticatedUser,
    cases: list[EvalTestCaseOut],
    search_mode: Literal["hybrid", "dense", "bm25"],
    hybrid_alpha: float,
    top_k: int,
    run_name: str,
) -> EvalRunDetail:
    pipeline = RAGPipeline()
    case_results: list[EvalCaseResult] = []

    for tc in cases:
        output = pipeline.run(
            tenant_id=user.tenant_id,
            query=tc.question,
            search_mode=search_mode,
            hybrid_alpha=hybrid_alpha,
            top_k=top_k,
            filters=None,
        )
        eval_dict = output.get("evaluation") or {}
        scored = score_eval_case(
            expected_answer=tc.expected_answer,
            expected_keywords=tc.expected_keywords,
            expected_source_type=tc.expected_source_type,
            expected_document_title=tc.expected_document_title,
            generated_answer=output["answer"],
            results=output["results"],
            evaluation=eval_dict,
        )
        citations = _to_retrieved_chunks(output["results"])
        case_results.append(
            EvalCaseResult(
                case_id=tc.id,
                question=tc.question,
                expected_answer=tc.expected_answer,
                generated_answer=output["answer"],
                passed=scored["passed"],
                keyword_recall=scored["keyword_recall"],
                context_recall=scored["context_recall"],
                expected_answer_similarity=scored["expected_answer_similarity"],
                matched_keywords=scored["matched_keywords"],
                missing_keywords=scored["missing_keywords"],
                latency_ms=output["latency_ms"],
                evaluation=FaithfulnessReport(**eval_dict),
                citations=citations,
            )
        )

    total = len(case_results)
    passed_cases = sum(1 for r in case_results if r.passed)
    pass_rate = round(passed_cases / total, 4) if total else 0.0
    avg_faith = round(sum(r.evaluation.faithfulness_score for r in case_results) / total, 4) if total else 0.0
    avg_cite = round(sum(r.evaluation.citation_coverage for r in case_results) / total, 4) if total else 0.0
    avg_rel = round(sum(r.evaluation.answer_relevance for r in case_results) / total, 4) if total else 0.0
    avg_ctx_rec = round(sum(r.context_recall for r in case_results) / total, 4) if total else 0.0
    avg_kw_rec = round(sum(r.keyword_recall for r in case_results) / total, 4) if total else 0.0
    avg_lat = round(sum(r.latency_ms for r in case_results) / total, 2) if total else 0.0

    run_id = f"eval_{uuid.uuid4().hex[:12]}"
    now = _utc_now()

    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO eval_runs (
                id, tenant_id, user_id, user_email, name, search_mode, hybrid_alpha, top_k,
                total_cases, passed_cases, pass_rate, avg_faithfulness, avg_citation_coverage,
                avg_answer_relevance, avg_context_recall, avg_keyword_recall, avg_latency_ms,
                results_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                user.tenant_id,
                user.user_id,
                user.email,
                run_name,
                search_mode,
                hybrid_alpha,
                top_k,
                total,
                passed_cases,
                pass_rate,
                avg_faith,
                avg_cite,
                avg_rel,
                avg_ctx_rec,
                avg_kw_rec,
                avg_lat,
                json.dumps([r.model_dump() for r in case_results]),
                now,
            ),
        )
        conn.execute(
            """
            INSERT INTO audit_logs (id, tenant_id, user_id, user_email, action, resource, metadata_json, latency_ms, created_at)
            VALUES (?, ?, ?, ?, 'EVAL_SUITE_RUN', ?, ?, ?, ?)
            """,
            (
                f"aud_{uuid.uuid4().hex[:12]}",
                user.tenant_id,
                user.user_id,
                user.email,
                f"eval_run:{run_id}",
                json.dumps(
                    {
                        "name": run_name,
                        "search_mode": search_mode,
                        "total_cases": total,
                        "pass_rate": pass_rate,
                        "avg_faithfulness": avg_faith,
                    }
                ),
                avg_lat,
                now,
            ),
        )

    return EvalRunDetail(
        id=run_id,
        tenant_id=user.tenant_id,
        user_email=user.email,
        name=run_name,
        search_mode=search_mode,
        hybrid_alpha=hybrid_alpha,
        top_k=top_k,
        total_cases=total,
        passed_cases=passed_cases,
        pass_rate=pass_rate,
        avg_faithfulness=avg_faith,
        avg_citation_coverage=avg_cite,
        avg_answer_relevance=avg_rel,
        avg_context_recall=avg_ctx_rec,
        avg_keyword_recall=avg_kw_rec,
        avg_latency_ms=avg_lat,
        created_at=now,
        results=case_results,
    )


def _fetch_tenant_cases(tenant_id: str, case_ids: Optional[list[str]] = None) -> list[EvalTestCaseOut]:
    with get_db_connection() as conn:
        if case_ids:
            placeholders = ",".join("?" for _ in case_ids)
            rows = conn.execute(
                f"""
                SELECT * FROM eval_test_cases
                WHERE tenant_id = ? AND id IN ({placeholders})
                ORDER BY created_at ASC
                """,
                [tenant_id, *case_ids],
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM eval_test_cases WHERE tenant_id = ? ORDER BY created_at ASC",
                (tenant_id,),
            ).fetchall()
    return [_row_to_case(r) for r in rows]


@router.get("/cases", response_model=list[EvalTestCaseOut])
def list_eval_cases(
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[EvalTestCaseOut]:
    """Lists Golden QA evaluation test cases scoped to the authenticated tenant."""
    return _fetch_tenant_cases(user.tenant_id)


@router.post("/cases", response_model=EvalTestCaseOut, status_code=status.HTTP_201_CREATED)
def create_eval_case(
    req: EvalTestCaseCreate,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin", "member")),
) -> EvalTestCaseOut:
    case_id = f"tc_{uuid.uuid4().hex[:12]}"
    now = _utc_now()
    clean_keywords = [k.strip() for k in req.expected_keywords if k.strip()]

    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO eval_test_cases (
                id, tenant_id, question, expected_answer, expected_keywords_json,
                expected_source_type, expected_document_title, created_by, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case_id,
                user.tenant_id,
                req.question.strip(),
                req.expected_answer.strip(),
                json.dumps(clean_keywords),
                req.expected_source_type,
                req.expected_document_title.strip() if req.expected_document_title else None,
                user.email,
                now,
            ),
        )

    return EvalTestCaseOut(
        id=case_id,
        tenant_id=user.tenant_id,
        question=req.question.strip(),
        expected_answer=req.expected_answer.strip(),
        expected_keywords=clean_keywords,
        expected_source_type=req.expected_source_type,
        expected_document_title=req.expected_document_title.strip() if req.expected_document_title else None,
        created_by=user.email,
        created_at=now,
    )


@router.post("/cases/bulk", response_model=list[EvalTestCaseOut], status_code=status.HTTP_201_CREATED)
def bulk_import_eval_cases(
    req: EvalTestCaseBulkImport,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin", "member")),
) -> list[EvalTestCaseOut]:
    created: list[EvalTestCaseOut] = []
    now = _utc_now()
    with get_db_connection() as conn:
        for item in req.cases:
            case_id = f"tc_{uuid.uuid4().hex[:12]}"
            clean_keywords = [k.strip() for k in item.expected_keywords if k.strip()]
            doc_title = item.expected_document_title.strip() if item.expected_document_title else None
            conn.execute(
                """
                INSERT INTO eval_test_cases (
                    id, tenant_id, question, expected_answer, expected_keywords_json,
                    expected_source_type, expected_document_title, created_by, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    user.tenant_id,
                    item.question.strip(),
                    item.expected_answer.strip(),
                    json.dumps(clean_keywords),
                    item.expected_source_type,
                    doc_title,
                    user.email,
                    now,
                ),
            )
            created.append(
                EvalTestCaseOut(
                    id=case_id,
                    tenant_id=user.tenant_id,
                    question=item.question.strip(),
                    expected_answer=item.expected_answer.strip(),
                    expected_keywords=clean_keywords,
                    expected_source_type=item.expected_source_type,
                    expected_document_title=doc_title,
                    created_by=user.email,
                    created_at=now,
                )
            )
    return created


@router.delete("/cases/{case_id}")
def delete_eval_case(
    case_id: str,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin", "member")),
) -> dict[str, str]:
    with get_db_connection() as conn:
        cur = conn.execute(
            "DELETE FROM eval_test_cases WHERE id = ? AND tenant_id = ?",
            (case_id, user.tenant_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Evaluation test case not found in your organization.")
    return {"status": "deleted", "case_id": case_id}


@router.post("/runs", response_model=EvalRunDetail, status_code=status.HTTP_201_CREATED)
def run_eval_suite(
    req: EvalRunRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> EvalRunDetail:
    """Executes the Golden QA suite in a single retrieval mode and persists regression telemetry."""
    cases = _fetch_tenant_cases(user.tenant_id, req.case_ids)
    if not cases:
        raise HTTPException(
            status_code=400,
            detail="No evaluation test cases found. Add at least one Golden QA test case before running.",
        )

    run_name = (req.name or "").strip() or f"{req.search_mode.upper()} Eval (α={req.hybrid_alpha:.2f}, k={req.top_k})"
    return _execute_suite_run(
        user=user,
        cases=cases,
        search_mode=req.search_mode,
        hybrid_alpha=req.hybrid_alpha,
        top_k=req.top_k,
        run_name=run_name,
    )


@router.post("/compare-modes", response_model=EvalModeComparisonResponse)
def compare_eval_modes(
    req: EvalModeComparisonRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> EvalModeComparisonResponse:
    """Runs the tenant's Golden QA suite across BM25, Dense, and Hybrid RRF side-by-side."""
    cases = _fetch_tenant_cases(user.tenant_id, req.case_ids)
    if not cases:
        raise HTTPException(
            status_code=400,
            detail="No evaluation test cases found. Add at least one Golden QA test case first.",
        )

    mode_rows: list[EvalModeComparisonRow] = []
    for mode in ("bm25", "dense", "hybrid"):
        detail = _execute_suite_run(
            user=user,
            cases=cases,
            search_mode=mode,
            hybrid_alpha=req.hybrid_alpha,
            top_k=req.top_k,
            run_name=f"Mode Benchmark — {mode.upper()} (α={req.hybrid_alpha:.2f})",
        )
        mode_rows.append(
            EvalModeComparisonRow(
                search_mode=mode,
                run_id=detail.id,
                total_cases=detail.total_cases,
                passed_cases=detail.passed_cases,
                pass_rate=detail.pass_rate,
                avg_faithfulness=detail.avg_faithfulness,
                avg_citation_coverage=detail.avg_citation_coverage,
                avg_answer_relevance=detail.avg_answer_relevance,
                avg_context_recall=detail.avg_context_recall,
                avg_keyword_recall=detail.avg_keyword_recall,
                avg_latency_ms=detail.avg_latency_ms,
            )
        )

    winner = max(
        mode_rows,
        key=lambda m: (
            m.pass_rate,
            m.avg_context_recall,
            m.avg_keyword_recall,
            m.avg_faithfulness,
        ),
    )

    return EvalModeComparisonResponse(
        tenant_id=user.tenant_id,
        hybrid_alpha=req.hybrid_alpha,
        top_k=req.top_k,
        total_cases=len(cases),
        modes=mode_rows,
        winner_mode=winner.search_mode,
    )


@router.get("/runs", response_model=list[EvalRunSummary])
def list_eval_runs(
    limit: int = Query(default=20, ge=1, le=100),
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[EvalRunSummary]:
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM eval_runs
            WHERE tenant_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (user.tenant_id, limit),
        ).fetchall()
    return [_row_to_run_summary(r) for r in rows]


@router.get("/runs/{run_id}", response_model=EvalRunDetail)
def get_eval_run_detail(
    run_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> EvalRunDetail:
    with get_db_connection() as conn:
        row = conn.execute(
            "SELECT * FROM eval_runs WHERE id = ? AND tenant_id = ?",
            (run_id, user.tenant_id),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Evaluation run not found in your organization.")

    summary = _row_to_run_summary(row)
    raw_results = json.loads(row["results_json"])
    parsed_results: list[EvalCaseResult] = []
    for item in raw_results:
        item_copy = dict(item)
        item_copy["evaluation"] = FaithfulnessReport(**item_copy["evaluation"])
        item_copy["citations"] = [RetrievedChunk(**c) for c in item_copy.get("citations", [])]
        parsed_results.append(EvalCaseResult(**item_copy))

    return EvalRunDetail(**summary.model_dump(), results=parsed_results)


@router.get("/runs/{run_id}/export")
def export_eval_run(
    run_id: str,
    format: Literal["csv", "markdown", "json"] = Query(default="csv"),
    user: AuthenticatedUser = Depends(get_current_user),
) -> Response:
    """Exports an evaluation run as a client-ready CSV, Markdown executive summary, or JSON report."""
    detail = get_eval_run_detail(run_id=run_id, user=user)

    if format == "json":
        return Response(
            content=detail.model_dump_json(indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="aegisrag_eval_{run_id}.json"'},
        )

    if format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "case_id",
                "passed",
                "question",
                "faithfulness_score",
                "citation_coverage",
                "context_recall",
                "keyword_recall",
                "hallucination_risk",
                "latency_ms",
                "matched_keywords",
                "missing_keywords",
            ]
        )
        for r in detail.results:
            writer.writerow(
                [
                    r.case_id,
                    "PASS" if r.passed else "FAIL",
                    r.question,
                    f"{r.evaluation.faithfulness_score:.4f}",
                    f"{r.evaluation.citation_coverage:.4f}",
                    f"{r.context_recall:.4f}",
                    f"{r.keyword_recall:.4f}",
                    r.evaluation.hallucination_risk,
                    f"{r.latency_ms:.2f}",
                    "; ".join(r.matched_keywords),
                    "; ".join(r.missing_keywords),
                ]
            )
        return Response(
            content=buf.getvalue(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="aegisrag_eval_{run_id}.csv"'},
        )

    # Markdown executive benchmark report
    lines = [
        f"# RAG Evaluation Benchmark Report — {detail.name}",
        "",
        f"- **Tenant:** `{user.tenant_name}` (`{detail.tenant_id}`)",
        f"- **Run ID:** `{detail.id}`",
        f"- **Retrieval Mode:** `{detail.search_mode.upper()}` (α={detail.hybrid_alpha:.2f}, Top-K={detail.top_k})",
        f"- **Executed At:** {detail.created_at}",
        "",
        "## Executive Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Pass Rate | **{detail.pass_rate * 100:.1f}%** ({detail.passed_cases}/{detail.total_cases}) |",
        f"| Avg Faithfulness | **{detail.avg_faithfulness * 100:.1f}%** |",
        f"| Citation Coverage | **{detail.avg_citation_coverage * 100:.1f}%** |",
        f"| Context Recall@K | **{detail.avg_context_recall * 100:.1f}%** |",
        f"| Keyword Recall | **{detail.avg_keyword_recall * 100:.1f}%** |",
        f"| Avg Latency | **{detail.avg_latency_ms:.1f} ms** |",
        "",
        "## Per-Case Results",
        "",
        "| Status | Question | Faithfulness | Context Recall | Keyword Recall | Risk | Latency |",
        "|---|---|---:|---:|---:|---|---:|",
    ]
    for r in detail.results:
        status_label = "PASS" if r.passed else "FAIL"
        q_clean = r.question.replace("|", "\\|")
        lines.append(
            f"| {status_label} | {q_clean} | {r.evaluation.faithfulness_score * 100:.0f}% | "
            f"{r.context_recall * 100:.0f}% | {r.keyword_recall * 100:.0f}% | "
            f"{r.evaluation.hallucination_risk.upper()} | {r.latency_ms:.1f}ms |"
        )

    return Response(
        content="\n".join(lines) + "\n",
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="aegisrag_eval_{run_id}.md"'},
    )


@router.delete("/runs/{run_id}")
def delete_eval_run(
    run_id: str,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin")),
) -> dict[str, str]:
    with get_db_connection() as conn:
        cur = conn.execute(
            "DELETE FROM eval_runs WHERE id = ? AND tenant_id = ?",
            (run_id, user.tenant_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Evaluation run not found in your organization.")
    return {"status": "deleted", "run_id": run_id}

