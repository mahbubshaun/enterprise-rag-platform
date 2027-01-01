from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from app.core.database import get_db_connection
from app.core.security import hash_password
from app.services.ingestion import IngestionService, parse_db_dump, parse_notion_content
from app.services.seed_corpus import DEMO_TENANTS
from app.services.vector_store import get_vector_store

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
        {
            "question": "What was the root cause and fix for incident INC-2026-041 in EU SEPA clearing?",
            "expected_answer": "INC-2026-041 was caused by a reconciliation job opening 460 direct PostgreSQL connections and exhausting max_connections (500); it was fixed by deploying PgBouncer transaction pooling capping 2,000 sockets to 180 DB connections.",
            "expected_keywords": ["INC-2026-041", "PgBouncer", "180"],
            "expected_source_type": "notion",
            "expected_document_title": "Postmortem INC-2026-041",
        },
        {
            "question": "When does AML-TIER-3 Enhanced Due Diligence trigger and how fast must SARs be filed?",
            "expected_answer": "AML-TIER-3 triggers when a single wire exceeds $50,000 or 30-day rolling volume exceeds $150,000 in a high-risk jurisdiction, and FinCEN SAR filing is initiated within 24 hours of analyst confirmation.",
            "expected_keywords": ["AML-TIER-3", "$50,000", "$150,000", "24 hours"],
            "expected_source_type": "pdf",
            "expected_document_title": "PCI-DSS 4.0 & Global AML/KYC",
        },
        {
            "question": "What exposure threshold triggers automated FX hedging rule FX-882?",
            "expected_answer": "Hedging rule FX-882 executes 30-day forward locks whenever net unhedged exposure in EUR, GBP, or JPY exceeds $2,500,000.",
            "expected_keywords": ["FX-882", "$2,500,000", "30-day"],
            "expected_source_type": "notion",
            "expected_document_title": "Treasury FX Liquidity",
        },
        {
            "question": "What are the Platinum, Gold, and Standard API v3.4 rate limits and webhook replay tolerance?",
            "expected_answer": "Platinum receives 2,500 req/s, Gold 800 req/s, and Standard 200 req/s, and HMAC-SHA256 webhooks enforce a 5-minute replay tolerance.",
            "expected_keywords": ["2,500", "800", "HMAC-SHA256", "5 minutes"],
            "expected_source_type": "pdf",
            "expected_document_title": "Merchant API v3.4",
        },
        {
            "question": "What monthly service credits and data breach liability super-cap apply under our Enterprise MSA?",
            "expected_answer": "Uptime between 99.95% and 99.994% earns a 10% credit, 99.90% to 99.949% earns 25%, below 99.90% earns 50%, and confidentiality breaches carry a 2x liability super-cap.",
            "expected_keywords": ["10%", "25%", "50%", "2x"],
            "expected_source_type": "pdf",
            "expected_document_title": "Master Services Agreement",
        },
        {
            "question": "What is Acme's blended gross margin, cash runway, and year-end gross margin target?",
            "expected_answer": "Acme closed Q4 2026 with a 78.4% blended gross margin, 38 months of runway ($46.2M cash), and an 82.0% year-end gross margin target.",
            "expected_keywords": ["78.4%", "38 months", "82.0%"],
            "expected_source_type": "pdf",
            "expected_document_title": "Board Memo",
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
        {
            "question": "What caused CAPA-418 during GMP-LOT-2026-19 HPLC testing and what was the corrective action?",
            "expected_answer": "CAPA-418 was caused by an occluded C18 column inlet frit after 1,400 injections; corrective action lowered the mandatory column retirement cap to 900 injections.",
            "expected_keywords": ["CAPA-418", "1,400", "900"],
            "expected_source_type": "notion",
            "expected_document_title": "CAPA-418",
        },
        {
            "question": "Under SOP-LAB-309, what temperature excursion triggers a cold-chain biorepository alarm?",
            "expected_answer": "Under SOP-LAB-309, if any -80°C freezer rises above -70°C for more than 10 consecutive minutes, automated alarms dispatch Lab Ops within 15 minutes to relocate samples to ULT-BACKUP-03.",
            "expected_keywords": ["SOP-LAB-309", "-70", "10", "ULT-BACKUP-03"],
            "expected_source_type": "pdf",
            "expected_document_title": "SOP-LAB-309",
        },
        {
            "question": "What is the minimum ctDNA sequencing coverage depth and median turnaround time for NGS-PIPE-v4?",
            "expected_answer": "NGS-PIPE-v4 enforces a minimum 500x deduplicated coverage depth and achieves a 4.5-hour median turnaround time at $11.40 per sample.",
            "expected_keywords": ["500x", "4.5 hours", "$11.40"],
            "expected_source_type": "notion",
            "expected_document_title": "NGS Bioinformatics Pipeline",
        },
        {
            "question": "What is the US composition-of-matter patent number and expiry date for Compound VB-774?",
            "expected_answer": "Patent US-11842901-B2 covers composition of matter for VB-774 in the United States and expires on 2041-09-14.",
            "expected_keywords": ["US-11842901-B2", "2041-09-14"],
            "expected_source_type": "db_dump",
            "expected_document_title": "Patent Portfolio",
        },
        {
            "question": "What are the expedited FDA MedWatch reporting deadlines for fatal versus non-fatal SUSARs?",
            "expected_answer": "Fatal or life-threatening SUSARs must be reported to FDA MedWatch within 7 calendar days, and all other non-fatal SUSARs within 15 calendar days.",
            "expected_keywords": ["7 calendar days", "15 calendar days", "MedWatch"],
            "expected_source_type": "pdf",
            "expected_document_title": "Pharmacovigilance",
        },
        {
            "question": "What GLP toxicology NOAEL and CNS brain penetration ratio did VB-902 achieve?",
            "expected_answer": "VB-902 achieved a 28-day GLP toxicology NOAEL of 45 mg/kg/day and a brain-to-plasma penetration ratio Kp,uu of 0.72.",
            "expected_keywords": ["45 mg/kg/day", "0.72", "VB-902"],
            "expected_source_type": "pdf",
            "expected_document_title": "Pre-IND",
        },
    ],
    "ten_alpenwerk_gmbh": [
        {
            "question": "Wann wird der Störungscode AW-404 ausgelöst und welches Ersatzteil muss geprüft werden?",
            "expected_answer": "Störungscode AW-404 wird ausgelöst, wenn der Kühlmitteldruck länger als 8 Sekunden unter 4,2 bar fällt; die Spindel schaltet binnen 12 Sekunden ab und der Feinstfilter ET-8821 sowie Ventil V-19 müssen geprüft werden.",
            "expected_keywords": ["AW-404", "4,2 bar", "12 Sekunden", "ET-8821"],
            "expected_source_type": "notion",
            "expected_document_title": "Wartungshandbuch",
        },
        {
            "question": "Wo werden Kundendaten gemäß DSGVO-Richtlinie verarbeitet und wie lange beträgt die Aufbewahrungsfrist für Audit-Logs?",
            "expected_answer": "Alle Daten werden ausschließlich in Frankfurt am Main (eu-central-1) verarbeitet; Audit-Logs werden 90 Tage aufbewahrt und Datenschutzvorfälle binnen 72 Stunden an das BayLDA gemeldet.",
            "expected_keywords": ["Frankfurt", "eu-central-1", "90 Tage", "72 Stunden"],
            "expected_source_type": "pdf",
            "expected_document_title": "DSGVO",
        },
        {
            "question": "Wie hoch ist die Jahresgebühr und Reaktionszeit für den Wartungsvertrag WV-2026-01 von Bavaria Präzisionstechnik AG?",
            "expected_answer": "Vertrag WV-2026-01 (Platin 24/7) hat eine Jahresgebühr von 48500 EUR, eine Reaktionszeit von 2 Stunden und eine Kündigungsfrist von 3 Monaten.",
            "expected_keywords": ["WV-2026-01", "48500", "ET-8821"],
            "expected_source_type": "db_dump",
            "expected_document_title": "Wartungsverträge",
        },
        {
            "question": "Innerhalb welcher Frist wird ein 8D-Report erstellt und wie lange gilt die Gewährleistung für Neumaschinen?",
            "expected_answer": "Ein vollständiger 8D-Report wird innerhalb von 48 Stunden erstellt; die Gewährleistung für Neumaschinen beträgt 24 Monate oder 4.000 Betriebsstunden.",
            "expected_keywords": ["8D-Report", "48 Stunden", "24 Monate"],
            "expected_source_type": "pdf",
            "expected_document_title": "ISO 9001",
        },
    ],
}


def _seed_eval_cases_if_missing(now: str) -> None:
    """Idempotently seeds Golden QA evaluation datasets for demo tenants (adds any missing cases)."""
    with get_db_connection() as conn:
        for t in DEMO_TENANTS:
            tenant_id = t["tenant_id"]
            tenant_exists = conn.execute(
                "SELECT 1 FROM tenants WHERE id = ?", (tenant_id,)
            ).fetchone()
            if not tenant_exists:
                continue
            existing_questions = {
                row["question"]
                for row in conn.execute(
                    "SELECT question FROM eval_test_cases WHERE tenant_id = ?",
                    (tenant_id,),
                ).fetchall()
            }
            for tc in DEMO_EVAL_CASES.get(tenant_id, []):
                if tc["question"] in existing_questions:
                    continue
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


def _doc_sections(doc: dict) -> list[tuple[int | None, str]]:
    if doc["source_type"] == "pdf":
        pages = doc.get("pages")
        if pages:
            return [(idx, text) for idx, text in enumerate(pages, start=1)]
        return [(1, doc["content"])]
    raw = doc["content"]
    if doc["source_type"] == "notion":
        return [(None, parse_notion_content(raw))]
    if doc["source_type"] == "db_dump":
        fname = doc["filename"].lower()
        if fname.endswith(".csv"):
            fmt = "csv"
        elif fname.endswith(".json"):
            fmt = "json"
        else:
            fmt = "sql"
        return [(None, parse_db_dump(raw, fmt))]
    return [(None, raw)]


def seed_demo_data() -> None:
    """
    Idempotently seeds two isolated enterprise tenants with rich multi-chunk documents & eval benchmarks.
    If an older undersized demo document exists (from an earlier seed version), upgrades it cleanly in place.
    """
    now = datetime.now(timezone.utc).isoformat()
    ingestor = IngestionService()
    vector_store = get_vector_store()

    for t in DEMO_TENANTS:
        user_id = f"usr_{t['slug'].replace('-', '_')}_owner"
        with get_db_connection() as conn:
            tenant_exists = conn.execute(
                "SELECT 1 FROM tenants WHERE id = ?", (t["tenant_id"],)
            ).fetchone()
            if not tenant_exists:
                conn.execute(
                    """
                    INSERT INTO tenants (id, name, slug, plan, vector_namespace, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (t["tenant_id"], t["name"], t["slug"], "enterprise", t["namespace"], now),
                )
            user_exists = conn.execute(
                "SELECT 1 FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if not user_exists:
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
            # Also seed a read-only viewer user per tenant so RBAC enforcement is testable out of the box
            viewer_id = f"usr_{t['slug'].replace('-', '_')}_viewer"
            viewer_email = t.get("viewer_email") or f"viewer@{t['admin_email'].split('@')[-1]}"
            viewer_name = t.get("viewer_name") or f"Compliance Viewer ({t['name']})"
            viewer_exists = conn.execute(
                "SELECT 1 FROM users WHERE id = ?", (viewer_id,)
            ).fetchone()
            if not viewer_exists:
                conn.execute(
                    """
                    INSERT INTO users (id, tenant_id, email, full_name, password_hash, role, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        viewer_id,
                        t["tenant_id"],
                        viewer_email,
                        viewer_name,
                        hash_password(t["admin_password"]),
                        "viewer",
                        now,
                    ),
                )
            existing_docs = {
                row["filename"]: (row["id"], row["char_count"])
                for row in conn.execute(
                    "SELECT id, filename, char_count FROM documents WHERE tenant_id = ?",
                    (t["tenant_id"],),
                ).fetchall()
            }

        for doc in t["docs"]:
            sections = _doc_sections(doc)
            expected_chars = sum(len(text) for _, text in sections)
            existing = existing_docs.get(doc["filename"])
            if existing:
                old_doc_id, old_chars = existing
                if old_chars >= int(expected_chars * 0.85):
                    continue
                # Upgrade older undersized seeded document cleanly
                with get_db_connection() as conn:
                    conn.execute(
                        "DELETE FROM documents WHERE id = ? AND tenant_id = ?",
                        (old_doc_id, t["tenant_id"]),
                    )
                vector_store.delete_document(t["tenant_id"], old_doc_id)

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
