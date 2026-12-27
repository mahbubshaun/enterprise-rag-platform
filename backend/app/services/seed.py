from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from app.core.database import get_db_connection
from app.core.security import hash_password
from app.services.ingestion import IngestionService, parse_db_dump, parse_notion_content

DEMO_TENANTS = [
    {
        "tenant_id": "ten_acme_fintech",
        "name": "Acme FinTech Corp",
        "slug": "acme-fintech",
        "industry": "Enterprise Payments & Treasury",
        "namespace": "ns_acme_fintech",
        "admin_email": "sarah.chen@acmefintech.io",
        "admin_name": "Sarah Chen (VP Engineering)",
        "admin_password": "DemoPassword123!",
        "role": "owner",
        "docs": [
            {
                "title": "SOC2 Type II & Encryption Security Policy 2026",
                "filename": "SOC2_TypeII_Security_Policy_2026.pdf",
                "source_type": "pdf",
                "department": "Security & Compliance",
                "confidentiality": "Confidential",
                "tags": ["soc2", "encryption", "audit", "iso27001"],
                "content": (
                    "Section 1: Data Encryption Standards. All customer payment ledger records and uploaded "
                    "enterprise documents at Acme FinTech Corp are encrypted at rest using AES-256-GCM with "
                    "customer-managed KMS keys rotated every 90 days. Data in transit is enforced over TLS 1.3 "
                    "with HSTS preloading.\n\n"
                    "Section 2: Multi-Tenant Isolation & Zero-Trust Access. Every API request is authenticated "
                    "via short-lived HS256/RS256 JWT tokens carrying an immutable tenant_id claim. Vector indexes "
                    "enforce strict namespace isolation in Pinecone and Row-Level Security (RLS) in Supabase pgvector "
                    "so cross-tenant leakage is architecturally impossible.\n\n"
                    "Section 3: Incident Response & SLA. Critical P0 security incidents require automated pager "
                    "escalation within 5 minutes, customer notification within 2 hours, and a Recovery Time Objective "
                    "(RTO) under 15 minutes with a Recovery Point Objective (RPO) of 0 seconds via synchronous replication."
                ),
            },
            {
                "title": "Notion: Q4 Payment Gateway Architecture & Failover Runbook",
                "filename": "notion_q4_payment_gateway_runbook.md",
                "source_type": "notion",
                "department": "Engineering",
                "confidentiality": "Internal",
                "tags": ["architecture", "failover", "latency", "sla"],
                "content": (
                    "# Q4 Payment Gateway Architecture & Failover Runbook\n\n"
                    "## Active-Active Multi-Region Routing\n"
                    "Acme's settlement gateway runs active-active across us-east-1 and eu-central-1. "
                    "P99 authorization latency is 42ms, with an enterprise uptime SLA of 99.995%.\n\n"
                    "## Automated Circuit Breaker (Code: CB-409)\n"
                    "If downstream card network error rates exceed 1.5% over a 60-second rolling window, "
                    "the circuit breaker trips error code CB-409 and reroutes traffic to our secondary Acquirer-B "
                    "clearing pipeline automatically within 800ms.\n\n"
                    "## On-Call Escalation\n"
                    "Primary on-call rotation is managed via PagerDuty Tier-1 (#payments-ops). "
                    "Database failover drills are executed on the first Tuesday of every month."
                ),
            },
            {
                "title": "PostgreSQL Dump: Enterprise Tier Pricing & ARR Metrics",
                "filename": "enterprise_contracts_dump.sql",
                "source_type": "db_dump",
                "department": "Finance",
                "confidentiality": "Restricted",
                "tags": ["arr", "contracts", "sql", "revenue"],
                "content": (
                    "CREATE TABLE enterprise_contracts (\n"
                    "  contract_id VARCHAR(32) PRIMARY KEY,\n"
                    "  account_name VARCHAR(120),\n"
                    "  annual_contract_value_usd INTEGER,\n"
                    "  net_revenue_retention_pct NUMERIC(5,2),\n"
                    "  sla_tier VARCHAR(32),\n"
                    "  renewal_quarter VARCHAR(16)\n"
                    ");\n\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-901', 'GlobalBank Holdings', 480000, 128.50, 'Platinum 99.995%', 'Q2-2027');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-902', 'NordicPay Group', 320000, 119.00, 'Gold 99.99%', 'Q3-2027');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-903', 'Meridian Capital', 610000, 134.20, 'Platinum 99.995%', 'Q1-2027');\n"
                    "Total Acme FinTech Enterprise ARR across top 3 accounts is $1,410,000 with an average Net Revenue Retention (NRR) of 127.2%."
                ),
            },
        ],
    },
    {
        "tenant_id": "ten_vanguard_bio",
        "name": "Vanguard BioLabs",
        "slug": "vanguard-biolabs",
        "industry": "Clinical Genomics & Therapeutics",
        "namespace": "ns_vanguard_biolabs",
        "admin_email": "dr.marcus.vance@vanguardbio.org",
        "admin_name": "Dr. Marcus Vance (Chief Scientific Officer)",
        "admin_password": "DemoPassword123!",
        "role": "owner",
        "docs": [
            {
                "title": "Phase II Clinical Trial Protocol — Compound VB-774",
                "filename": "VB774_PhaseII_Clinical_Protocol.pdf",
                "source_type": "pdf",
                "department": "Clinical Research",
                "confidentiality": "Restricted",
                "tags": ["fda", "clinical-trial", "vb-774", "dosage"],
                "content": (
                    "Compound VB-774 is a selective kinase inhibitor undergoing Phase IIb randomized double-blind "
                    "evaluation across 14 oncology research centers (n=240 patients).\n\n"
                    "Dosage Regimen: Cohort A receives 150mg oral VB-774 twice daily; Cohort B receives 225mg "
                    "once daily; Control arm receives standard-of-care placebo. Primary endpoint is Progression-Free "
                    "Survival (PFS) at 24 weeks.\n\n"
                    "Interim Safety Review: Grade 3 adverse events remained below 4.2%, well within FDA IND-88412 "
                    "safety thresholds. Biomarker response rate in EGFR-positive patients reached 68.4%."
                ),
            },
            {
                "title": "Notion: HIPAA & 21 CFR Part 11 Lab Data Governance",
                "filename": "notion_hipaa_part11_governance.md",
                "source_type": "notion",
                "department": "Security & Compliance",
                "confidentiality": "Confidential",
                "tags": ["hipaa", "fda", "compliance", "audit"],
                "content": (
                    "# HIPAA & FDA 21 CFR Part 11 Governance\n\n"
                    "## Electronic Signatures & Immutable Audit Trails\n"
                    "Every genomic assay upload and RAG query at Vanguard BioLabs is logged with user identity, "
                    "UTC timestamp, and SHA-256 document checksum to satisfy FDA 21 CFR Part 11 electronic record rules.\n\n"
                    "## PHI De-Identification\n"
                    "Patient identifiers are stripped via Safe Harbor de-identification prior to vector indexing. "
                    "No Protected Health Information (PHI) ever leaves Vanguard BioLabs' isolated tenant namespace."
                ),
            },
            {
                "title": "CSV Export: High-Throughput Assay Screening Results",
                "filename": "assay_screening_batch_42.csv",
                "source_type": "db_dump",
                "department": "Data & Analytics",
                "confidentiality": "Confidential",
                "tags": ["assay", "ic50", "csv", "genomics"],
                "content": (
                    "compound_id,target_protein,ic50_nm,selectivity_index,batch_status\n"
                    "VB-774,EGFR-T790M,1.8,420,APPROVED_PHASE_2B\n"
                    "VB-810,KRAS-G12C,4.5,185,PRECLINICAL_TOX\n"
                    "VB-902,ALK-L1196M,0.9,610,LEAD_OPTIMIZATION"
                ),
            },
        ],
    },
]


DEMO_EVAL_CASES: dict[str, list[dict]] = {
    "ten_acme_fintech": [
        {
            "question": "What triggers circuit breaker error code CB-409 and how fast does failover occur?",
            "expected_answer": "Circuit breaker CB-409 trips when downstream card network error rates exceed 1.5% over a 60-second rolling window and automatically reroutes traffic to Acquirer-B within 800ms.",
            "expected_keywords": ["CB-409", "1.5%", "800ms", "Acquirer-B"],
            "expected_source_type": "notion",
            "expected_document_title": "Payment Gateway Architecture",
        },
        {
            "question": "What encryption standard, key rotation schedule, and RTO/RPO does our SOC2 policy require?",
            "expected_answer": "Data at rest uses AES-256-GCM with KMS keys rotated every 90 days, TLS 1.3 in transit, RTO under 15 minutes, and RPO of 0 seconds.",
            "expected_keywords": ["AES-256-GCM", "90 days", "15 minutes"],
            "expected_source_type": "pdf",
            "expected_document_title": "SOC2 Type II",
        },
        {
            "question": "What is Acme FinTech's total Enterprise ARR and average Net Revenue Retention across top accounts?",
            "expected_answer": "Total Enterprise ARR across the top 3 accounts is $1,410,000 with an average Net Revenue Retention (NRR) of 127.2%.",
            "expected_keywords": ["$1,410,000", "127.2%"],
            "expected_source_type": "db_dump",
            "expected_document_title": "Enterprise Tier Pricing",
        },
        {
            "question": "What is our payment gateway P99 authorization latency and uptime SLA?",
            "expected_answer": "Acme's settlement gateway achieves 42ms P99 authorization latency with a 99.995% enterprise uptime SLA across us-east-1 and eu-central-1.",
            "expected_keywords": ["42ms", "99.995%"],
            "expected_source_type": "notion",
            "expected_document_title": "Payment Gateway Architecture",
        },
    ],
    "ten_vanguard_bio": [
        {
            "question": "What is the Phase II dosage regimen and EGFR-positive biomarker response rate for Compound VB-774?",
            "expected_answer": "Cohort A receives 150mg oral VB-774 twice daily, Cohort B receives 225mg once daily, and the EGFR-positive biomarker response rate reached 68.4%.",
            "expected_keywords": ["VB-774", "150mg", "225mg", "68.4%"],
            "expected_source_type": "pdf",
            "expected_document_title": "Compound VB-774",
        },
        {
            "question": "How does Vanguard BioLabs enforce HIPAA de-identification and FDA 21 CFR Part 11 audit trails?",
            "expected_answer": "Uploads and queries are logged with user identity, UTC timestamp, and SHA-256 checksums for 21 CFR Part 11, and patient identifiers are stripped via Safe Harbor de-identification.",
            "expected_keywords": ["SHA-256", "Safe Harbor", "21 CFR Part 11"],
            "expected_source_type": "notion",
            "expected_document_title": "HIPAA & 21 CFR Part 11",
        },
        {
            "question": "Which compound in assay screening batch 42 has the lowest IC50 and highest selectivity index?",
            "expected_answer": "Compound VB-902 targeting ALK-L1196M has the lowest IC50 of 0.9 nM and highest selectivity index of 610.",
            "expected_keywords": ["VB-902", "0.9", "610"],
            "expected_source_type": "db_dump",
            "expected_document_title": "Assay Screening",
        },
        {
            "question": "What were the Grade 3 adverse event rates and FDA IND number in the VB-774 safety review?",
            "expected_answer": "Grade 3 adverse events remained below 4.2%, well within FDA IND-88412 safety thresholds.",
            "expected_keywords": ["4.2%", "IND-88412"],
            "expected_source_type": "pdf",
            "expected_document_title": "Compound VB-774",
        },
    ],
}


def _seed_eval_cases_if_missing(now: str) -> None:
    """Idempotently seeds Golden QA evaluation datasets for demo tenants if none exist yet."""
    with get_db_connection() as conn:
        for t in DEMO_TENANTS:
            tenant_id = t["tenant_id"]
            tenant_exists = conn.execute(
                "SELECT 1 FROM tenants WHERE id = ?", (tenant_id,)
            ).fetchone()
            if not tenant_exists:
                continue
            existing_cnt = conn.execute(
                "SELECT COUNT(*) AS cnt FROM eval_test_cases WHERE tenant_id = ?",
                (tenant_id,),
            ).fetchone()["cnt"]
            if existing_cnt > 0:
                continue
            for tc in DEMO_EVAL_CASES.get(tenant_id, []):
                conn.execute(
                    """
                    INSERT INTO eval_test_cases (
                        id, tenant_id, question, expected_answer, expected_keywords_json,
                        expected_source_type, expected_document_title, created_by, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"tc_{uuid.uuid4().hex[:12]}",
                        tenant_id,
                        tc["question"],
                        tc["expected_answer"],
                        json.dumps(tc["expected_keywords"]),
                        tc.get("expected_source_type"),
                        tc.get("expected_document_title"),
                        t["admin_email"],
                        now,
                    ),
                )


def seed_demo_data() -> None:
    """Idempotently seeds two isolated enterprise tenants with rich multi-format documents."""
    now = datetime.now(timezone.utc).isoformat()
    with get_db_connection() as conn:
        existing = conn.execute("SELECT COUNT(*) AS cnt FROM tenants").fetchone()["cnt"]
        if existing > 0:
            pass
        else:
            existing = 0

    if existing > 0:
        _seed_eval_cases_if_missing(now)
        return

    ingestor = IngestionService()

    for t in DEMO_TENANTS:
        user_id = f"usr_{t['slug'].replace('-', '_')}_owner"
        with get_db_connection() as conn:
            conn.execute(
                """
                INSERT INTO tenants (id, name, slug, plan, vector_namespace, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (t["tenant_id"], t["name"], t["slug"], "enterprise", t["namespace"], now),
            )
            conn.execute(
                """
                INSERT INTO users (id, tenant_id, email, full_name, password_hash, role, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    t["tenant_id"],
                    t["admin_email"],
                    t["admin_name"],
                    hash_password(t["admin_password"]),
                    t["role"],
                    now,
                ),
            )

        for doc in t["docs"]:
            raw = doc["content"]
            if doc["source_type"] == "notion":
                processed = parse_notion_content(raw)
                sections = [(None, processed)]
            elif doc["source_type"] == "db_dump":
                fmt = "csv" if doc["filename"].endswith(".csv") else "sql"
                processed = parse_db_dump(raw, fmt)
                sections = [(None, processed)]
            else:
                sections = [(1, raw)]

            ingestor.ingest_document(
                tenant_id=t["tenant_id"],
                uploaded_by=user_id,
                title=doc["title"],
                filename=doc["filename"],
                source_type=doc["source_type"],
                department=doc["department"],
                confidentiality=doc["confidentiality"],
                tags=doc["tags"],
                text_sections=sections,
            )

    _seed_eval_cases_if_missing(now)

