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
                "tags": ["soc2", "encryption", "audit", "iso27001", "pci-dss"],
                "pages": [
                    (
                        "Section 1: Data Encryption Standards. All customer payment ledger records and uploaded "
                        "enterprise documents at Acme FinTech Corp are encrypted at rest using AES-256-GCM with "
                        "customer-managed KMS keys rotated every 90 days. Data in transit is enforced over TLS 1.3 "
                        "with HSTS preloading and mutual TLS (mTLS) between all internal payment microservices.\n\n"
                        "Section 2: Multi-Tenant Isolation & Zero-Trust Access. Every API request is authenticated "
                        "via short-lived HS256/RS256 JWT tokens carrying an immutable tenant_id claim. Vector indexes "
                        "enforce strict namespace isolation in Pinecone and Row-Level Security (RLS) in Supabase pgvector "
                        "so cross-tenant leakage is architecturally impossible. Role-Based Access Control (RBAC) enforces "
                        "least privilege across owner, admin, member, and viewer roles."
                    ),
                    (
                        "Section 3: Incident Response & SLA. Critical P0 security incidents require automated pager "
                        "escalation within 5 minutes, customer notification within 2 hours, and a Recovery Time Objective "
                        "(RTO) under 15 minutes with a Recovery Point Objective (RPO) of 0 seconds via synchronous multi-AZ "
                        "PostgreSQL replication.\n\n"
                        "Section 4: Continuous Compliance & Penetration Testing. External CREST-accredited penetration "
                        "tests are conducted quarterly against the Cardholder Data Environment (CDE) and public API gateways. "
                        "All privileged administrative actions, document uploads, and RAG retrieval events are persisted in "
                        "an append-only WORM audit trail retained for 7 years to satisfy SOC2 Type II and ISO 27001 controls."
                    ),
                ],
            },
            {
                "title": "Notion: Q4 Payment Gateway Architecture & Failover Runbook",
                "filename": "notion_q4_payment_gateway_runbook.md",
                "source_type": "notion",
                "department": "Engineering",
                "confidentiality": "Internal",
                "tags": ["architecture", "failover", "latency", "sla", "cb-409"],
                "content": (
                    "# Q4 Payment Gateway Architecture & Failover Runbook\n\n"
                    "## Active-Active Multi-Region Routing\n"
                    "Acme's settlement gateway runs active-active across us-east-1 and eu-central-1 behind Global Accelerator "
                    "anycast endpoints. P99 authorization latency is 42ms, with an enterprise uptime SLA of 99.995%.\n\n"
                    "## Automated Circuit Breaker (Code: CB-409)\n"
                    "If downstream card network error rates exceed 1.5% over a 60-second rolling window, "
                    "the circuit breaker trips error code CB-409 and reroutes traffic to our secondary Acquirer-B "
                    "clearing pipeline automatically within 800ms. Half-open health probes begin after 90 seconds and "
                    "restore primary routing only after 200 consecutive clean authorizations.\n\n"
                    "## Idempotency & Duplicate Charge Protection\n"
                    "Every POST /v3/payments/authorize request requires an Idempotency-Key header cached in Redis Cluster "
                    "for 24 hours with atomic Lua compare-and-swap locking so network retries never double-charge merchants.\n\n"
                    "## On-Call Escalation & Chaos Drills\n"
                    "Primary on-call rotation is managed via PagerDuty Tier-1 (#payments-ops). "
                    "Live regional database failover drills are executed on the first Tuesday of every month at 14:00 UTC "
                    "using automated traffic-drain scripts."
                ),
            },
            {
                "title": "PostgreSQL Dump: Enterprise Tier Pricing & ARR Metrics",
                "filename": "enterprise_contracts_dump.sql",
                "source_type": "db_dump",
                "department": "Finance",
                "confidentiality": "Restricted",
                "tags": ["arr", "contracts", "sql", "revenue", "nrr"],
                "content": (
                    "CREATE TABLE enterprise_contracts (\n"
                    "  contract_id VARCHAR(32) PRIMARY KEY,\n"
                    "  account_name VARCHAR(120),\n"
                    "  region VARCHAR(24),\n"
                    "  annual_contract_value_usd INTEGER,\n"
                    "  net_revenue_retention_pct NUMERIC(5,2),\n"
                    "  sla_tier VARCHAR(32),\n"
                    "  renewal_quarter VARCHAR(16)\n"
                    ");\n\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-901', 'GlobalBank Holdings', 'NA', 480000, 128.50, 'Platinum 99.995%', 'Q2-2027');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-902', 'NordicPay Group', 'EMEA', 320000, 119.00, 'Gold 99.99%', 'Q3-2027');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-903', 'Meridian Capital', 'NA', 610000, 134.20, 'Platinum 99.995%', 'Q1-2027');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-904', 'Helvetia Clearing AG', 'EMEA', 440000, 124.80, 'Platinum 99.995%', 'Q4-2027');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-905', 'PacificTrade Logistics', 'APAC', 290000, 116.50, 'Gold 99.99%', 'Q2-2027');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-906', 'Vortex Commerce Inc', 'NA', 385000, 131.00, 'Platinum 99.995%', 'Q3-2027');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-907', 'Iberia FinServices', 'EMEA', 265000, 112.40, 'Gold 99.99%', 'Q1-2028');\n"
                    "INSERT INTO enterprise_contracts VALUES ('CTR-908', 'Apex Retail Treasury', 'NA', 390000, 122.90, 'Platinum 99.995%', 'Q4-2027');\n\n"
                    "Total Acme FinTech Enterprise ARR across top 3 accounts is $1,410,000 with an average Net Revenue Retention (NRR) of 127.2%. "
                    "Across all 8 flagship enterprise contracts (CTR-901 through CTR-908), total Enterprise ARR reaches $3,180,000 with gross logo churn below 1.4% annually."
                ),
            },
            {
                "title": "PCI-DSS 4.0 & Global AML/KYC Compliance Manual",
                "filename": "PCI_DSS_4_AML_KYC_Compliance_Manual.pdf",
                "source_type": "pdf",
                "department": "Legal & Risk",
                "confidentiality": "Confidential",
                "tags": ["pci-dss", "aml", "kyc", "ofac", "compliance"],
                "pages": [
                    (
                        "Section 1: PCI-DSS 4.0 Tokenization Scope Reduction. Primary Account Numbers (PANs) never touch "
                        "application servers or vector embeddings. Card payloads terminate inside our isolated AWS Nitro "
                        "Vault enclave, where format-preserving tokens (prefixed tok_live_) replace raw PANs within 8ms.\n\n"
                        "Section 2: Real-Time Sanctions Screening. Every cross-border wire and merchant onboarding event is "
                        "screened against OFAC SDN, EU Consolidated, and UK HMT watchlists within 120ms using fuzzy Jaro-Winkler "
                        "matching (threshold 0.88) before settlement funds are released."
                    ),
                    (
                        "Section 3: Enhanced Due Diligence (Policy AML-TIER-3). Policy AML-TIER-3 automatically triggers "
                        "Enhanced Due Diligence whenever a single wire transfer exceeds $50,000 or a merchant's 30-day rolling "
                        "settlement volume surpasses $150,000 in a high-risk jurisdiction. Automated holds pause disbursement "
                        "until a certified BSA analyst verifies Ultimate Beneficial Ownership (UBO >= 25% equity).\n\n"
                        "Section 4: Suspicious Activity Reporting (SAR). Confirmed anomalous patterns are escalated to the "
                        "Chief Compliance Officer, with FinCEN SAR filing initiated within 24 hours of analyst confirmation "
                        "and supporting case packets archived for 7 years."
                    ),
                ],
            },
            {
                "title": "Notion: Postmortem INC-2026-041 — EU SEPA Clearing Latency Spike",
                "filename": "notion_postmortem_inc_2026_041.md",
                "source_type": "notion",
                "department": "Engineering",
                "confidentiality": "Internal",
                "tags": ["postmortem", "incident", "sepa", "pgbouncer", "database"],
                "content": (
                    "# Incident Postmortem: INC-2026-041 (EU SEPA Clearing Latency Spike)\n\n"
                    "## Summary & Root Cause\n"
                    "On November 14, 2026 at 09:12 UTC, incident INC-2026-041 caused EU SEPA P99 settlement latency in "
                    "eu-central-1 to spike from 42ms to 1,840ms for 11 minutes, affecting 3.2% of clearing batches with zero lost transactions. "
                    "The root cause was a reconciliation job opening 460 direct PostgreSQL connections during peak European market open, "
                    "exhausting RDS max_connections (500) and queueing real-time authorization writes.\n\n"
                    "## Permanent Remediation (INC-2026-041 Fix)\n"
                    "To permanently resolve INC-2026-041, Engineering deployed PgBouncer in transaction-pooling mode capping "
                    "2,000 application client sockets down to 180 persistent database backend connections, routed all batch "
                    "reconciliation queries to dedicated read replicas with a 15-second statement_timeout, and added Datadog "
                    "saturation alerts at 70% pool utilization to #payments-ops."
                ),
            },
            {
                "title": "Enterprise Merchant API v3.4 & Webhook Specification",
                "filename": "Merchant_API_v3_4_Webhook_Spec.pdf",
                "source_type": "pdf",
                "department": "Product & API",
                "confidentiality": "Public",
                "tags": ["api", "webhooks", "hmac", "rate-limits", "sdk"],
                "pages": [
                    (
                        "Section 1: Core REST Endpoints & Rate Limits. The Acme Merchant API v3.4 exposes versioned JSON "
                        "endpoints under https://api.acmefintech.io/v3 including /v3/payments/authorize, /v3/payments/capture, "
                        "/v3/settlements/batch, and /v3/disputes. Sliding-window rate limits are enforced per tenant API key: "
                        "Platinum tier receives 2,500 requests/second, Gold tier receives 800 requests/second, and Standard "
                        "tier receives 200 requests/second, returning HTTP 429 with a Retry-After header when exceeded.\n\n"
                        "Section 2: Webhook Delivery & Cryptographic Verification. Asynchronous events (payment.settled, "
                        "dispute.opened, payout.failed) are signed using HMAC-SHA256 in the X-Acme-Signature header together "
                        "with a Unix timestamp. Receivers must reject signatures older than 5 minutes to prevent replay attacks."
                    ),
                    (
                        "Section 3: Retry Schedule & Dead-Letter Queue. Failed webhook deliveries (non-2xx responses or "
                        "timeouts exceeding 10 seconds) are retried automatically using exponential backoff across 8 attempts "
                        "over 24 hours (30s, 2m, 10m, 30m, 2h, 6h, 12h, 24h). Unacknowledged payloads move to a tenant-scoped "
                        "Dead-Letter Queue replayable via POST /v3/webhooks/replay."
                    ),
                ],
            },
            {
                "title": "Notion: Treasury FX Liquidity & Multi-Currency Settlement SOP",
                "filename": "notion_treasury_fx_liquidity_sop.md",
                "source_type": "notion",
                "department": "Finance",
                "confidentiality": "Confidential",
                "tags": ["treasury", "fx", "hedging", "fednow", "settlement"],
                "content": (
                    "# Treasury FX Liquidity & Multi-Currency Settlement SOP\n\n"
                    "## Supported Settlement Rails\n"
                    "Acme Treasury clears across 38 settlement currencies including USD, EUR, GBP, JPY, CAD, AUD, and SGD. "
                    "Domestic US enterprise disbursements support T+0 instant payouts over FedNow and The Clearing House RTP "
                    "at a blended 18 bps interchange rail fee, with $500,000 per-transfer ceiling.\n\n"
                    "## Automated FX Hedging Rule (Code: FX-882)\n"
                    "To protect gross margins against intraday currency volatility, hedging rule FX-882 automatically executes "
                    "30-day forward lock contracts through Tier-1 liquidity providers whenever net unhedged exposure in EUR, "
                    "GBP, or JPY exceeds $2,500,000. Treasury risk officers receive real-time Slack alerts at 80% utilization ($2.0M).\n\n"
                    "## Daily Nostro Reconciliation\n"
                    "Automated three-way nostro ledger reconciliation runs daily at 17:00 EST comparing internal settlement ledgers, "
                    "correspondent bank MT940/CAMT.053 statements, and card scheme clearing files. Any variance above $100 "
                    "opens a P1 Finance Ops ticket requiring resolution before T+1 cut-off."
                ),
            },
            {
                "title": "CSV Export: Q4 Payment Corridor SLA & Fraud Metrics",
                "filename": "q4_payment_corridor_metrics.csv",
                "source_type": "db_dump",
                "department": "Data & Analytics",
                "confidentiality": "Internal",
                "tags": ["corridors", "fraud", "chargeback", "approval-rate", "csv"],
                "content": (
                    "corridor_code,region,auth_approval_pct,p99_latency_ms,chargeback_ratio_pct,monthly_volume_usd_m,fraud_engine\n"
                    "US-DOM,North America,98.94,38,0.07,412.5,FraudGuard-v5\n"
                    "EU-SEPA,Europe,98.61,44,0.08,286.0,FraudGuard-v5\n"
                    "UK-FPS,United Kingdom,99.12,35,0.06,164.2,FraudGuard-v5\n"
                    "CA-EFT,Canada,98.40,47,0.09,94.8,FraudGuard-v5\n"
                    "APAC-SG,Singapore,98.85,51,0.05,128.4,FraudGuard-v5\n"
                    "APAC-JP,Japan,97.92,58,0.04,89.6,FraudGuard-v5\n"
                    "AU-NPP,Australia,98.78,49,0.08,73.1,FraudGuard-v5\n"
                    "LATAM-BR,Brazil,94.35,76,0.24,61.0,FraudGuard-v5\n"
                    "LATAM-MX,Mexico,95.10,68,0.19,48.5,FraudGuard-v5\n"
                    "MEA-AE,UAE,97.45,62,0.11,52.3,FraudGuard-v5\n"
                ),
            },
            {
                "title": "Master Services Agreement (MSA) & Enterprise SLA Addendum",
                "filename": "Enterprise_MSA_SLA_Addendum_2026.pdf",
                "source_type": "pdf",
                "department": "Legal & Risk",
                "confidentiality": "Confidential",
                "tags": ["msa", "sla", "credits", "liability", "gdpr"],
                "pages": [
                    (
                        "Section 1: Uptime Commitment & Service Credit Schedule. For Platinum Enterprise subscribers, Acme "
                        "guarantees 99.995% monthly gateway availability excluding pre-approved maintenance windows. Monthly "
                        "service credits apply automatically as follows: 99.95% to 99.994% uptime earns a 10% monthly fee credit; "
                        "99.90% to 99.949% earns a 25% credit; and availability below 99.90% earns a 50% monthly fee credit.\n\n"
                        "Section 2: Limitation of Liability & Data Breach Super-Cap. Standard aggregate liability under the MSA "
                        "is capped at 12 months of trailing fees paid by the customer, with an enhanced 2x super-cap specifically "
                        "for confidentiality breaches or unauthorized disclosure of customer data."
                    ),
                    (
                        "Section 3: GDPR Data Processing & Exit Portability. EU/UK personal data transfers are governed by the "
                        "2021 EU Standard Contractual Clauses (Module Two) with EU-only data residency pinning available in "
                        "eu-central-1. Upon contract termination, customers receive a 30-day self-service export window in JSON/CSV "
                        "followed by cryptographic erasure certified within 10 business days."
                    ),
                ],
            },
            {
                "title": "Notion: AI Fraud Detection Model Governance & Drift Playbook",
                "filename": "notion_fraudguard_v5_ml_governance.md",
                "source_type": "notion",
                "department": "Engineering",
                "confidentiality": "Confidential",
                "tags": ["ml", "fraudguard", "drift", "xgboost", "explainability"],
                "content": (
                    "# AI Fraud Detection Governance — FraudGuard-v5\n\n"
                    "## Model Architecture & Latency Budget\n"
                    "FraudGuard-v5 combines a gradient-boosted decision tree (XGBoost, 420 velocity & device features) with a "
                    "Graph Neural Network (GNN) detecting linked mule-account rings. End-to-end online inference executes in "
                    "14ms at P99, achieving 96.8% precision and 91.4% recall on card-not-present fraud while holding false-positive "
                    "declines below 0.35%.\n\n"
                    "## Drift Monitoring & Shadow Rollouts\n"
                    "Population Stability Index (PSI) is computed weekly across top 50 input features. Any PSI score exceeding "
                    "0.20 triggers an automated MLflow retraining pipeline. Candidate models must pass a 72-hour production "
                    "shadow deployment without exceeding a 0.10% false-positive delta before receiving Model Risk Committee sign-off.\n\n"
                    "## Regulatory Explainability\n"
                    "Every automated decline attaches top-3 SHAP feature reason codes stored in the audit log to comply with "
                    "ECOA / Regulation B adverse-action notice requirements."
                ),
            },
            {
                "title": "JSON Export: Regional Cloud Infrastructure & Cost Allocation",
                "filename": "cloud_infrastructure_inventory.json",
                "source_type": "db_dump",
                "department": "Operations",
                "confidentiality": "Internal",
                "tags": ["cloud", "aws", "kubernetes", "finops", "json"],
                "content": json.dumps(
                    [
                        {
                            "cluster_id": "prod-us-east-1-core",
                            "cloud": "AWS",
                            "workload": "Payment Authorization & Ledger Primary",
                            "nodes": 48,
                            "monthly_cost_usd": 64800,
                            "autoscale_max_nodes": 120,
                            "backup_rpo": "0s synchronous",
                        },
                        {
                            "cluster_id": "prod-eu-central-1-core",
                            "cloud": "AWS",
                            "workload": "EU SEPA Gateway & GDPR Data Vault",
                            "nodes": 36,
                            "monthly_cost_usd": 49200,
                            "autoscale_max_nodes": 96,
                            "backup_rpo": "0s synchronous",
                        },
                        {
                            "cluster_id": "prod-ml-gpu-fraud",
                            "cloud": "AWS",
                            "workload": "FraudGuard-v5 GNN Inference (L4 GPUs)",
                            "nodes": 12,
                            "monthly_cost_usd": 21400,
                            "autoscale_max_nodes": 28,
                            "backup_rpo": "15m snapshot",
                        },
                        {
                            "cluster_id": "prod-ap-southeast-1-edge",
                            "cloud": "AWS",
                            "workload": "APAC Clearing Edge & Webhook Dispatch",
                            "nodes": 10,
                            "monthly_cost_usd": 12800,
                            "autoscale_max_nodes": 32,
                            "backup_rpo": "5m async",
                        },
                    ]
                ),
            },
            {
                "title": "Q1 2027 Board Memo: Product Roadmap & Gross Margin Targets",
                "filename": "Q1_2027_Board_Memo_Roadmap.pdf",
                "source_type": "pdf",
                "department": "Finance",
                "confidentiality": "Restricted",
                "tags": ["board", "roadmap", "gross-margin", "runway", "strategy"],
                "pages": [
                    (
                        "Executive Financial Highlights (Q1 2027 Board Briefing). Acme FinTech closed Q4 2026 with a 78.4% "
                        "blended SaaS and payments gross margin, up 390 basis points year-over-year driven by direct Acquirer-B "
                        "interchange optimization. Cash reserves stand at $46.2M, providing 38 months of runway at current net "
                        "burn ahead of planned Series C expansion.\n\n"
                        "2027 Strategic Initiatives. First, launch Automated Treasury Yield Accounts in Q2 2027 allowing enterprise "
                        "merchants to earn 4.65% APY on idle settlement balances. Second, expand direct local clearing licenses "
                        "in Brazil (PIX) and Singapore (FAST) to lift gross margin to our 82.0% year-end target."
                    ),
                ],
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
                "tags": ["fda", "clinical-trial", "vb-774", "dosage", "oncology"],
                "pages": [
                    (
                        "Compound VB-774 is a selective kinase inhibitor undergoing Phase IIb randomized double-blind "
                        "evaluation across 14 oncology research centers (n=240 patients).\n\n"
                        "Dosage Regimen: Cohort A receives 150mg oral VB-774 twice daily; Cohort B receives 225mg "
                        "once daily; Control arm receives standard-of-care placebo. Primary endpoint is Progression-Free "
                        "Survival (PFS) at 24 weeks, with secondary endpoints covering Overall Response Rate (ORR) and "
                        "ctDNA molecular clearance at Week 8.\n\n"
                        "Interim Safety Review: Grade 3 adverse events remained below 4.2%, well within FDA IND-88412 "
                        "safety thresholds. Biomarker response rate in EGFR-positive patients reached 68.4%."
                    ),
                    (
                        "Pharmacokinetics & Dosing Criteria: VB-774 exhibits a mean plasma elimination half-life of 14.6 hours "
                        "and 84% oral bioavailability when taken with food. Eligible patients must have histologically confirmed "
                        "Stage IIIB/IV NSCLC with ECOG performance status 0-1 and confirmed EGFR-T790M mutation.\n\n"
                        "Data Safety Monitoring Board (DSMB): An independent DSMB reviews unblinded safety listings every 60 days "
                        "with a mandatory futility stopping rule if Grade 3+ hepatotoxicity exceeds 8.0% in either active cohort."
                    ),
                ],
            },
            {
                "title": "Notion: HIPAA & 21 CFR Part 11 Lab Data Governance",
                "filename": "notion_hipaa_part11_governance.md",
                "source_type": "notion",
                "department": "Security & Compliance",
                "confidentiality": "Confidential",
                "tags": ["hipaa", "fda", "compliance", "audit", "part-11"],
                "content": (
                    "# HIPAA & FDA 21 CFR Part 11 Governance\n\n"
                    "## Electronic Signatures & Immutable Audit Trails\n"
                    "Every genomic assay upload and RAG query at Vanguard BioLabs is logged with user identity, "
                    "UTC timestamp, and SHA-256 document checksum to satisfy FDA 21 CFR Part 11 electronic record rules. "
                    "Electronic sign-offs on batch release and clinical protocol amendments require step-up MFA re-authentication.\n\n"
                    "## PHI De-Identification\n"
                    "Patient identifiers are stripped via Safe Harbor de-identification prior to vector indexing. "
                    "All 18 HIPAA Safe Harbor identifiers (names, MRNs, exact birth dates, ZIP-5 prefixes) are replaced by "
                    "salted study subject codes (e.g., SUBJ-4410). No Protected Health Information (PHI) ever leaves "
                    "Vanguard BioLabs' isolated tenant namespace.\n\n"
                    "## Validation & Record Retention\n"
                    "All GxP computerized systems follow GAMP 5 Category 4 validation protocols, and Electronic Trial Master "
                    "File (eTMF) records are retained in immutable storage for 15 years post-marketing authorization."
                ),
            },
            {
                "title": "CSV Export: High-Throughput Assay Screening Results",
                "filename": "assay_screening_batch_42.csv",
                "source_type": "db_dump",
                "department": "Data & Analytics",
                "confidentiality": "Confidential",
                "tags": ["assay", "ic50", "csv", "genomics", "kinase"],
                "content": (
                    "batch,compound_id,target,ic50_nm,selectivity_index,half_life_min,status\n"
                    "batch-42,VB-774,EGFR-T790M,1.8,420,92,APPROVED_PHASE_2B\n"
                    "batch-42,VB-810,KRAS-G12C,4.5,185,54,PRECLINICAL_TOX\n"
                    "batch-42,VB-902,ALK-L1196M,0.9,610,118,LEAD_OPTIMIZATION\n"
                    "batch-42,VB-915,BRAF-V600E,3.2,290,71,IND_ENABLING\n"
                    "batch-42,VB-945,RET-M918T,2.1,375,88,LEAD_OPTIMIZATION\n"
                    "batch-42,VB-960,MET-D1228N,5.8,140,43,DISCOVERY_HOLD\n"
                    "batch-42,VB-978,ROS1-G2032R,1.4,495,104,IND_ENABLING\n"
                    "batch-42,VB-991,HER2-YVMA,6.3,115,39,ARCHIVED\n"
                ),
            },
            {
                "title": "SOP-LAB-309: Cold-Chain Biorepository & Cryogenic Sample Handling",
                "filename": "SOP_LAB_309_Cold_Chain_Biorepository.pdf",
                "source_type": "pdf",
                "department": "Operations",
                "confidentiality": "Internal",
                "tags": ["sop", "cold-chain", "cryogenic", "biorepository", "freezer"],
                "pages": [
                    (
                        "Section 1: Storage Temperature Tiers (SOP-LAB-309). Clinical plasma and PBMC biospecimens are stored "
                        "in redundant -80°C ultra-low freezers with CO2 backup cylinders, while viable tumor organoids and master "
                        "cell banks are archived in vapor-phase liquid nitrogen tanks maintained at -196°C.\n\n"
                        "Section 2: Continuous Telemetry & Excursion Response. NIST-traceable wireless probes record freezer "
                        "temperatures every 60 seconds. If any -80°C unit rises above -70°C for more than 10 consecutive minutes, "
                        "automated SMS and PagerDuty alarms dispatch Lab Ops personnel within 15 minutes to relocate specimen racks "
                        "to validated standby unit ULT-BACKUP-03."
                    ),
                    (
                        "Section 3: Chain-of-Custody Barcoding. Every 2D DataMatrix cryovial scan logs operator ID, rack coordinates, "
                        "freeze-thaw cycle count (hard maximum of 3 freeze-thaw cycles for ctDNA plasma aliquots), and dry-ice "
                        "courier temperature loggers before external shipment."
                    ),
                ],
            },
            {
                "title": "Notion: NGS Bioinformatics Pipeline v4.2 Architecture (NGS-PIPE-v4)",
                "filename": "notion_ngs_bioinformatics_pipeline_v4.md",
                "source_type": "notion",
                "department": "Engineering",
                "confidentiality": "Internal",
                "tags": ["ngs", "bioinformatics", "genomics", "ctdna", "aws-batch"],
                "content": (
                    "# NGS Bioinformatics Pipeline Architecture (NGS-PIPE-v4)\n\n"
                    "## End-to-End Variant Calling Workflow\n"
                    "NGS-PIPE-v4 processes Whole-Exome Sequencing (WES) and circulating tumor DNA (ctDNA) libraries on AWS Batch "
                    "spot/on-demand hybrid queues using Nextflow DSL2 containers pinned by SHA-256 digest:\n"
                    "1. Adapter trimming & quality filtering via fastp (Phred Q30 threshold >= 92%).\n"
                    "2. Reference genome alignment with BWA-MEM2 against GRCh38-alt-aware.\n"
                    "3. UMI duplicate consensus collapsing and dual somatic variant calling via Mutect2 + Strelka2 consensus.\n\n"
                    "## Depth, Throughput & Reproducibility\n"
                    "Clinical ctDNA assays enforce a minimum deduplicated coverage depth of 500x (2,500x raw) to resolve "
                    "low-frequency resistance mutations. Median pipeline turnaround time from FASTQ ingestion to annotated VCF "
                    "clinical report is 4.5 hours at an average compute cost of $11.40 per sample."
                ),
            },
            {
                "title": "FDA Pre-IND & Breakthrough Therapy Briefing Package — VB-902",
                "filename": "FDA_PreIND_Briefing_VB902.pdf",
                "source_type": "pdf",
                "department": "Regulatory Affairs",
                "confidentiality": "Restricted",
                "tags": ["fda", "pre-ind", "vb-902", "toxicology", "cns"],
                "pages": [
                    (
                        "Section 1: Compound VB-902 Target Product Profile. VB-902 is a next-generation macrocyclic ALK inhibitor "
                        "engineered to overcome the ALK-L1196M gatekeeper mutation and G1202R solvent-front resistance with an "
                        "enzymatic IC50 of 0.9 nM and a 610-fold selectivity index over off-target TRKB.\n\n"
                        "Section 2: Preclinical GLP Toxicology & CNS Penetration. In 28-day GLP repeat-dose toxicology studies "
                        "in cynomolgus monkeys, VB-902 demonstrated a No-Observed-Adverse-Effect Level (NOAEL) of 45 mg/kg/day "
                        "with zero QTc prolongation on telemetry. Crucially, brain penetration achieved an unbound brain-to-plasma "
                        "ratio Kp,uu of 0.72, supporting efficacy in patients with CNS brain metastases."
                    ),
                    (
                        "Section 3: Regulatory Timeline. Vanguard BioLabs plans IND submission in Q2 2027 with Phase I "
                        "first-in-human dose escalation targeted for Q3 2027 across 5 US academic oncology centers."
                    ),
                ],
            },
            {
                "title": "Notion: Quality Investigation CAPA-418 — HPLC Calibration Drift",
                "filename": "notion_capa_418_hplc_investigation.md",
                "source_type": "notion",
                "department": "Manufacturing & QA",
                "confidentiality": "Confidential",
                "tags": ["capa", "qa", "hplc", "gmp", "deviation"],
                "content": (
                    "# Quality Investigation & CAPA Report: CAPA-418\n\n"
                    "## Deviation Summary\n"
                    "During routine release purity testing of API lot GMP-LOT-2026-19 (Compound VB-774), analytical instrument "
                    "Agilent HPLC-04 exhibited a 1.8% retention-time drift beyond the +/-1.0% system suitability specification. "
                    "Testing was halted immediately and lot GMP-LOT-2026-19 was re-tested on qualified backup instrument HPLC-02, "
                    "confirming 99.1% assay purity with zero product quality impact.\n\n"
                    "## Root Cause Analysis\n"
                    "Tear-down inspection identified a partially occluded stainless-steel C18 column inlet frit after 1,400 "
                    "cumulative injections, exceeding preventive replacement guidance.\n\n"
                    "## Corrective & Preventive Actions (CAPA-418)\n"
                    "1. Reduced mandatory C18 analytical column retirement limit from 1,500 to 900 cumulative injections across "
                    "all QC labs.\n"
                    "2. Configured Chromeleon CDS software to enforce automated 6-injection system-suitability RSD checks "
                    "(RSD <= 0.5%) before unlocking batch sequence runs."
                ),
            },
            {
                "title": "PostgreSQL Dump: Clinical Trial Site Enrollment & Screen Failure Log",
                "filename": "clinical_trial_site_enrollment.sql",
                "source_type": "db_dump",
                "department": "Clinical Research",
                "confidentiality": "Confidential",
                "tags": ["enrollment", "sites", "sql", "clinical-ops", "oncology"],
                "content": (
                    "CREATE TABLE trial_site_enrollment (\n"
                    "  site_id VARCHAR(16) PRIMARY KEY,\n"
                    "  institution_name VARCHAR(120),\n"
                    "  country VARCHAR(32),\n"
                    "  target_patients INTEGER,\n"
                    "  enrolled_patients INTEGER,\n"
                    "  screen_failure_pct NUMERIC(4,1),\n"
                    "  protocol_deviations INTEGER\n"
                    ");\n\n"
                    "INSERT INTO trial_site_enrollment VALUES ('SITE-01', 'Dana-Farber Cancer Institute', 'USA', 30, 28, 14.2, 0);\n"
                    "INSERT INTO trial_site_enrollment VALUES ('SITE-02', 'MD Anderson Cancer Center', 'USA', 35, 34, 16.0, 1);\n"
                    "INSERT INTO trial_site_enrollment VALUES ('SITE-03', 'Memorial Sloan Kettering', 'USA', 28, 25, 17.5, 0);\n"
                    "INSERT INTO trial_site_enrollment VALUES ('SITE-04', 'Mayo Clinic Comprehensive Cancer', 'USA', 22, 20, 19.1, 1);\n"
                    "INSERT INTO trial_site_enrollment VALUES ('SITE-05', 'Gustave Roussy Institute', 'France', 25, 22, 20.4, 0);\n"
                    "INSERT INTO trial_site_enrollment VALUES ('SITE-06', 'Charite Universitatsmedizin Berlin', 'Germany', 20, 18, 21.8, 1);\n"
                    "INSERT INTO trial_site_enrollment VALUES ('SITE-07', 'Royal Marsden NHS Trust', 'UK', 20, 19, 18.0, 0);\n"
                    "INSERT INTO trial_site_enrollment VALUES ('SITE-08', 'Princess Margaret Cancer Centre', 'Canada', 20, 17, 21.0, 0);\n\n"
                    "Summary: Across top 8 sites, 183 of 200 targeted patients are enrolled (91.5% enrollment completion) with an average screen failure rate of 18.5% and only 3 minor protocol deviations total."
                ),
            },
            {
                "title": "cGMP Drug Substance Manufacturing & Batch Release Specification",
                "filename": "cGMP_VB774_Batch_Release_Spec.pdf",
                "source_type": "pdf",
                "department": "Manufacturing & QA",
                "confidentiality": "Confidential",
                "tags": ["cgmp", "manufacturing", "purity", "ich-q3d", "stability"],
                "pages": [
                    (
                        "Section 1: API Release Criteria for Compound VB-774 (Reference Lot GMP-LOT-2026-19). Every clinical drug "
                        "substance lot must achieve HPLC assay purity >= 98.5% (anhydrous basis), single unspecified impurity <= 0.10%, "
                        "and water content <= 0.5% by Karl Fischer titration.\n\n"
                        "Section 2: Elemental Impurities & ICH Q3D Compliance. Because Step 4 synthesis employs a Suzuki palladium "
                        "coupling catalyst, residual palladium must be verified below 10 ppm by ICP-MS prior to Qualified Person (QP) "
                        "release. Endotoxin levels are capped below 0.25 EU/mg."
                    ),
                    (
                        "Section 3: Stability & Shelf-Life Program. Long-term ICH Q1A stability chambers (25°C / 60% RH) and "
                        "accelerated chambers (40°C / 75% RH) support a validated 36-month shelf life in HDPE drums with double "
                        "LDPE nitrogen-purged liners."
                    ),
                ],
            },
            {
                "title": "Notion: Biomarker Companion Diagnostic (CDx) Partnership Guide",
                "filename": "notion_biomarker_cdx_partnership.md",
                "source_type": "notion",
                "department": "Clinical Research",
                "confidentiality": "Internal",
                "tags": ["cdx", "biomarker", "liquid-biopsy", "egfr", "alk"],
                "content": (
                    "# Biomarker Companion Diagnostic (CDx) Co-Development Guide\n\n"
                    "## Liquid Biopsy Panel Performance\n"
                    "Vanguard BioLabs is co-developing a plasma ctDNA Companion Diagnostic (CDx) assay with HelixDx to identify "
                    "EGFR-T790M and ALK-L1196M resistance mutations directly from a 10mL Streck cell-free DNA blood draw. "
                    "Analytical validation demonstrated a limit of detection (LoD) down to 0.15% Variant Allele Frequency (VAF), "
                    "98.2% analytical sensitivity, and 99.4% specificity against tissue biopsy concordance.\n\n"
                    "## PMA Bridging Strategy\n"
                    "Retrospective plasma aliquots from all 240 Phase IIb VB-774 subjects are stored in biorepository -80°C "
                    "freezers to support concurrent FDA Premarket Approval (PMA) bridging alongside the Phase III NDA submission."
                ),
            },
            {
                "title": "JSON Export: Patent Portfolio & IP Exclusivity Schedule",
                "filename": "patent_portfolio_exclusivity.json",
                "source_type": "db_dump",
                "department": "Legal & Risk",
                "confidentiality": "Restricted",
                "tags": ["patents", "ip", "exclusivity", "json", "legal"],
                "content": json.dumps(
                    [
                        {
                            "patent_number": "US-11842901-B2",
                            "compound": "VB-774",
                            "claim_type": "Composition of Matter",
                            "jurisdiction": "United States",
                            "status": "Granted",
                            "expiry_date": "2041-09-14",
                        },
                        {
                            "patent_number": "EP-4019284-B1",
                            "compound": "VB-774",
                            "claim_type": "Composition of Matter & Polymorph Form A",
                            "jurisdiction": "European Patent Office",
                            "status": "Granted",
                            "expiry_date": "2041-09-14",
                        },
                        {
                            "patent_number": "WO-2025-188420",
                            "compound": "VB-902",
                            "claim_type": "Macrocyclic ALK Inhibitor Scaffold",
                            "jurisdiction": "PCT Worldwide",
                            "status": "Published / National Phase",
                            "expiry_date": "2045-03-22",
                        },
                        {
                            "patent_number": "US-12019442-A1",
                            "compound": "VB-945",
                            "claim_type": "Selective RET Kinase Inhibitor",
                            "jurisdiction": "United States",
                            "status": "Allowed",
                            "expiry_date": "2044-11-08",
                        },
                        {
                            "patent_number": "US-11977310-B2",
                            "compound": "NGS-PIPE-v4",
                            "claim_type": "UMI Error-Suppressed ctDNA Calling Method",
                            "jurisdiction": "United States",
                            "status": "Granted",
                            "expiry_date": "2043-06-30",
                        },
                    ]
                ),
            },
            {
                "title": "Clinical Safety & Pharmacovigilance (PV) Reporting Manual",
                "filename": "Pharmacovigilance_SAE_Reporting_Manual.pdf",
                "source_type": "pdf",
                "department": "Regulatory Affairs",
                "confidentiality": "Public",
                "tags": ["pharmacovigilance", "sae", "susar", "medwatch", "fda"],
                "pages": [
                    (
                        "Section 1: Expedited SUSAR Reporting Timelines. Investigators must report any Serious Adverse Event (SAE) "
                        "to the Vanguard Pharmacovigilance safety desk within 24 hours of awareness. Fatal or life-threatening "
                        "Suspected Unexpected Serious Adverse Reactions (SUSARs) require expedited FDA MedWatch / E2B(R3) "
                        "submission within 7 calendar days, while all other non-fatal SUSARs must be filed within 15 calendar days.\n\n"
                        "Section 2: Coding & Aggregate Safety Reviews. All adverse events are coded using MedDRA v27.1 and "
                        "graded per NCI CTCAE v5.0. Aggregate Development Safety Update Reports (DSURs) are reconciled quarterly "
                        "and submitted annually to FDA and EMA regulatory authorities."
                    ),
                ],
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
    """Idempotently seeds two isolated enterprise tenants with rich multi-format documents & eval benchmarks."""
    now = datetime.now(timezone.utc).isoformat()
    ingestor = IngestionService()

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
            existing_filenames = {
                row["filename"]
                for row in conn.execute(
                    "SELECT filename FROM documents WHERE tenant_id = ?",
                    (t["tenant_id"],),
                ).fetchall()
            }

        for doc in t["docs"]:
            if doc["filename"] in existing_filenames:
                continue
            ingestor.ingest_document(
                tenant_id=t["tenant_id"],
                uploaded_by=user_id,
                title=doc["title"],
                filename=doc["filename"],
                source_type=doc["source_type"],
                department=doc["department"],
                confidentiality=doc["confidentiality"],
                tags=doc["tags"],
                text_sections=_doc_sections(doc),
            )

    _seed_eval_cases_if_missing(now)
