from __future__ import annotations

import json


def _acme_contracts_sql() -> str:
    accounts = [
        ("CTR-901", "GlobalBank Holdings", "NA", 480000, 128.50, "Platinum 99.995%", "Q2-2027"),
        ("CTR-902", "NordicPay Group", "EMEA", 320000, 119.00, "Gold 99.99%", "Q3-2027"),
        ("CTR-903", "Meridian Capital", "NA", 610000, 134.20, "Platinum 99.995%", "Q1-2027"),
        ("CTR-904", "Helvetia Clearing AG", "EMEA", 440000, 124.80, "Platinum 99.995%", "Q4-2027"),
        ("CTR-905", "PacificTrade Logistics", "APAC", 290000, 116.50, "Gold 99.99%", "Q2-2027"),
        ("CTR-906", "Vortex Commerce Inc", "NA", 385000, 131.00, "Platinum 99.995%", "Q3-2027"),
        ("CTR-907", "Iberia FinServices", "EMEA", 265000, 112.40, "Gold 99.99%", "Q1-2028"),
        ("CTR-908", "Apex Retail Treasury", "NA", 390000, 122.90, "Platinum 99.995%", "Q4-2027"),
        ("CTR-909", "Thames Clearing House", "EMEA", 515000, 129.40, "Platinum 99.995%", "Q2-2027"),
        ("CTR-910", "Sakura Merchant Network", "APAC", 345000, 121.60, "Gold 99.99%", "Q3-2027"),
        ("CTR-911", "Cascadia B2B Payments", "NA", 275000, 118.20, "Gold 99.99%", "Q1-2028"),
        ("CTR-912", "Rhine Treasury Partners", "EMEA", 420000, 126.10, "Platinum 99.995%", "Q4-2027"),
        ("CTR-913", "Southern Cross Commerce", "APAC", 240000, 114.80, "Gold 99.99%", "Q2-2027"),
        ("CTR-914", "Andes Settlement Corp", "LATAM", 210000, 111.50, "Standard 99.95%", "Q3-2027"),
        ("CTR-915", "Liberty Payroll Systems", "NA", 530000, 133.70, "Platinum 99.995%", "Q1-2028"),
        ("CTR-916", "Baltic FinTech Ventures", "EMEA", 195000, 115.20, "Standard 99.95%", "Q4-2027"),
        ("CTR-917", "Harborview Asset Ops", "NA", 460000, 127.80, "Platinum 99.995%", "Q2-2027"),
        ("CTR-918", "Straits Digital Clearing", "APAC", 360000, 125.00, "Platinum 99.995%", "Q3-2027"),
        ("CTR-919", "Alpen Freight Finance", "EMEA", 285000, 117.90, "Gold 99.99%", "Q1-2028"),
        ("CTR-920", "Redwood SaaS Billing", "NA", 410000, 130.50, "Platinum 99.995%", "Q4-2027"),
        ("CTR-921", "Solstice Travel Clearing", "EMEA", 335000, 120.30, "Gold 99.99%", "Q2-2027"),
        ("CTR-922", "Kansai Enterprise Rail", "APAC", 310000, 119.80, "Gold 99.99%", "Q3-2027"),
        ("CTR-923", "Midwest Logistics Pay", "NA", 255000, 113.60, "Gold 99.99%", "Q1-2028"),
        ("CTR-924", "Benelux Merchant Trust", "EMEA", 395000, 124.20, "Platinum 99.995%", "Q4-2027"),
        ("CTR-925", "Gulfstream Treasury Ltd", "MEA", 470000, 129.90, "Platinum 99.995%", "Q2-2027"),
        ("CTR-926", "MapleLeaf Payroll Cloud", "NA", 305000, 122.10, "Gold 99.99%", "Q3-2027"),
        ("CTR-927", "Aurelia Luxury Retail", "EMEA", 280000, 116.70, "Gold 99.99%", "Q1-2028"),
        ("CTR-928", "Seoul Mobility Payments", "APAC", 350000, 126.40, "Platinum 99.995%", "Q4-2027"),
        ("CTR-929", "Rio Marketplace Holdings", "LATAM", 230000, 115.00, "Standard 99.95%", "Q2-2027"),
        ("CTR-930", "Summit Healthcare Billing", "NA", 495000, 132.10, "Platinum 99.995%", "Q3-2027"),
        ("CTR-931", "Celtic Cross-Border FX", "EMEA", 315000, 121.00, "Gold 99.99%", "Q1-2028"),
        ("CTR-932", "Melbourne AgriTrade Pay", "APAC", 260000, 117.40, "Gold 99.99%", "Q4-2027"),
        ("CTR-933", "Keystone Insurance Ops", "NA", 435000, 125.60, "Platinum 99.995%", "Q2-2027"),
        ("CTR-934", "Milan Wholesale Clearing", "EMEA", 295000, 118.50, "Gold 99.99%", "Q3-2027"),
        ("CTR-935", "Atlas Cloud Marketplace", "NA", 560000, 136.40, "Platinum 99.995%", "Q1-2028"),
        ("CTR-936", "Doha Trade Finance Hub", "MEA", 425000, 123.80, "Platinum 99.995%", "Q4-2027"),
    ]
    extra_regions = [
        ("NA", "Platinum 99.995%"), ("EMEA", "Gold 99.99%"), ("APAC", "Gold 99.99%"),
        ("NA", "Gold 99.99%"), ("EMEA", "Platinum 99.995%"), ("LATAM", "Standard 99.95%"),
    ]
    extra_names = [
        "Silverline Clearing Corp", "Boreal Treasury Systems", "Caspian Logistics Pay",
        "Veridian Health Billing", "Pinnacle Freight Rail", "Solis Energy Settlements",
        "Kestrel Aviation Clearing", "Northstar Payroll Group", "Danube Merchant Services",
        "Coral Sea Commerce Ltd", "Tundra Cloud FinOps", "Savannah Mobile Payments",
        "Granite Commercial Bank", "Osprey B2B Treasury", "Zephyr E-Commerce Hub",
        "Ironclad InsurTech Pay", "Saffron Retail Network", "Mariner Maritime Clearing",
        "Polaris SaaS Billing", "Vanguardia LatAm Rail", "Emerald Isle Payments",
        "Highland Asset Settlement", "Canyon Utilities Pay", "Clearwater Telecom Ops",
        "Orchid Consumer Finance", "Trident Global Escrow", "Amber Trade Clearing",
        "Fjord Shipping Treasury", "Sequoia Venture Ops", "Valiant Fleet Payments",
        "Beacon Cross-Border FX", "Horizon Media Billing", "Cobalt Manufacturing Pay",
        "Crestline Hospital Group", "Merino Export Finance", "Lumen Wholesale Clearing",
        "Sterling FX Settlement", "Argon Cloud Commerce", "NovaPay Enterprise EU",
    ]
    quarters = ["Q1-2027", "Q2-2027", "Q3-2027", "Q4-2027", "Q1-2028", "Q2-2028"]
    for idx, name in enumerate(extra_names, start=937):
        reg, sla = extra_regions[idx % len(extra_regions)]
        acv = 185000 + ((idx * 17321) % 340000)
        acv = (acv // 5000) * 5000
        nrr = 112.0 + ((idx * 3.7) % 21.5)
        accounts.append((f"CTR-{idx}", name, reg, acv, round(nrr, 2), sla, quarters[idx % len(quarters)]))

    lines = [
        "CREATE TABLE enterprise_contracts (\n"
        "  contract_id VARCHAR(32) PRIMARY KEY,\n"
        "  account_name VARCHAR(120),\n"
        "  region VARCHAR(24),\n"
        "  annual_contract_value_usd INTEGER,\n"
        "  net_revenue_retention_pct NUMERIC(5,2),\n"
        "  sla_tier VARCHAR(32),\n"
        "  renewal_quarter VARCHAR(16)\n"
        ");",
        "Total Acme FinTech Enterprise ARR across top 3 accounts is $1,410,000 with an average Net Revenue Retention (NRR) of 127.2%. "
        "Across all 8 flagship enterprise contracts (CTR-901 through CTR-908), Enterprise ARR reaches $3,180,000 with gross logo churn below 1.4% annually. "
        "Across the full 75-account global enterprise book (CTR-901 through CTR-975), total contracted Enterprise ARR exceeds $26,800,000 with 122.9% weighted NRR.",
    ]
    for cid, acct, reg, acv, nrr, sla, qtr in accounts:
        lines.append(
            f"INSERT INTO enterprise_contracts VALUES ('{cid}', '{acct}', '{reg}', {acv}, {nrr:.2f}, '{sla}', '{qtr}');"
        )
    lines.append(
        "CREATE TABLE quarterly_expansion_events (\n"
        "  event_id VARCHAR(32) PRIMARY KEY,\n"
        "  contract_id VARCHAR(32),\n"
        "  expansion_type VARCHAR(64),\n"
        "  incremental_arr_usd INTEGER,\n"
        "  effective_quarter VARCHAR(16)\n"
        ");"
    )
    expansions = [
        ("EXP-401", "CTR-901", "FedNow T+0 Instant Disbursement Add-On", 95000, "Q4-2026"),
        ("EXP-402", "CTR-903", "Multi-Region EU-SEPA Active-Active Upgrade", 125000, "Q4-2026"),
        ("EXP-403", "CTR-906", "FraudGuard-v5 GNN Ring Detection Module", 72000, "Q4-2026"),
        ("EXP-404", "CTR-909", "Treasury FX Automated Hedging FX-882 Tier", 88000, "Q1-2027"),
        ("EXP-405", "CTR-915", "Platinum 2,500 req/s Dedicated Burst Pool", 110000, "Q1-2027"),
        ("EXP-406", "CTR-918", "APAC FAST & PayNow Clearing Rail License", 64000, "Q1-2027"),
        ("EXP-407", "CTR-930", "HIPAA/PCI Isolated Nitro Vault Enclave", 105000, "Q1-2027"),
        ("EXP-408", "CTR-935", "Global 38-Currency Treasury Yield Beta", 140000, "Q1-2027"),
    ]
    for eid, cid, etype, inc, qtr in expansions:
        lines.append(
            f"INSERT INTO quarterly_expansion_events VALUES ('{eid}', '{cid}', '{etype}', {inc}, '{qtr}');"
        )
    return "\n\n".join(lines)


def _acme_corridors_csv() -> str:
    rows = [
        "corridor_code,quarter,region,auth_approval_pct,p99_latency_ms,chargeback_ratio_pct,monthly_volume_usd_m,fraud_engine,settlement_rail",
        "US-DOM,Q4-2026,North America,98.94,38,0.07,412.5,FraudGuard-v5,FedNow-RTP",
        "US-DOM,Q3-2026,North America,98.81,40,0.08,389.2,FraudGuard-v5,FedNow-RTP",
        "US-DOM,Q2-2026,North America,98.65,43,0.09,361.0,FraudGuard-v4,ACH-SameDay",
        "EU-SEPA,Q4-2026,Europe,98.61,44,0.08,286.0,FraudGuard-v5,SEPA-Instant",
        "EU-SEPA,Q3-2026,Europe,98.48,46,0.09,264.5,FraudGuard-v5,SEPA-Instant",
        "EU-SEPA,Q2-2026,Europe,98.29,51,0.10,248.1,FraudGuard-v4,SEPA-Core",
        "UK-FPS,Q4-2026,United Kingdom,99.12,35,0.06,164.2,FraudGuard-v5,FasterPayments",
        "UK-FPS,Q3-2026,United Kingdom,99.04,37,0.06,155.8,FraudGuard-v5,FasterPayments",
        "UK-FPS,Q2-2026,United Kingdom,98.90,39,0.07,147.0,FraudGuard-v4,FasterPayments",
        "CA-EFT,Q4-2026,Canada,98.40,47,0.09,94.8,FraudGuard-v5,Interac-EFT",
        "CA-EFT,Q3-2026,Canada,98.22,49,0.10,88.4,FraudGuard-v5,Interac-EFT",
        "APAC-SG,Q4-2026,Singapore,98.85,51,0.05,128.4,FraudGuard-v5,FAST-PayNow",
        "APAC-SG,Q3-2026,Singapore,98.71,54,0.06,119.0,FraudGuard-v5,FAST-PayNow",
        "APAC-JP,Q4-2026,Japan,97.92,58,0.04,89.6,FraudGuard-v5,Zengin-Core",
        "APAC-JP,Q3-2026,Japan,97.80,61,0.05,84.1,FraudGuard-v5,Zengin-Core",
        "AU-NPP,Q4-2026,Australia,98.78,49,0.08,73.1,FraudGuard-v5,NPP-Osko",
        "AU-NPP,Q3-2026,Australia,98.60,52,0.08,68.9,FraudGuard-v5,NPP-Osko",
        "NZ-SBCS,Q4-2026,New Zealand,98.54,53,0.07,34.2,FraudGuard-v5,PaymentsNZ",
        "CH-SIC,Q4-2026,Switzerland,99.05,36,0.04,112.7,FraudGuard-v5,SIC-Instant",
        "SE-SWISH,Q4-2026,Sweden,98.96,39,0.05,67.4,FraudGuard-v5,BiR-Swish",
        "NL-IDEAL,Q4-2026,Netherlands,99.18,34,0.05,98.3,FraudGuard-v5,iDEAL-SEPA",
        "DE-GIRO,Q4-2026,Germany,98.74,41,0.07,141.6,FraudGuard-v5,SEPA-Instant",
        "FR-CB,Q4-2026,France,98.52,43,0.08,118.9,FraudGuard-v5,CartesBancaires",
        "ES-BIZUM,Q4-2026,Spain,98.33,48,0.09,62.5,FraudGuard-v5,Iberpay-SNCE",
        "IT-MYBANK,Q4-2026,Italy,98.15,50,0.10,59.0,FraudGuard-v5,SEPA-Instant",
        "PL-BLIK,Q4-2026,Poland,98.44,46,0.08,47.8,FraudGuard-v5,ExpressElixir",
        "LATAM-BR,Q4-2026,Brazil,94.35,76,0.24,61.0,FraudGuard-v5,PIX-Direct",
        "LATAM-BR,Q3-2026,Brazil,93.80,82,0.29,54.2,FraudGuard-v5,PIX-Partner",
        "LATAM-MX,Q4-2026,Mexico,95.10,68,0.19,48.5,FraudGuard-v5,SPEI-Instant",
        "LATAM-MX,Q3-2026,Mexico,94.65,73,0.22,43.9,FraudGuard-v5,SPEI-Instant",
        "LATAM-CO,Q4-2026,Colombia,94.88,74,0.21,29.4,FraudGuard-v5,PSE-ACH",
        "LATAM-CL,Q4-2026,Chile,96.12,64,0.15,31.8,FraudGuard-v5,TEF-Chile",
        "MEA-AE,Q4-2026,UAE,97.45,62,0.11,52.3,FraudGuard-v5,UAEFTS-IPP",
        "MEA-SA,Q4-2026,Saudi Arabia,97.20,65,0.12,44.7,FraudGuard-v5,SARIE-Mada",
        "APAC-HK,Q4-2026,Hong Kong,98.69,50,0.06,91.5,FraudGuard-v5,HK-FPS",
        "APAC-KR,Q4-2026,South Korea,98.31,55,0.07,78.2,FraudGuard-v5,KFTC-OpenBank",
        "APAC-IN,Q4-2026,India,96.85,63,0.13,66.4,FraudGuard-v5,UPI-IMPS",
        "AF-ZA,Q4-2026,South Africa,96.40,71,0.16,27.6,FraudGuard-v5,PayShap-RTC",
    ]
    # Expand historical quarterly telemetry across Q1-2026, Q2-2026, Q3-2026 for all major corridors
    base_corridors = [
        ("US-DOM", "North America", 98.94, 38, 0.07, 412.5, "FedNow-RTP"),
        ("EU-SEPA", "Europe", 98.61, 44, 0.08, 286.0, "SEPA-Instant"),
        ("UK-FPS", "United Kingdom", 99.12, 35, 0.06, 164.2, "FasterPayments"),
        ("CA-EFT", "Canada", 98.40, 47, 0.09, 94.8, "Interac-EFT"),
        ("APAC-SG", "Singapore", 98.85, 51, 0.05, 128.4, "FAST-PayNow"),
        ("APAC-JP", "Japan", 97.92, 58, 0.04, 89.6, "Zengin-Core"),
        ("AU-NPP", "Australia", 98.78, 49, 0.08, 73.1, "NPP-Osko"),
        ("CH-SIC", "Switzerland", 99.05, 36, 0.04, 112.7, "SIC-Instant"),
        ("NL-IDEAL", "Netherlands", 99.18, 34, 0.05, 98.3, "iDEAL-SEPA"),
        ("DE-GIRO", "Germany", 98.74, 41, 0.07, 141.6, "SEPA-Instant"),
        ("FR-CB", "France", 98.52, 43, 0.08, 118.9, "CartesBancaires"),
        ("LATAM-BR", "Brazil", 94.35, 76, 0.24, 61.0, "PIX-Direct"),
        ("LATAM-MX", "Mexico", 95.10, 68, 0.19, 48.5, "SPEI-Instant"),
        ("MEA-AE", "UAE", 97.45, 62, 0.11, 52.3, "UAEFTS-IPP"),
        ("APAC-HK", "Hong Kong", 98.69, 50, 0.06, 91.5, "HK-FPS"),
        ("APAC-KR", "South Korea", 98.31, 55, 0.07, 78.2, "KFTC-OpenBank"),
        ("APAC-IN", "India", 96.85, 63, 0.13, 66.4, "UPI-IMPS"),
    ]
    for q_idx, (q_label, engine, lat_delta, vol_mult) in enumerate([
        ("Q1-2026", "FraudGuard-v4", 7, 0.84),
        ("Q4-2025", "FraudGuard-v4", 10, 0.79),
        ("Q3-2025", "FraudGuard-v4", 12, 0.74),
    ]):
        for code, region, appr, lat, cb, vol, rail in base_corridors:
            rows.append(
                f"{code},{q_label},{region},{appr - 0.18*(q_idx+1):.2f},{lat + lat_delta},{cb + 0.01*(q_idx+1):.2f},{vol * vol_mult:.1f},{engine},{rail}"
            )
    return "\n".join(rows) + "\n"


def _acme_infra_json() -> str:
    clusters = [
        {"cluster_id": "prod-us-east-1-core", "cloud": "AWS", "workload": "Payment Authorization & Ledger Primary", "nodes": 48, "monthly_cost_usd": 64800, "autoscale_max_nodes": 120, "backup_rpo": "0s synchronous", "tier": "Tier-0"},
        {"cluster_id": "prod-us-east-1-rds", "cloud": "AWS", "workload": "PostgreSQL Multi-AZ Settlement Ledger + PgBouncer", "nodes": 6, "monthly_cost_usd": 31200, "autoscale_max_nodes": 12, "backup_rpo": "0s synchronous", "tier": "Tier-0"},
        {"cluster_id": "prod-us-east-1-redis", "cloud": "AWS", "workload": "24h Idempotency Key & Rate-Limit Redis Cluster", "nodes": 18, "monthly_cost_usd": 14600, "autoscale_max_nodes": 36, "backup_rpo": "1m AOF", "tier": "Tier-0"},
        {"cluster_id": "prod-us-east-1-nitro", "cloud": "AWS", "workload": "PCI-DSS 4.0 Nitro Tokenization Vault Enclaves", "nodes": 12, "monthly_cost_usd": 18900, "autoscale_max_nodes": 24, "backup_rpo": "0s HSM sync", "tier": "Tier-0"},
        {"cluster_id": "prod-eu-central-1-core", "cloud": "AWS", "workload": "EU SEPA Gateway & GDPR Data Vault", "nodes": 36, "monthly_cost_usd": 49200, "autoscale_max_nodes": 96, "backup_rpo": "0s synchronous", "tier": "Tier-0"},
        {"cluster_id": "prod-eu-central-1-rds", "cloud": "AWS", "workload": "EU PostgreSQL Primary + Dedicated Reconciliation Replicas", "nodes": 5, "monthly_cost_usd": 24500, "autoscale_max_nodes": 10, "backup_rpo": "0s synchronous", "tier": "Tier-0"},
        {"cluster_id": "prod-eu-central-1-kafka", "cloud": "AWS", "workload": "SEPA Clearing & Audit WORM Event Bus (MSK)", "nodes": 9, "monthly_cost_usd": 13800, "autoscale_max_nodes": 18, "backup_rpo": "0s RF=3", "tier": "Tier-1"},
        {"cluster_id": "prod-ml-gpu-fraud", "cloud": "AWS", "workload": "FraudGuard-v5 XGBoost + GNN Inference (L4 GPUs)", "nodes": 12, "monthly_cost_usd": 21400, "autoscale_max_nodes": 28, "backup_rpo": "15m snapshot", "tier": "Tier-0"},
        {"cluster_id": "prod-ml-feature-store", "cloud": "AWS", "workload": "420-Feature Real-Time Velocity & Device Graph Store", "nodes": 16, "monthly_cost_usd": 17200, "autoscale_max_nodes": 32, "backup_rpo": "5m snapshot", "tier": "Tier-1"},
        {"cluster_id": "prod-ml-training-batch", "cloud": "AWS", "workload": "Weekly PSI Drift Detection & MLflow Retraining Pool", "nodes": 8, "monthly_cost_usd": 9400, "autoscale_max_nodes": 32, "backup_rpo": "1h S3", "tier": "Tier-2"},
        {"cluster_id": "prod-ap-southeast-1-edge", "cloud": "AWS", "workload": "APAC Clearing Edge & Webhook Dispatch", "nodes": 10, "monthly_cost_usd": 12800, "autoscale_max_nodes": 32, "backup_rpo": "5m async", "tier": "Tier-1"},
        {"cluster_id": "prod-ap-northeast-1-edge", "cloud": "AWS", "workload": "Japan Zengin Clearing Connector & FX Hedging Feed", "nodes": 8, "monthly_cost_usd": 10600, "autoscale_max_nodes": 20, "backup_rpo": "5m async", "tier": "Tier-1"},
        {"cluster_id": "prod-sa-east-1-edge", "cloud": "AWS", "workload": "Brazil PIX Direct Rail & LATAM Acquirer Routing", "nodes": 8, "monthly_cost_usd": 11100, "autoscale_max_nodes": 24, "backup_rpo": "5m async", "tier": "Tier-1"},
        {"cluster_id": "prod-sanctions-screening", "cloud": "AWS", "workload": "OFAC/EU/UK HMT 120ms Fuzzy Watchlist Screening Engine", "nodes": 10, "monthly_cost_usd": 12300, "autoscale_max_nodes": 24, "backup_rpo": "0s replicated", "tier": "Tier-0"},
        {"cluster_id": "prod-treasury-fx-engine", "cloud": "AWS", "workload": "FX-882 Automated 30-Day Forward Lock & Nostro Recon", "nodes": 6, "monthly_cost_usd": 8700, "autoscale_max_nodes": 16, "backup_rpo": "0s synchronous", "tier": "Tier-1"},
        {"cluster_id": "prod-webhook-dlq-workers", "cloud": "AWS", "workload": "HMAC-SHA256 Webhook Dispatcher & 8-Attempt Backoff DLQ", "nodes": 14, "monthly_cost_usd": 9800, "autoscale_max_nodes": 48, "backup_rpo": "1m SQS", "tier": "Tier-1"},
        {"cluster_id": "prod-observability-o11y", "cloud": "GCP", "workload": "OpenTelemetry Collector, Prometheus & Audit Archive", "nodes": 12, "monthly_cost_usd": 15400, "autoscale_max_nodes": 24, "backup_rpo": "15m GCS WORM", "tier": "Tier-1"},
        {"cluster_id": "prod-rag-knowledge-vault", "cloud": "AWS", "workload": "AegisRAG Multi-Tenant Hybrid Vector & Audit Engine", "nodes": 8, "monthly_cost_usd": 9200, "autoscale_max_nodes": 24, "backup_rpo": "5m encrypted", "tier": "Tier-1"},
        {"cluster_id": "prod-uk-london-fps-edge", "cloud": "AWS", "workload": "UK Faster Payments Scheme Direct Clearing Gateway", "nodes": 14, "monthly_cost_usd": 16800, "autoscale_max_nodes": 36, "backup_rpo": "0s synchronous", "tier": "Tier-0"},
        {"cluster_id": "prod-ch-zurich-sic-edge", "cloud": "AWS", "workload": "Swiss SIC Instant Clearing & Private Banking Vault", "nodes": 8, "monthly_cost_usd": 11900, "autoscale_max_nodes": 20, "backup_rpo": "0s synchronous", "tier": "Tier-1"},
        {"cluster_id": "prod-ca-central-eft", "cloud": "AWS", "workload": "Canada Interac EFT & Payroll Clearing Connectors", "nodes": 8, "monthly_cost_usd": 9600, "autoscale_max_nodes": 20, "backup_rpo": "5m async", "tier": "Tier-1"},
        {"cluster_id": "prod-au-sydney-npp", "cloud": "AWS", "workload": "Australia NPP Osko Real-Time Settlement Gateway", "nodes": 6, "monthly_cost_usd": 8400, "autoscale_max_nodes": 18, "backup_rpo": "5m async", "tier": "Tier-1"},
        {"cluster_id": "prod-mea-uae-clearing", "cloud": "AWS", "workload": "UAEFTS & SARIE Middle East Clearing Edge", "nodes": 6, "monthly_cost_usd": 8900, "autoscale_max_nodes": 16, "backup_rpo": "5m async", "tier": "Tier-1"},
        {"cluster_id": "prod-3ds2-acs-router", "cloud": "AWS", "workload": "EMV 3DS2 Frictionless Challenge Directory Server", "nodes": 10, "monthly_cost_usd": 11400, "autoscale_max_nodes": 28, "backup_rpo": "1m replicated", "tier": "Tier-0"},
        {"cluster_id": "prod-disputes-evidence", "cloud": "AWS", "workload": "Automated Chargeback Representment & Evidence Vault", "nodes": 6, "monthly_cost_usd": 6700, "autoscale_max_nodes": 16, "backup_rpo": "15m S3 lock", "tier": "Tier-2"},
        {"cluster_id": "prod-billing-metering", "cloud": "AWS", "workload": "Real-Time Interchange Fee & SLA Credit Metering Engine", "nodes": 8, "monthly_cost_usd": 8200, "autoscale_max_nodes": 20, "backup_rpo": "5m snapshot", "tier": "Tier-1"},
        {"cluster_id": "prod-dr-us-west-2-warm", "cloud": "AWS", "workload": "Warm Standby Regional Disaster Recovery Cluster", "nodes": 16, "monthly_cost_usd": 19500, "autoscale_max_nodes": 96, "backup_rpo": "0s cross-region", "tier": "Tier-0"},
        {"cluster_id": "prod-secops-siem-lake", "cloud": "GCP", "workload": "7-Year Immutable WORM SOC2/PCI Security Data Lake", "nodes": 10, "monthly_cost_usd": 13100, "autoscale_max_nodes": 24, "backup_rpo": "0s immutable", "tier": "Tier-0"},
    ]
    return json.dumps(clusters)


def _vanguard_sites_sql() -> str:
    sites = [
        ("SITE-01", "Dana-Farber Cancer Institute", "USA", 30, 28, 14.2, 0, "Active"),
        ("SITE-02", "MD Anderson Cancer Center", "USA", 35, 34, 16.0, 1, "Active"),
        ("SITE-03", "Memorial Sloan Kettering", "USA", 28, 25, 17.5, 0, "Active"),
        ("SITE-04", "Mayo Clinic Comprehensive Cancer", "USA", 22, 20, 19.1, 1, "Active"),
        ("SITE-05", "Gustave Roussy Institute", "France", 25, 22, 20.4, 0, "Active"),
        ("SITE-06", "Charite Universitatsmedizin Berlin", "Germany", 20, 18, 21.8, 1, "Active"),
        ("SITE-07", "Royal Marsden NHS Trust", "UK", 20, 19, 18.0, 0, "Active"),
        ("SITE-08", "Princess Margaret Cancer Centre", "Canada", 20, 17, 21.0, 0, "Active"),
        ("SITE-09", "Johns Hopkins Sidney Kimmel Center", "USA", 18, 16, 15.8, 0, "Active"),
        ("SITE-10", "UCSF Helen Diller Family Cancer Center", "USA", 18, 17, 16.4, 0, "Active"),
        ("SITE-11", "Fred Hutchinson Cancer Center", "USA", 16, 14, 19.5, 1, "Active"),
        ("SITE-12", "Stanford Cancer Institute", "USA", 16, 15, 14.9, 0, "Active"),
        ("SITE-13", "Vall d Hebron Institute of Oncology", "Spain", 18, 16, 20.1, 0, "Active"),
        ("SITE-14", "Netherlands Cancer Institute (NKI)", "Netherlands", 16, 15, 17.2, 0, "Active"),
        ("SITE-15", "Istituto Nazionale dei Tumori Milan", "Italy", 15, 13, 22.4, 1, "Active"),
        ("SITE-16", "Karolinska University Hospital", "Sweden", 14, 13, 16.9, 0, "Active"),
        ("SITE-17", "University Hospital Zurich Oncology", "Switzerland", 14, 12, 18.7, 0, "Active"),
        ("SITE-18", "Christie NHS Foundation Trust", "UK", 16, 14, 19.8, 0, "Active"),
        ("SITE-19", "Peter MacCallum Cancer Centre", "Australia", 16, 15, 17.6, 0, "Active"),
        ("SITE-20", "National Cancer Center Hospital Tokyo", "Japan", 18, 16, 15.3, 0, "Active"),
        ("SITE-21", "Samsung Medical Center Seoul", "South Korea", 18, 17, 14.8, 0, "Active"),
        ("SITE-22", "National Cancer Centre Singapore", "Singapore", 14, 12, 18.2, 0, "Active"),
        ("SITE-23", "BC Cancer Vancouver Centre", "Canada", 14, 13, 19.0, 0, "Active"),
        ("SITE-24", "Moffitt Cancer Center Tampa", "USA", 16, 15, 17.4, 1, "Active"),
        ("SITE-25", "Vanderbilt-Ingram Cancer Center", "USA", 14, 12, 20.6, 0, "Active"),
        ("SITE-26", "University of Pennsylvania Abramson", "USA", 16, 15, 16.1, 0, "Active"),
        ("SITE-27", "LMU Klinikum Munich Oncology", "Germany", 14, 12, 21.5, 0, "Active"),
        ("SITE-28", "Institut Curie Paris", "France", 14, 13, 18.9, 0, "Active"),
    ]
    extra_sites = [
        ("Mass General Cancer Center", "USA"), ("University of Chicago Medicine", "USA"),
        ("City of Hope Comprehensive Center", "USA"), ("Fox Chase Cancer Center", "USA"),
        ("Roswell Park Comprehensive Center", "USA"), ("Huntsman Cancer Institute", "USA"),
        ("OHSU Knight Cancer Institute", "USA"), ("Duke Cancer Institute", "USA"),
        ("UNC Lineberger Cancer Center", "USA"), ("Emory Winship Cancer Institute", "USA"),
        ("Cleveland Clinic Taussig Center", "USA"), ("Northwestern Lurie Cancer Center", "USA"),
        ("University College London Hospitals", "UK"), ("Addenbrookes Cambridge Oncology", "UK"),
        ("Oxford Churchill Cancer Centre", "UK"), ("Heidelberg NCT Oncology Center", "Germany"),
        ("University Hospital Essen Oncology", "Germany"), ("Erasmus MC Cancer Institute", "Netherlands"),
        ("UZ Leuven Oncology Department", "Belgium"), ("Hospital Clinic Barcelona", "Spain"),
        ("Hospital 12 de Octubre Madrid", "Spain"), ("IRCCS San Raffaele Milan", "Italy"),
        ("Humanitas Research Hospital", "Italy"), ("Medical University of Vienna", "Austria"),
        ("Rigshospitalet Copenhagen Oncology", "Denmark"), ("Oslo University Hospital Radium", "Norway"),
        ("Helsinki University Cancer Center", "Finland"), ("Kyoto University Hospital Oncology", "Japan"),
        ("Osaka International Cancer Inst", "Japan"), ("Asan Medical Center Seoul", "South Korea"),
        ("Seoul National University Hospital", "South Korea"), ("Chris OBrien Lifehouse Sydney", "Australia"),
    ]
    for idx, (inst, ctry) in enumerate(extra_sites, start=29):
        tgt = 12 + (idx % 4) * 2
        enr = max(8, tgt - (idx % 3))
        sf = round(14.5 + (idx % 8) * 0.9, 1)
        dev = 1 if idx % 7 == 0 else 0
        sites.append((f"SITE-{idx:02d}", inst, ctry, tgt, enr, sf, dev, "Active"))

    lines = [
        "CREATE TABLE trial_site_enrollment (\n"
        "  site_id VARCHAR(16) PRIMARY KEY,\n"
        "  institution_name VARCHAR(120),\n"
        "  country VARCHAR(32),\n"
        "  target_patients INTEGER,\n"
        "  enrolled_patients INTEGER,\n"
        "  screen_failure_pct NUMERIC(4,1),\n"
        "  protocol_deviations INTEGER,\n"
        "  site_status VARCHAR(24)\n"
        ");",
        "Summary: Across top 8 flagship sites (SITE-01 through SITE-08), 183 of 200 targeted patients are enrolled (91.5% enrollment completion) "
        "with an average screen failure rate of 18.5% and only 3 minor protocol deviations total. Across the expanded 60-site global Phase IIb/III readiness "
        "network (SITE-01 through SITE-60), 916 patients are tracked across North America, Europe, and APAC with a blended screen failure rate of 18.0%.",
    ]
    for sid, inst, ctry, tgt, enr, sf, dev, st in sites:
        lines.append(
            f"INSERT INTO trial_site_enrollment VALUES ('{sid}', '{inst}', '{ctry}', {tgt}, {enr}, {sf:.1f}, {dev}, '{st}');"
        )
    lines.append(
        "CREATE TABLE cohort_randomization_summary (\n"
        "  cohort_code VARCHAR(24) PRIMARY KEY,\n"
        "  regimen VARCHAR(120),\n"
        "  enrolled_n INTEGER,\n"
        "  egfr_positive_pct NUMERIC(4,1),\n"
        "  week24_pfs_rate_pct NUMERIC(4,1),\n"
        "  grade3_ae_pct NUMERIC(4,1)\n"
        ");"
    )
    cohorts = [
        ("COHORT-A", "150mg oral VB-774 twice daily (BID)", 82, 100.0, 74.4, 3.7),
        ("COHORT-B", "225mg oral VB-774 once daily (QD)", 80, 100.0, 71.2, 4.1),
        ("CONTROL-ARM", "Standard-of-care matched placebo", 78, 100.0, 38.5, 5.1),
    ]
    for cc, reg, enr, egfr, pfs, ae in cohorts:
        lines.append(
            f"INSERT INTO cohort_randomization_summary VALUES ('{cc}', '{reg}', {enr}, {egfr:.1f}, {pfs:.1f}, {ae:.1f});"
        )
    return "\n\n".join(lines)


def _vanguard_assay_csv() -> str:
    rows = [
        "batch,compound_id,target,ic50_nm,selectivity_index,half_life_min,cyp3a4_inh_pct,status",
        "batch-42,VB-902,ALK-L1196M,0.9,610,118,5.1,LEAD_OPTIMIZATION",
        "batch-42,VB-774,EGFR-T790M,1.8,420,92,8.4,APPROVED_PHASE_2B",
        "batch-42,VB-978,ROS1-G2032R,1.4,495,104,6.7,IND_ENABLING",
        "batch-42,VB-945,RET-M918T,2.1,375,88,9.8,LEAD_OPTIMIZATION",
        "batch-42,VB-915,BRAF-V600E,3.2,290,71,12.6,IND_ENABLING",
        "batch-42,VB-810,KRAS-G12C,4.5,185,54,19.2,PRECLINICAL_TOX",
        "batch-42,VB-960,MET-D1228N,5.8,140,43,26.5,DISCOVERY_HOLD",
        "batch-42,VB-991,HER2-YVMA,6.3,115,39,31.0,ARCHIVED",
        "batch-43,VB-903,ALK-G1202R,1.2,540,109,6.2,LEAD_OPTIMIZATION",
        "batch-43,VB-904,ALK-L1196M,1.5,480,96,7.4,BACKUP_CANDIDATE",
        "batch-43,VB-775,EGFR-C797S,2.4,350,84,10.1,PRECLINICAL_TOX",
        "batch-43,VB-776,EGFR-Ex20ins,3.1,310,79,11.5,DISCOVERY_ACTIVE",
        "batch-43,VB-946,RET-G810R,2.6,340,86,9.3,BACKUP_CANDIDATE",
        "batch-43,VB-979,ROS1-S1986F,1.9,430,98,7.9,IND_ENABLING",
        "batch-43,VB-812,KRAS-G12D,3.9,225,63,16.8,DISCOVERY_ACTIVE",
        "batch-43,VB-815,KRAS-G12V,5.1,160,51,22.4,DISCOVERY_HOLD",
        "batch-44,VB-920,NTRK1-G595R,1.6,465,101,6.9,LEAD_OPTIMIZATION",
        "batch-44,VB-922,NTRK3-G623R,2.0,410,94,8.1,BACKUP_CANDIDATE",
        "batch-44,VB-930,FGFR2-N550H,2.8,330,82,11.2,DISCOVERY_ACTIVE",
        "batch-44,VB-934,FGFR3-V555M,3.5,275,74,13.9,DISCOVERY_ACTIVE",
        "batch-44,VB-951,PI3KCA-H1047R,4.2,210,67,15.4,PRECLINICAL_TOX",
        "batch-44,VB-955,AKT1-E17K,4.8,195,59,18.0,DISCOVERY_HOLD",
        "batch-44,VB-962,MET-Y1230C,3.7,250,76,14.2,DISCOVERY_ACTIVE",
        "batch-44,VB-968,AXL-WT,5.4,155,48,24.1,ARCHIVED",
        "batch-45,VB-980,TYK2-JH2,1.3,520,112,5.8,IND_ENABLING",
        "batch-45,VB-982,JAK2-V617F,2.3,390,91,8.7,LEAD_OPTIMIZATION",
        "batch-45,VB-985,BTK-C481S,1.7,445,99,7.2,IND_ENABLING",
        "batch-45,VB-988,FLT3-D835Y,2.9,315,80,10.9,BACKUP_CANDIDATE",
        "batch-45,VB-994,CDK4-6-Selective,3.4,280,73,13.1,DISCOVERY_ACTIVE",
        "batch-45,VB-997,WEE1-Kinase,4.1,220,65,16.0,DISCOVERY_HOLD",
    ]
    extra_targets = [
        ("ALK-G1202R", "LEAD_OPTIMIZATION"), ("EGFR-C797S", "PRECLINICAL_TOX"),
        ("RET-G810S", "IND_ENABLING"), ("ROS1-G2032R", "BACKUP_CANDIDATE"),
        ("KRAS-G12D", "DISCOVERY_ACTIVE"), ("BRAF-Class2", "DISCOVERY_ACTIVE"),
        ("NTRK1-G595R", "BACKUP_CANDIDATE"), ("FGFR2-N550K", "DISCOVERY_ACTIVE"),
        ("MET-D1228H", "PRECLINICAL_TOX"), ("HER2-Ex20ins", "DISCOVERY_ACTIVE"),
        ("TYK2-JH2", "IND_ENABLING"), ("BTK-L528W", "LEAD_OPTIMIZATION"),
    ]
    for idx in range(50):
        batch_num = 46 + (idx // 10)
        comp_id = f"VB-{1001 + idx}"
        target, st = extra_targets[idx % len(extra_targets)]
        ic50 = round(1.3 + ((idx * 7) % 45) * 0.1, 1)
        sel = 150 + ((idx * 37) % 380)
        hl = 45 + ((idx * 13) % 72)
        cyp = round(6.5 + ((idx * 11) % 22) * 0.9, 1)
        rows.append(f"batch-{batch_num},{comp_id},{target},{ic50},{sel},{hl},{cyp},{st}")
    return "\n".join(rows) + "\n"


def _vanguard_patents_json() -> str:
    patents = [
        {"patent_number": "US-11842901-B2", "compound": "VB-774", "claim_type": "Composition of Matter", "jurisdiction": "United States", "status": "Granted", "expiry_date": "2041-09-14"},
        {"patent_number": "EP-4019284-B1", "compound": "VB-774", "claim_type": "Composition of Matter & Polymorph Form A", "jurisdiction": "European Patent Office", "status": "Granted", "expiry_date": "2041-09-14"},
        {"patent_number": "JP-7392104-B2", "compound": "VB-774", "claim_type": "Composition of Matter & Salt Form", "jurisdiction": "Japan", "status": "Granted", "expiry_date": "2041-09-14"},
        {"patent_number": "CN-115829044-B", "compound": "VB-774", "claim_type": "Selective EGFR-T790M Inhibitor", "jurisdiction": "China", "status": "Granted", "expiry_date": "2041-09-14"},
        {"patent_number": "US-12104882-B2", "compound": "VB-774", "claim_type": "Oral Dosing Regimen (150mg BID / 225mg QD)", "jurisdiction": "United States", "status": "Granted", "expiry_date": "2043-04-18"},
        {"patent_number": "WO-2025-188420", "compound": "VB-902", "claim_type": "Macrocyclic ALK Inhibitor Scaffold", "jurisdiction": "PCT Worldwide", "status": "Published / National Phase", "expiry_date": "2045-03-22"},
        {"patent_number": "US-12219004-A1", "compound": "VB-902", "claim_type": "CNS-Penetrant ALK-L1196M / G1202R Inhibitor", "jurisdiction": "United States", "status": "Allowed", "expiry_date": "2045-03-22"},
        {"patent_number": "EP-4312095-A1", "compound": "VB-902", "claim_type": "Spray-Dried Dispersion Formulation", "jurisdiction": "European Patent Office", "status": "Under Examination", "expiry_date": "2045-08-11"},
        {"patent_number": "US-12019442-A1", "compound": "VB-945", "claim_type": "Selective RET Kinase Inhibitor", "jurisdiction": "United States", "status": "Allowed", "expiry_date": "2044-11-08"},
        {"patent_number": "EP-4288110-A1", "compound": "VB-945", "claim_type": "RET-M918T & G810R Resistant Scaffold", "jurisdiction": "European Patent Office", "status": "Published", "expiry_date": "2044-11-08"},
        {"patent_number": "US-11977310-B2", "compound": "NGS-PIPE-v4", "claim_type": "UMI Error-Suppressed ctDNA Calling Method", "jurisdiction": "United States", "status": "Granted", "expiry_date": "2043-06-30"},
        {"patent_number": "EP-4190542-B1", "compound": "NGS-PIPE-v4", "claim_type": "Low-VAF Liquid Biopsy Consensus Calling", "jurisdiction": "European Patent Office", "status": "Granted", "expiry_date": "2043-06-30"},
        {"patent_number": "US-12155620-A1", "compound": "VB-978", "claim_type": "ROS1-G2032R Solvent-Front Inhibitor", "jurisdiction": "United States", "status": "Under Examination", "expiry_date": "2045-01-19"},
        {"patent_number": "WO-2026-044912", "compound": "VB-980", "claim_type": "Allosteric TYK2 JH2 Pseudokinase Binder", "jurisdiction": "PCT Worldwide", "status": "Published", "expiry_date": "2046-02-05"},
        {"patent_number": "US-12088311-B2", "compound": "CDx-HelixDx", "claim_type": "Joint EGFR/ALK Plasma Companion Diagnostic Assay", "jurisdiction": "United States", "status": "Granted (Co-Owned)", "expiry_date": "2044-05-12"},
        {"patent_number": "US-11790214-B2", "compound": "VB-774", "claim_type": "Suzuki Palladium-Scavenging cGMP Synthesis Process", "jurisdiction": "United States", "status": "Granted", "expiry_date": "2042-10-03"},
        {"patent_number": "CA-3189402-C", "compound": "VB-774", "claim_type": "Composition of Matter & Pharmaceutical Salts", "jurisdiction": "Canada", "status": "Granted", "expiry_date": "2041-09-14"},
        {"patent_number": "AU-2021349012-B2", "compound": "VB-774", "claim_type": "Selective Kinase Inhibitor Treatment of NSCLC", "jurisdiction": "Australia", "status": "Granted", "expiry_date": "2041-09-14"},
        {"patent_number": "KR-10-2641920-B1", "compound": "VB-774", "claim_type": "Polymorph Form A Crystalline Drug Substance", "jurisdiction": "South Korea", "status": "Granted", "expiry_date": "2042-06-19"},
        {"patent_number": "JP-2025-512098-A", "compound": "VB-902", "claim_type": "Macrocyclic CNS-Penetrant ALK Inhibitor", "jurisdiction": "Japan", "status": "National Phase", "expiry_date": "2045-03-22"},
        {"patent_number": "CN-119042881-A", "compound": "VB-902", "claim_type": "Macrocyclic ALK-L1196M / G1202R Inhibitor", "jurisdiction": "China", "status": "Published", "expiry_date": "2045-03-22"},
        {"patent_number": "KR-10-2025-0091842", "compound": "VB-902", "claim_type": "Amorphous Spray-Dried Dispersion Tablet", "jurisdiction": "South Korea", "status": "Under Examination", "expiry_date": "2045-08-11"},
        {"patent_number": "US-12241099-A1", "compound": "VB-902", "claim_type": "Method of Treating ALK+ Brain Metastases", "jurisdiction": "United States", "status": "Published", "expiry_date": "2045-11-30"},
        {"patent_number": "JP-2024-588120-A", "compound": "VB-945", "claim_type": "Selective RET Kinase Inhibitor Composition", "jurisdiction": "Japan", "status": "Under Examination", "expiry_date": "2044-11-08"},
        {"patent_number": "EP-4355120-A1", "compound": "VB-978", "claim_type": "ROS1-G2032R Solvent-Front Macrocycle", "jurisdiction": "European Patent Office", "status": "Published", "expiry_date": "2045-01-19"},
        {"patent_number": "US-12199402-B1", "compound": "VB-985", "claim_type": "Non-Covalent BTK-C481S Inhibitor", "jurisdiction": "United States", "status": "Granted", "expiry_date": "2044-08-27"},
        {"patent_number": "EP-4299018-B1", "compound": "CDx-HelixDx", "claim_type": "Dual-Spin Streck ctDNA Mutation Detection Kit", "jurisdiction": "European Patent Office", "status": "Granted (Co-Owned)", "expiry_date": "2044-05-12"},
        {"patent_number": "US-11882104-B2", "compound": "SOP-LAB-309", "claim_type": "Cryogenic Biorepository Excursion Telemetry Protocol", "jurisdiction": "United States", "status": "Granted", "expiry_date": "2042-02-15"},
    ]
    return json.dumps(patents)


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
                        "Envelope encryption separates Data Encryption Keys (DEKs) per tenant namespace from root Key "
                        "Encryption Keys (KEKs) hosted inside FIPS 140-3 Level 3 Hardware Security Modules (HSMs). "
                        "Cipher suites weaker than TLS_AES_256_GCM_SHA384 or TLS_CHACHA20_POLY1305_SHA256 are rejected "
                        "at the edge load balancer with automated TLS certificate renewal via ACME 30 days prior to expiry."
                    ),
                    (
                        "Section 2: Multi-Tenant Isolation & Zero-Trust Access. Every API request is authenticated "
                        "via short-lived HS256/RS256 JWT tokens carrying an immutable tenant_id claim. Vector indexes "
                        "enforce strict namespace isolation in Pinecone and Row-Level Security (RLS) in Supabase pgvector "
                        "so cross-tenant leakage is architecturally impossible. Role-Based Access Control (RBAC) enforces "
                        "least privilege across owner, admin, member, and viewer roles.\n\n"
                        "Service-to-service workloads verify SPIFFE X.509 workload identities every 15 minutes via Envoy "
                        "sidecar proxies. Cross-namespace database queries are blocked both at the ORM middleware layer "
                        "and by PostgreSQL session-level RLS policies bound to app.current_tenant_id."
                    ),
                    (
                        "Section 3: Incident Response & SLA. Critical P0 security incidents require automated pager "
                        "escalation within 5 minutes, customer notification within 2 hours, and a Recovery Time Objective "
                        "(RTO) under 15 minutes with a Recovery Point Objective (RPO) of 0 seconds via synchronous multi-AZ "
                        "PostgreSQL replication.\n\n"
                        "Incident Commanders follow the NIST SP 800-61 containment lifecycle: triage and blast-radius scoping "
                        "within 10 minutes, forensic memory and VPC flow-log capture to immutable S3 Object Lock buckets, "
                        "eradication and credential rotation across compromised workloads, and a blameless executive postmortem "
                        "published to affected enterprise customers within 72 hours of closure."
                    ),
                    (
                        "Section 4: Continuous Compliance & Penetration Testing. External CREST-accredited penetration "
                        "tests are conducted quarterly against the Cardholder Data Environment (CDE) and public API gateways. "
                        "All privileged administrative actions, document uploads, and RAG retrieval events are persisted in "
                        "an append-only WORM audit trail retained for 7 years to satisfy SOC2 Type II and ISO 27001 controls.\n\n"
                        "Continuous compliance agents evaluate 185 CIS AWS Foundations and Kubernetes benchmarks hourly. "
                        "Any configuration drift—such as an unencrypted S3 bucket, public security group rule, or disabled "
                        "CloudTrail digest—automatically opens a P1 SecOps ticket and triggers Lambda auto-remediation within 120 seconds."
                    ),
                    (
                        "Section 5: Identity, SSO & Privileged Access Management. Workforce access requires Okta SAML 2.0 "
                        "SSO paired with FIDO2 hardware security keys (YubiKey 5 Series); SMS and voice OTP are prohibited. "
                        "Production Kubernetes and database access uses Just-In-Time (JIT) ephemeral elevation approved in Slack "
                        "by a peer engineer with a hard 2-hour session timeout and full SSH/SQL session recording.\n\n"
                        "Quarterly User Access Reviews (UAR) verify that departed or transferred employees have all cloud IAM, "
                        "GitHub, and admin portal permissions revoked within 4 hours of HRIS termination events."
                    ),
                    (
                        "Section 6: Vulnerability Management & Patch SLAs. Container images and third-party dependencies are "
                        "scanned on every pull request and nightly across registries using Trivy and Snyk. Remediation SLAs "
                        "are strictly enforced by CVSS v3.1 severity: Critical (9.0–10.0) patched within 24 hours, High "
                        "(7.0–8.9) within 7 calendar days, Medium (4.0–6.9) within 30 days, and Low within 90 days.\n\n"
                        "Zero-day advisories impacting internet-facing gateways trigger emergency virtual patching via AWS WAF "
                        "managed rules within 2 hours while engineering builds and validates permanent container releases."
                    ),
                    (
                        "Section 7: Secure SDLC & Software Supply Chain Integrity. All production deployments require signed "
                        "Git commits, mandatory two-reviewer approval on protected branches, SAST/DAST gates, and SLSA Level 3 "
                        "build provenance attestations generated inside ephemeral GitHub Actions runners. Unsigned container "
                        "images are rejected by Kyverno admission controllers in production EKS clusters.\n\n"
                        "Software Bill of Materials (SBOM) manifests in CycloneDX JSON format are archived alongside every "
                        "tagged release so security engineers can trace affected transitive packages across microservices in under 60 seconds."
                    ),
                    (
                        "Section 8: Business Continuity, Disaster Recovery & Vendor Risk. Full regional failover drills "
                        "between us-east-1 and eu-central-1 are executed semi-annually to validate sub-15-minute RTO under "
                        "simulated regional outage conditions. Encrypted point-in-time recovery snapshots are replicated cross-region "
                        "every 5 minutes and tested via automated weekly restore verification jobs.\n\n"
                        "All Tier-1 subprocessors (cloud infrastructure, acquiring banks, and LLM providers) undergo annual SOC2 "
                        "Type II report review, GDPR DPA verification, and zero-data-retention contractual validation before onboarding."
                    ),
                    (
                        "Section 9: Network Segmentation & Zero-Trust Micro-Perimeter. Production VPCs enforce strict three-tier "
                        "subnet isolation separating public Envoy ingress ALBs, private stateless Kubernetes worker nodes, and "
                        "air-gapped database/HSM subnets with zero direct internet egress. All outbound partner API traffic transits "
                        "explicit allow-listed NAT gateways monitored by AWS Network Firewall DNS-domain inspection rules.\n\n"
                        "East-west pod communication is governed by Calico NetworkPolicies defaulting to deny-all; every microservice "
                        "must declare explicit ingress/egress service identities verified during CI Helm chart validation."
                    ),
                    (
                        "Section 10: Cryptographic Key Lifecycle & HSM Ceremony Controls. Root Key Encryption Keys (KEKs) are "
                        "generated inside FIPS 140-3 Level 3 CloudHSM clusters under split-knowledge M-of-N quorum governance "
                        "(3 of 5 security officers holding physical smart cards). Automated 90-day KMS rotation creates new key "
                        "versions seamlessly while retaining prior versions solely for decrypting historical 7-year WORM audit archives.\n\n"
                        "Emergency key revocation playbooks can invalidate compromised tenant DEKs across all regions within 180 seconds."
                    ),
                    (
                        "Section 11: Endpoint Hardening, MDM & Data Loss Prevention (DLP). All corporate laptops run Jamf/Kandji "
                        "MDM enforcing FileVault full-disk encryption, CrowdStrike Falcon EDR behavioral telemetry, automatic "
                        "5-minute screen lock, and USB mass-storage blocking. Production customer data export to local developer "
                        "machines is technically blocked via browser isolation policies and SaaS DLP inspection."
                    ),
                    (
                        "Section 12: Security Awareness, Tabletop Exercises & Audit Evidence Automation. Every employee completes "
                        "mandatory annual SOC2, PCI-DSS 4.0, and phishing-simulation training (target click rate < 1.5%), while "
                        "engineers complete OWASP Top 10 secure coding labs semi-annually. Automated Drata/Vanta evidence collectors "
                        "snapshot 140+ control proofs daily so external auditors receive continuous real-time compliance telemetry."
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
                    "anycast endpoints. P99 authorization latency is 42ms, with an enterprise uptime SLA of 99.995%. Regional "
                    "ingress pods terminate TLS 1.3 at Envoy edge proxies and forward protobuf gRPC calls over private mesh "
                    "links to stateless authorization orchestrators.\n\n"
                    "## Automated Circuit Breaker (Code: CB-409)\n"
                    "If downstream card network error rates exceed 1.5% over a 60-second rolling window, "
                    "the circuit breaker trips error code CB-409 and reroutes traffic to our secondary Acquirer-B "
                    "clearing pipeline automatically within 800ms. Half-open health probes begin after 90 seconds and "
                    "restore primary routing only after 200 consecutive clean authorizations.\n\n"
                    "Manual override of CB-409 is available via the internal traffic controller CLI (`acme-ctl route force acquirer-b`) "
                    "with mandatory PagerDuty incident ID annotation so every routing change appears in the immutable audit stream.\n\n"
                    "## Idempotency & Duplicate Charge Protection\n"
                    "Every POST /v3/payments/authorize request requires an Idempotency-Key header cached in Redis Cluster "
                    "for 24 hours with atomic Lua compare-and-swap locking so network retries never double-charge merchants. "
                    "If an identical key arrives with a mismatched payload SHA-256 hash, the gateway rejects the request with "
                    "HTTP 422 IDEMPOTENCY_PAYLOAD_CONFLICT without hitting downstream card schemes.\n\n"
                    "## Network Tokenization & ISO 8583 Clearing Adapters\n"
                    "Gateway connectors maintain persistent mTLS TCP sockets to VisaNet, Mastercard Banknet, and Acquirer-B "
                    "using pooled ISO 8583 binary framers. Network tokens (VTS / MDES) are automatically refreshed on card "
                    "expiry or reissuance, lifting recurring subscription authorization rates by 210 basis points.\n\n"
                    "## Queue Backpressure, Load Shedding & Shedding Tiers\n"
                    "During flash-sale merchant spikes exceeding 25,000 TPS, adaptive concurrency limits (Little's Law Vegas "
                    "controller) prioritize live card authorizations over asynchronous settlement reporting and webhook fan-out. "
                    "Non-critical reporting endpoints shed load first at 75% CPU saturation while keeping Platinum payment latency below 55ms.\n\n"
                    "## Canary Deployment & Automated Rollback Gates\n"
                    "Every payment service release rolls out via Argo Rollouts in 4 stages: 1% shadow mirror (10 min), 5% live "
                    "canary (15 min), 25% canary (20 min), and 100% promotion. Automated Kayenta metric analysis aborts and rolls "
                    "back within 45 seconds if 5xx error rates rise above 0.05% or P99 authorization latency increases by more than 12ms.\n\n"
                    "## On-Call Escalation & Monthly Chaos Drills\n"
                    "Primary on-call rotation is managed via PagerDuty Tier-1 (#payments-ops) with 5-minute acknowledgment SLA "
                    "and automatic escalation to Staff SRE Tier-2. Live regional database failover drills are executed on the "
                    "first Tuesday of every month at 14:00 UTC using automated traffic-drain scripts and synthetic test cards."
                ),
            },
            {
                "title": "PostgreSQL Dump: Enterprise Tier Pricing & ARR Metrics",
                "filename": "enterprise_contracts_dump.sql",
                "source_type": "db_dump",
                "department": "Finance",
                "confidentiality": "Restricted",
                "tags": ["arr", "contracts", "sql", "revenue", "nrr"],
                "content": _acme_contracts_sql(),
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
                        "Under PCI-DSS 4.0 Requirement 11.6.1, automated client-side script integrity headers (CSP + SRI) "
                        "monitor hosted checkout iframes every 5 minutes to detect unauthorized JavaScript skimming or DOM tampering."
                    ),
                    (
                        "Section 2: Real-Time Sanctions Screening. Every cross-border wire and merchant onboarding event is "
                        "screened against OFAC SDN, EU Consolidated, UN Security Council, and UK HMT watchlists within 120ms "
                        "using fuzzy Jaro-Winkler matching (threshold 0.88) before settlement funds are released.\n\n"
                        "Sanctions list deltas sync hourly from Refinitiv World-Check with automated regression checks against "
                        "1,200 seeded known-match test entities to verify zero false negatives after every watchlist refresh."
                    ),
                    (
                        "Section 3: Enhanced Due Diligence (Policy AML-TIER-3). Policy AML-TIER-3 automatically triggers "
                        "Enhanced Due Diligence whenever a single wire transfer exceeds $50,000 or a merchant's 30-day rolling "
                        "settlement volume surpasses $150,000 in a high-risk jurisdiction. Automated holds pause disbursement "
                        "until a certified BSA analyst verifies Ultimate Beneficial Ownership (UBO >= 25% equity).\n\n"
                        "Required EDD documentation includes certified corporate registry extracts, source-of-funds bank "
                        "statements covering the prior 90 days, Politically Exposed Person (PEP) attestations, and adverse-media "
                        "clearance signed off by a Senior Risk Officer."
                    ),
                    (
                        "Section 4: Suspicious Activity Reporting (SAR) & Record Retention. Confirmed anomalous patterns—such "
                        "as structuring below reporting thresholds, rapid pass-through layering, or circular merchant refunds—are "
                        "escalated to the Chief Compliance Officer. FinCEN SAR filing is initiated within 24 hours of analyst "
                        "confirmation and supporting case packets are archived in WORM storage for 7 years.\n\n"
                        "Strict anti-tipping-off controls isolate SAR investigation records inside a dedicated Compliance-only "
                        "RBAC vault inaccessible to Sales, Customer Success, or Engineering personnel."
                    ),
                    (
                        "Section 5: Merchant Underwriting & MCC Risk Classification. Prospective enterprise merchants are "
                        "scored across 4 risk tiers based on Merchant Category Code (MCC), average ticket size, delayed-delivery "
                        "exposure, and historical chargeback ratios. High-risk MCCs (travel, ticketing, crypto on-ramps) require "
                        "a 5% rolling reserve held for 90 days and quarterly financial solvency audits.\n\n"
                        "Card network excessive-dispute thresholds are monitored daily: any merchant crossing 0.65% dispute ratio "
                        "enters an automated Early Warning remediation program well ahead of Visa VDMP (0.90%) and Mastercard ECP (1.00%) limits."
                    ),
                    (
                        "Section 6: Global Travel Rule & Annual QSA Assessment. Cross-border disbursements exceeding $3,000 "
                        "(or EUR 1,000 under EU Transfer of Funds Regulation) attach verified originator and beneficiary IVMS101 "
                        "identity payloads in ISO 20022 pacs.008 clearing messages. Annual PCI-DSS 4.0 Report on Compliance (RoC) "
                        "assessments are completed each October by an independent Qualified Security Assessor (QSA)."
                    ),
                ],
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
                        "/v3/payments/refund, /v3/settlements/batch, and /v3/disputes. Sliding-window rate limits are enforced "
                        "per tenant API key: Platinum tier receives 2,500 requests/second, Gold tier receives 800 requests/second, "
                        "and Standard tier receives 200 requests/second, returning HTTP 429 with a Retry-After header when exceeded."
                    ),
                    (
                        "Section 2: Webhook Delivery & Cryptographic Verification. Asynchronous events (payment.settled, "
                        "dispute.opened, payout.failed, fx.hedged) are signed using HMAC-SHA256 in the X-Acme-Signature header "
                        "together with a Unix timestamp (`t=...,v1=...`). Receivers must compute constant-time HMAC comparison "
                        "and reject signatures older than 5 minutes to prevent replay attacks.\n\n"
                        "Zero-downtime signing secret rotation supports dual active webhook secrets for 24 hours so merchant "
                        "services can roll keys without dropping live notifications."
                    ),
                    (
                        "Section 3: Retry Schedule & Dead-Letter Queue. Failed webhook deliveries (non-2xx responses or "
                        "timeouts exceeding 10 seconds) are retried automatically using exponential backoff across 8 attempts "
                        "over 24 hours (30s, 2m, 10m, 30m, 2h, 6h, 12h, 24h). Unacknowledged payloads move to a tenant-scoped "
                        "Dead-Letter Queue replayable via POST /v3/webhooks/replay or exported via CSV from the developer portal."
                    ),
                    (
                        "Section 4: Authorization, Partial Capture & Multi-Currency Settlement Schema. Authorizations hold "
                        "cardholder funds for up to 7 days (30 days for travel/hospitality MCCs) and support up to 5 partial "
                        "captures per authorization ID. Amounts are strictly transmitted in integer minor currency units "
                        "(e.g., 14950 for $149.50 USD, 10000 for ¥10,000 JPY) alongside ISO-4217 currency codes."
                    ),
                    (
                        "Section 5: Standardized Error Code Taxonomy. Structured RFC 7807 error objects include machine-readable "
                        "codes: ERR-4001 (invalid_idempotency_key), ERR-4012 (insufficient_funds), ERR-4019 (fraudguard_high_risk_decline), "
                        "ERR-4029 (rate_limit_exceeded), ERR-5008 (acquirer_timeout_retriable), and CB-409 (circuit_breaker_rerouted). "
                        "SDKs in Python, TypeScript, Go, and Java automatically retry transient 5xx and ERR-5008 responses with jitter."
                    ),
                    (
                        "Section 6: Migration Guide (API v2 to v3.4). Merchants migrating from legacy v2 endpoints benefit from "
                        "unified ISO 20022 payout fields, cursor-based pagination replacing offset cursors, and native 3DS2 "
                        "frictionless challenge orchestration. Legacy v2 endpoints remain supported under LTS until December 31, 2027."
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
                    "saturation alerts at 70% pool utilization to #payments-ops.\n\n"
                    "## Chronological Incident Timeline (UTC)\n"
                    "- 09:10 UTC: Scheduled EU merchant payout reconciliation cron job started across 24 parallel Kubernetes pods without a shared semaphore.\n"
                    "- 09:12 UTC: RDS active connections jumped from 95 to 498/500; P99 latency crossed 1,200ms and PagerDuty paged Tier-1 SRE.\n"
                    "- 09:15 UTC: On-call SRE identified idle-in-transaction reconciliation queries via pg_stat_activity and paused the cron deployment.\n"
                    "- 09:19 UTC: Active connection count dropped back to 112; queued SEPA settlement instructions drained with zero dropped records.\n"
                    "- 09:23 UTC: P99 latency returned to baseline 41ms across eu-central-1 and customer status page transitioned to Monitoring.\n\n"
                    "## Customer Impact & SLA Verification\n"
                    "No duplicate charges or failed settlements occurred because 24-hour Redis idempotency keys absorbed client retries cleanly. "
                    "Monthly EU availability remained 99.996%, staying above the 99.995% Platinum SLA commitment with zero service credit liability.\n\n"
                    "## Follow-Up Action Items & Verification\n"
                    "1. Enforced PgBouncer mandatory proxy sidecar via EKS Admission Policy across all 14 payment microservices (Completed Nov 18).\n"
                    "2. Added synthetic load test simulating 500 concurrent reporting workers in staging CI before every monthly failover drill (Completed Nov 22).\n"
                    "3. Separated database roles (`svc_auth_rw` vs `svc_recon_ro`) with independent per-role connection quotas in PostgreSQL."
                ),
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
                    "Counterparty allocation splits forward locks across JPMorgan FX, Citibank Velocity, and Goldman Marquee so "
                    "no single liquidity bank exceeds 40% of aggregate open derivative notional.\n\n"
                    "## Daily Nostro Reconciliation\n"
                    "Automated three-way nostro ledger reconciliation runs daily at 17:00 EST comparing internal settlement ledgers, "
                    "correspondent bank MT940/CAMT.053 statements, and card scheme clearing files. Any variance above $100 "
                    "opens a P1 Finance Ops ticket requiring resolution before T+1 cut-off.\n\n"
                    "## Intraday Liquidity Buffers & Weekend Prefunding\n"
                    "Instant settlement rails (FedNow, UK FPS, SEPA Instant, Singapore FAST) require 24/7 prefunded liquidity pools. "
                    "Acme maintains a minimum 1.4x weekend volume buffer calculated every Friday at 11:00 EST using a 95th-percentile "
                    "trailing 8-week seasonal model, with automated sweep transfers from money-market treasury reserves.\n\n"
                    "## Correspondent Cutoff Windows & Negative Balance Safeguards\n"
                    "Same-day SWIFT gpi wires observe currency-specific cutoffs: JPY 01:30 EST, GBP 10:30 EST, EUR 11:00 EST, "
                    "and USD Fedwire 17:30 EST. Merchant sub-ledgers enforce strict non-negative available balance invariants "
                    "except for Platinum accounts with pre-approved intraday credit lines backed by standby letters of credit."
                ),
            },
            {
                "title": "CSV Export: Q4 Payment Corridor SLA & Fraud Metrics",
                "filename": "q4_payment_corridor_metrics.csv",
                "source_type": "db_dump",
                "department": "Data & Analytics",
                "confidentiality": "Internal",
                "tags": ["corridors", "fraud", "chargeback", "approval-rate", "csv"],
                "content": _acme_corridors_csv(),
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
                        "Availability is measured every 60 seconds across synthetic multi-region authorization probes; credits "
                        "apply automatically to the subsequent billing invoice without requiring manual customer claim tickets."
                    ),
                    (
                        "Section 2: Limitation of Liability & Data Breach Super-Cap. Standard aggregate liability under the MSA "
                        "is capped at 12 months of trailing fees paid by the customer, with an enhanced 2x super-cap specifically "
                        "for confidentiality breaches or unauthorized disclosure of customer data. Neither party limits liability "
                        "for willful misconduct, gross negligence, or third-party intellectual property indemnification."
                    ),
                    (
                        "Section 3: GDPR Data Processing & Exit Portability. EU/UK personal data transfers are governed by the "
                        "2021 EU Standard Contractual Clauses (Module Two) with EU-only data residency pinning available in "
                        "eu-central-1. Upon contract termination, customers receive a 30-day self-service export window in JSON/CSV "
                        "followed by cryptographic erasure certified within 10 business days."
                    ),
                    (
                        "Section 4: Subprocessor Transparency & Notice Rights. Acme maintains a live subprocessor registry and "
                        "provides enterprise customers at least 30 calendar days advance email notice before onboarding any new "
                        "data-processing subprocessor. Customers may raise reasonable data-protection objections within 15 days "
                        "or exercise penalty-free termination with pro-rata refund of prepaid unused subscription fees."
                    ),
                    (
                        "Section 5: Intellectual Property, AI Zero-Training Guarantee & Escrow. Customers retain 100% ownership "
                        "of uploaded documents, ledger exports, and query logs. Acme contractually commits to Zero Model Training: "
                        "tenant data is never used to train foundation models or shared across customer vector namespaces. "
                        "Platinum accounts may opt into automated Iron Mountain source-code escrow updated quarterly."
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
                    "## Real-Time Feature Store & Velocity Aggregations\n"
                    "Online features are materialized in Apache Flink and served from a dedicated Redis/DynamoDB hybrid feature "
                    "store covering 5-minute, 1-hour, 24-hour, and 30-day rolling card, BIN, IP ASN, device fingerprint, and "
                    "beneficiary IBAN velocity windows. Feature freshness SLA is strictly under 250ms from authorization event ingestion.\n\n"
                    "## Drift Monitoring & Shadow Rollouts\n"
                    "Population Stability Index (PSI) is computed weekly across top 50 input features. Any PSI score exceeding "
                    "0.20 triggers an automated MLflow retraining pipeline. Candidate models must pass a 72-hour production "
                    "shadow deployment without exceeding a 0.10% false-positive delta before receiving Model Risk Committee sign-off.\n\n"
                    "## Adversarial Card-Testing & Bot Defense\n"
                    "Micro-authorization card-testing probes (<$2.00 burst attempts across sequential BIN ranges) are intercepted "
                    "by a dedicated behavioral sequence detector before reaching acquiring banks, saving merchants an estimated "
                    "$4.8M annually in scheme excessive-retry penalties.\n\n"
                    "## Regulatory Explainability & Fairness Auditing\n"
                    "Every automated decline attaches top-3 SHAP feature reason codes stored in the audit log to comply with "
                    "ECOA / Regulation B adverse-action notice requirements. Quarterly disparate-impact audits verify score "
                    "calibration parity across geographic regions and merchant verticals in compliance with SR 11-7 model risk standards."
                ),
            },
            {
                "title": "JSON Export: Regional Cloud Infrastructure & Cost Allocation",
                "filename": "cloud_infrastructure_inventory.json",
                "source_type": "db_dump",
                "department": "Operations",
                "confidentiality": "Internal",
                "tags": ["cloud", "aws", "kubernetes", "finops", "json"],
                "content": _acme_infra_json(),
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
                        "Net Dollar Retention reached 127.2% across top enterprise cohorts while CAC payback compressed from "
                        "14.8 months to 11.2 months due to inbound enterprise referrals and SOC2/PCI rapid security questionnaires."
                    ),
                    (
                        "2027 Strategic Product Initiatives. First, launch Automated Treasury Yield Accounts in Q2 2027 allowing "
                        "enterprise merchants to earn 4.65% APY on idle settlement balances swept into short-duration US Treasury "
                        "bills, projecting $2.4M in high-margin net interest revenue in H2 2027. Second, expand direct local "
                        "clearing licenses in Brazil (PIX) and Singapore (FAST) to lift gross margin to our 82.0% year-end target."
                    ),
                    (
                        "Enterprise AI & Multi-Tenant Compliance Platform Investment. Engineering is rolling out AegisRAG "
                        "internally across Finance Ops, Legal, and SRE teams to cut enterprise security RFP turnaround times "
                        "from 6 days to under 4 hours, while enforcing strict tenant namespace isolation and real-time claim "
                        "faithfulness scoring across SOC2 policies, runbooks, and PostgreSQL revenue ledgers."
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
                        "Section 1: Study Synopsis & Trial Design. Compound VB-774 is a selective kinase inhibitor undergoing "
                        "Phase IIb randomized double-blind evaluation across 14 oncology research centers (n=240 patients).\n\n"
                        "Dosage Regimen: Cohort A receives 150mg oral VB-774 twice daily; Cohort B receives 225mg "
                        "once daily; Control arm receives standard-of-care placebo. Primary endpoint is Progression-Free "
                        "Survival (PFS) at 24 weeks, with secondary endpoints covering Overall Response Rate (ORR) and "
                        "ctDNA molecular clearance at Week 8."
                    ),
                    (
                        "Section 2: Interim Safety & Biomarker Efficacy Review. Interim Safety Review: Grade 3 adverse events "
                        "remained below 4.2%, well within FDA IND-88412 safety thresholds. Biomarker response rate in "
                        "EGFR-positive patients reached 68.4%, with median time to partial response of 5.8 weeks.\n\n"
                        "No treatment-related Grade 4/5 events or interstitial lung disease (ILD) signals were observed across "
                        "either active dosing cohort. Most common Grade 1–2 events were transient mild fatigue (14.5%) and "
                        "self-limiting dermatologic rash (11.2%)."
                    ),
                    (
                        "Section 3: Pharmacokinetics & Eligibility Criteria. VB-774 exhibits a mean plasma elimination half-life "
                        "of 14.6 hours and 84% oral bioavailability when taken with food, reaching steady-state trough "
                        "concentrations above IC90 by Day 4. Eligible patients must have histologically confirmed Stage IIIB/IV "
                        "NSCLC with ECOG performance status 0–1, measurable RECIST v1.1 target lesions, and centrally confirmed "
                        "EGFR-T790M mutation via tissue biopsy or validated HelixDx plasma ctDNA assay."
                    ),
                    (
                        "Section 4: Data Safety Monitoring Board (DSMB) & Stopping Rules. An independent DSMB reviews unblinded "
                        "safety listings every 60 days with a mandatory futility stopping rule if Grade 3+ hepatotoxicity (ALT/AST "
                        "> 5x ULN) exceeds 8.0% in either active cohort or if conditional power for 24-week PFS falls below 20% "
                        "at the pre-specified 50%-event interim analysis."
                    ),
                    (
                        "Section 5: Dose Modification & Toxicity Management Guidelines. Subjects experiencing Grade 3 non-hematologic "
                        "toxicity hold VB-774 until recovery to Grade <= 1 within 14 days, then resume at one reduced dose level "
                        "(100mg twice daily for Cohort A; 150mg once daily for Cohort B). Maximum two dose reductions are permitted "
                        "per participant before mandatory protocol discontinuation."
                    ),
                    (
                        "Section 6: Schedule of Assessments & Tumor Imaging. Contrast-enhanced CT/MRI tumor assessments per "
                        "RECIST v1.1 occur at Screening, Week 6, Week 12, Week 18, and Week 24, then every 8 weeks thereafter "
                        "with Blinded Independent Central Review (BICR). Triplicate 12-lead ECGs are collected pre-dose and at "
                        "Cmax (3 hours post-dose) on Cycle 1 Day 1 and Cycle 2 Day 1 to monitor QTcF intervals."
                    ),
                    (
                        "Section 7: Statistical Analysis Plan & Sample Size Power. Randomization is stratified 1:1:1 by prior "
                        "lines of therapy (1 vs >=2) and baseline CNS brain metastasis status. Enrolling 240 subjects provides "
                        "90% statistical power at two-sided alpha = 0.05 to detect a hazard ratio of 0.58 for 24-week PFS "
                        "assuming 10% dropout across the 18-month accrual window."
                    ),
                    (
                        "Section 8: Concomitant Medications & IRB Governance. Strong CYP3A4 inhibitors (ketoconazole, clarithromycin) "
                        "and strong inducers (rifampin, phenytoin) are prohibited within 14 days prior to Day 1 dosing. All 14 "
                        "participating institutions maintain active ICH-GCP E6(R2) compliance, central IRB approval, and electronic "
                        "informed consent tracking audited continuously under FDA 21 CFR Part 11."
                    ),
                    (
                        "Section 9: Biomarker & Longitudinal ctDNA Sampling Schedule. Peripheral blood (2 x 10mL Streck BCT tubes) "
                        "is collected at Baseline, Cycle 1 Day 15, Week 8, Week 16, Week 24, and Progression to quantify EGFR-T790M "
                        "molecular clearance and detect emergent C797S or MET amplification resistance pathways via NGS-PIPE-v4.\n\n"
                        "Molecular responders achieving >= 90% ctDNA reduction at Week 8 are prospectively evaluated as an early "
                        "surrogate biomarker supporting accelerated FDA regulatory discussions."
                    ),
                    (
                        "Section 10: Quality Assurance, Source Data Verification & Monitoring. Risk-based clinical monitoring combines "
                        "centralized statistical data surveillance (detecting site outliers in AE under-reporting or query aging) "
                        "with 100% Source Data Verification (SDV) of informed consent, primary PFS endpoints, and Serious Adverse "
                        "Events across all 14 active sites every 6 weeks."
                    ),
                    (
                        "Section 11: Investigational Product Accountability & Blinding Integrity. Oral VB-774 (75mg and 150mg film-coated "
                        "tablets) and matching placebo bottles are packaged in tamper-evident HDPE bottles managed via Interactive "
                        "Response Technology (IRT). Site pharmacists reconcile returned pill counts at every clinic visit to maintain "
                        ">= 85% dosing adherence across the treatment period."
                    ),
                    (
                        "Section 12: End-of-Study Transition, Long-Term Survival & Publication Policy. Patients deriving ongoing clinical "
                        "benefit after Week 24 roll into an Open-Label Extension (OLE) study until disease progression or withdrawal. "
                        "Overall survival follow-up contacts occur every 12 weeks for 3 years, and primary Phase IIb results will be "
                        "submitted to ASCO / ESMO and peer-reviewed oncology journals within 6 months of database lock."
                    ),
                ],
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
                        "All biorepository storage units operate on hospital-grade dual emergency generator circuits with automated "
                        "transfer switches tested monthly under full load."
                    ),
                    (
                        "Section 2: Continuous Telemetry & Excursion Response. NIST-traceable wireless probes record freezer "
                        "temperatures every 60 seconds. If any -80°C unit rises above -70°C for more than 10 consecutive minutes, "
                        "automated SMS and PagerDuty alarms dispatch Lab Ops personnel within 15 minutes to relocate specimen racks "
                        "to validated standby unit ULT-BACKUP-03.\n\n"
                        "Every excursion generates an automated CAPA deviation record documenting peak temperature, duration "
                        "above threshold, affected cryobox IDs, and QA impact disposition signed within 48 hours."
                    ),
                    (
                        "Section 3: Chain-of-Custody Barcoding & Freeze-Thaw Limits. Every 2D DataMatrix cryovial scan logs "
                        "operator ID, freezer/tower/box/slot coordinates, and cumulative freeze-thaw cycle count into the validated "
                        "LabVantage LIMS. Plasma ctDNA aliquots observe a hard maximum of 3 freeze-thaw cycles to prevent cell-free "
                        "DNA fragmentation and preserve 0.15% VAF assay sensitivity."
                    ),
                    (
                        "Section 4: Preventive Maintenance & Liquid Nitrogen Supply. Ultra-low compressor filters are cleaned "
                        "monthly, door gaskets inspected quarterly, and NIST probe recalibrations performed annually with certificate "
                        "traceability. Bulk LN2 supply tanks auto-fill vapor-phase freezers daily and trigger vendor replenishment "
                        "orders automatically when tank level drops below 35%."
                    ),
                    (
                        "Section 5: Dry-Ice Courier Qualification & IATA Shipping. External clinical site shipments use validated "
                        "72-hour Phase-Change / Dry-Ice UN1845 insulated shippers containing at least 12kg pelletized dry ice and "
                        "calibrated TempTale Ultra USB loggers. Shipments are dispatched exclusively Monday through Wednesday "
                        "via World Courier to eliminate weekend customs transit holds."
                    ),
                ],
            },
            {
                "title": "PostgreSQL Dump: Clinical Trial Site Enrollment & Screen Failure Log",
                "filename": "clinical_trial_site_enrollment.sql",
                "source_type": "db_dump",
                "department": "Clinical Research",
                "confidentiality": "Confidential",
                "tags": ["enrollment", "sites", "sql", "clinical-ops", "oncology"],
                "content": _vanguard_sites_sql(),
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
                        "total impurities <= 0.50%, and water content <= 0.5% by Karl Fischer titration. Reference lot GMP-LOT-2026-19 "
                        "released at 99.1% purity with 0.04% highest single impurity."
                    ),
                    (
                        "Section 2: Elemental Impurities & ICH Q3D Compliance. Because Step 4 synthesis employs a Suzuki palladium "
                        "coupling catalyst, residual palladium must be verified below 10 ppm by ICP-MS prior to Qualified Person (QP) "
                        "release using SiliaMetS thiol-scavenger resin polishing. Bacterial endotoxins are capped below 0.25 EU/mg "
                        "per USP <85> and total aerobic microbial count below 100 CFU/g."
                    ),
                    (
                        "Section 3: Stability & Shelf-Life Program. Long-term ICH Q1A stability chambers (25°C / 60% RH) and "
                        "accelerated chambers (40°C / 75% RH) support a validated 36-month shelf life in HDPE drums with double "
                        "LDPE nitrogen-purged liners and silica desiccant canisters. Pull points occur at Months 0, 3, 6, 9, 12, "
                        "18, 24, and 36 for appearance, XRPD polymorph Form A verification, assay, and dissolution."
                    ),
                    (
                        "Section 4: Synthetic Route Control Strategy & Critical Process Parameters. The 6-step cGMP synthesis "
                        "tracks 9 Critical Process Parameters (CPPs) including Step 3 chiral hydrogenation pressure (4.0 ± 0.2 bar), "
                        "Step 4 Suzuki coupling temperature (78 ± 2°C), and Step 6 final recrystallization cooling ramp (0.25°C/min) "
                        "to ensure consistent particle size distribution (D90 <= 25 microns) for uniform oral bioavailability."
                    ),
                    (
                        "Section 5: Analytical Method Validation & QP Release Checklist. HPLC purity method AM-VB774-02 is validated "
                        "per ICH Q2(R1) for specificity, linearity (R^2 >= 0.9995 across 50%–150% nominal), accuracy (98.5%–101.5%), "
                        "and precision (RSD <= 0.5%). Qualified Person batch disposition requires verified Certificate of Analysis (CoA), "
                        "closed deviation/CAPA review, and electronic 21 CFR Part 11 dual sign-off."
                    ),
                ],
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
                        "enzymatic IC50 of 0.9 nM and a 610-fold selectivity index over off-target TRKB, avoiding the neurocognitive "
                        "side effects seen with legacy third-generation ALK inhibitors."
                    ),
                    (
                        "Section 2: Preclinical GLP Toxicology & CNS Penetration. In 28-day GLP repeat-dose toxicology studies "
                        "in cynomolgus monkeys, VB-902 demonstrated a No-Observed-Adverse-Effect Level (NOAEL) of 45 mg/kg/day "
                        "with zero QTc prolongation on cardiovascular telemetry and reversible mild liver enzyme elevation only at "
                        "120 mg/kg/day. Crucially, brain penetration achieved an unbound brain-to-plasma ratio Kp,uu of 0.72, "
                        "supporting durable efficacy in NSCLC patients presenting with CNS brain metastases."
                    ),
                    (
                        "Section 3: In-Vivo Intracranial Xenograft Efficacy. In luciferized ALK-G1202R intracranial mouse xenograft "
                        "models, oral VB-902 at 15 mg/kg QD achieved 94% complete intracranial tumor regression by Day 21 and "
                        "prolonged median survival beyond 110 days versus 34 days in vehicle controls and 52 days in comparator arms."
                    ),
                    (
                        "Section 4: CMC Spray-Dried Dispersion Formulation. To ensure dose-proportional exposure across Phase I "
                        "cohorts (10mg to 180mg), VB-902 is formulated as an amorphous Spray-Dried Dispersion (SDD) with HPMCAS-M "
                        "polymer (25% drug load) compressed into film-coated immediate-release tablets achieving 88% dissolution in 30 minutes."
                    ),
                    (
                        "Section 5: Regulatory Timeline & FDA Division Questions. Vanguard BioLabs plans IND submission in Q2 2027 "
                        "with Phase I first-in-human Bayesian Optimal Interval (BOIN) dose escalation targeted for Q3 2027 across "
                        "5 US academic oncology centers, seeking concurrence on a 10mg starting dose (1/10th STD10) and early "
                        "Breakthrough Therapy Designation criteria upon Phase Ib CNS response readout."
                    ),
                ],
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
                        "to the Vanguard Pharmacovigilance safety desk within 24 hours of awareness via the Argus Safety eCRF portal. "
                        "Fatal or life-threatening Suspected Unexpected Serious Adverse Reactions (SUSARs) require expedited FDA "
                        "MedWatch / E2B(R3) submission within 7 calendar days (with complete follow-up report within an additional 8 days), "
                        "while all other non-fatal SUSARs must be filed within 15 calendar days."
                    ),
                    (
                        "Section 2: Coding & Aggregate Safety Reviews. All adverse events are coded using MedDRA v27.1 and "
                        "graded per NCI CTCAE v5.0, while concomitant medications are standardized via WHODrug Global B3. "
                        "Aggregate Development Safety Update Reports (DSURs) are reconciled quarterly between the clinical database "
                        "and safety database and submitted annually to FDA, EMA, and MHRA regulatory authorities."
                    ),
                    (
                        "Section 3: Causality, Expectedness & Unblinding Controls. Expectedness is adjudicated strictly against "
                        "the Reference Safety Information (RSI) section of the current Investigator's Brochure. Emergency "
                        "unblinding for SUSAR filing is performed exclusively by an independent PV safety physician so study "
                        "biostatisticians, clinical operations, and site investigators remain fully blinded."
                    ),
                    (
                        "Section 4: Signal Detection & Special Situations. Quantitative signal detection runs monthly using "
                        "proportional reporting ratios (PRR) and medical review of hepatotoxicity (Hy's Law), QTc prolongation, "
                        "and pneumonitis events of special interest. Pregnancy exposures in trial participants or partners are "
                        "tracked through delivery and 12-month infant follow-up regardless of adverse outcome."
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
                    "Electronic sign-offs on batch release and clinical protocol amendments require step-up MFA re-authentication "
                    "and bind printed signer name, meaning of signature (Author / Reviewer / QA Approval), and RFC 3161 trusted timestamp.\n\n"
                    "## PHI De-Identification (Safe Harbor)\n"
                    "Patient identifiers are stripped via Safe Harbor de-identification prior to vector indexing. "
                    "All 18 HIPAA Safe Harbor identifiers (names, MRNs, exact birth dates, geographic subdivisions smaller than "
                    "state, phone numbers, email addresses, and device serials) are replaced by salted study subject codes "
                    "(e.g., SUBJ-4410). No Protected Health Information (PHI) ever leaves Vanguard BioLabs' isolated tenant namespace.\n\n"
                    "## GAMP 5 Computer System Validation & Record Retention\n"
                    "All GxP computerized systems (LIMS, eTMF, EDC, Chromeleon CDS) follow GAMP 5 Category 4 validation protocols "
                    "covering User Requirements Specification (URS), Installation/Operational/Performance Qualification (IQ/OQ/PQ), "
                    "and formal change control. Electronic Trial Master File (eTMF) records are retained in immutable storage for "
                    "15 years post-marketing authorization.\n\n"
                    "## Role-Based Access, Time Sync & Annual Inspection Readiness\n"
                    "System clocks across all laboratory instruments and cloud servers synchronize continuously to Stratum-1 NTP "
                    "sources with maximum drift < 100ms. Quarterly mock FDA BIMO inspections verify audit-trail completeness, "
                    "training compliance matrices, and Business Associate Agreement (BAA) coverage across every external vendor."
                ),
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
                    "3. UMI duplicate consensus collapsing (fgbio) and dual somatic variant calling via Mutect2 + Strelka2 consensus.\n\n"
                    "## Depth, Throughput & Cloud Economics\n"
                    "Clinical ctDNA assays enforce a minimum deduplicated coverage depth of 500x (2,500x raw) to resolve "
                    "low-frequency resistance mutations down to 0.15% VAF. Median pipeline turnaround time from FASTQ ingestion "
                    "to annotated VCF clinical report is 4.5 hours at an average compute cost of $11.40 per sample.\n\n"
                    "## Automated QC Gates & Cross-Sample Contamination Detection\n"
                    "Every sequencing batch runs VerifyBamID2 contamination checks (fail threshold > 1.0% cross-sample contamination), "
                    "Picard HS-Metrics on-target capture rate (>= 75%), and sex-concordance verification against LIMS metadata before "
                    "unlocking downstream variant annotation.\n\n"
                    "## Clinical Variant Annotation & Reproducibility\n"
                    "Consensus somatic variants are annotated against Ensembl VEP, COSMIC, ClinVar, and OncoKB Level 1–4 actionability "
                    "tiers, with full Nextflow execution traces, container digests, and reference checksums archived per run so any "
                    "historical clinical report can be reproduced bit-for-bit during FDA PMA review."
                ),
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
                    "## Chronological Lab Investigation\n"
                    "QC analysts verified mobile phase acetonitrile/buffer preparation, column oven stability (35.0°C ± 0.1°C), "
                    "and pump pressure ripple before isolating an elevated 38-bar backpressure rise localized to column serial C18-884.\n\n"
                    "## Root Cause Analysis (5-Why)\n"
                    "Tear-down inspection identified a partially occluded stainless-steel C18 column inlet frit after 1,400 "
                    "cumulative injections, exceeding preventive replacement guidance. Retrospective audit of the preceding 12 "
                    "sequences confirmed all earlier batch releases met +/-0.4% retention-time stability with zero out-of-trend impact.\n\n"
                    "## Corrective & Preventive Actions (CAPA-418)\n"
                    "1. Reduced mandatory C18 analytical column retirement limit from 1,500 to 900 cumulative injections across "
                    "all QC labs with LIMS-enforced injection counters.\n"
                    "2. Configured Chromeleon CDS software to enforce automated 6-injection system-suitability RSD checks "
                    "(RSD <= 0.5%) and pressure-delta interlocks before unlocking batch sequence runs.\n"
                    "3. Completed 90-day effectiveness check across 48 consecutive cGMP assay runs with 100% first-pass suitability compliance."
                ),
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
                    "## Pre-Analytical Specimen Handling & Double-Spin Protocol\n"
                    "Streck BCT blood tubes remain stable at ambient temperature (18–25°C) for up to 7 days prior to dual-spin "
                    "plasma separation (1,600g for 10 min followed by 16,000g for 10 min) to eliminate genomic DNA contamination "
                    "from lysed white blood cells.\n\n"
                    "## PMA Bridging Strategy & Joint Regulatory Governance\n"
                    "Retrospective plasma aliquots from all 240 Phase IIb VB-774 subjects are stored in biorepository -80°C "
                    "freezers to support concurrent FDA Premarket Approval (PMA) bridging alongside the Phase III NDA submission. "
                    "Joint Steering Committee milestones target analytical verification lock in Q4 2027, PMA module submission "
                    "in Q2 2028, and CMS National Coverage Determination alignment upon commercial launch."
                ),
            },
            {
                "title": "CSV Export: High-Throughput Assay Screening Results",
                "filename": "assay_screening_batch_42.csv",
                "source_type": "db_dump",
                "department": "Data & Analytics",
                "confidentiality": "Confidential",
                "tags": ["assay", "ic50", "csv", "genomics", "kinase"],
                "content": _vanguard_assay_csv(),
            },
            {
                "title": "JSON Export: Patent Portfolio & IP Exclusivity Schedule",
                "filename": "patent_portfolio_exclusivity.json",
                "source_type": "db_dump",
                "department": "Legal & Risk",
                "confidentiality": "Restricted",
                "tags": ["patents", "ip", "exclusivity", "json", "legal"],
                "content": _vanguard_patents_json(),
            },
        ],
    },
    {
        "tenant_id": "ten_alpenwerk_gmbh",
        "name": "AlpenWerk Maschinenbau GmbH",
        "slug": "alpenwerk-gmbh",
        "industry": "CNC-Präzisionsmaschinen & Industrie-Service (DACH)",
        "language": "de",
        "namespace": "ns_alpenwerk_gmbh",
        "admin_email": "lukas.weber@alpenwerk-gmbh.de",
        "admin_name": "Lukas Weber (Leiter IT & Service)",
        "admin_password": "DemoPassword123!",
        "viewer_email": "pruefer.gast@alpenwerk-gmbh.de",
        "viewer_name": "Anna Berger (Externer Audit-Prüfer)",
        "role": "owner",
        "docs": [
            {
                "title": "DSGVO-Datenschutzrichtlinie & Auftragsverarbeitung (AVV) 2026",
                "filename": "DSGVO_Datenschutzrichtlinie_AVV_2026.pdf",
                "source_type": "pdf",
                "department": "Security & Compliance",
                "confidentiality": "Confidential",
                "tags": ["dsgvo", "avv", "datenschutz", "eu-central-1", "iso27001"],
                "pages": [
                    (
                        "Abschnitt 1: Datenresidenz und EU-Verarbeitung. Sämtliche Kundendokumente, Wartungsprotokolle "
                        "und personenbezogene Daten der AlpenWerk Maschinenbau GmbH werden ausschließlich in "
                        "ISO-27001-zertifizierten Rechenzentren in Frankfurt am Main (eu-central-1) verarbeitet. "
                        "Eine Übermittlung in Drittländer außerhalb der EU/des EWR ist ohne gesonderte "
                        "Standardvertragsklauseln (SCC) und Freigabe des Datenschutzbeauftragten untersagt.\n\n"
                        "Abschnitt 2: Verschlüsselung und Zugriffskontrolle. Ruhende Daten werden mittels AES-256-GCM "
                        "verschlüsselt, die Übertragung erfolgt ausschließlich über TLS 1.3. Für alle KI-gestützten "
                        "Assistenzsysteme gilt strikte Mandantentrennung (Tenant-Isolation) sowie rollenbasierte "
                        "Zugriffssteuerung (RBAC) nach dem Minimalprinzip (Owner, Admin, Member, Viewer)."
                    ),
                    (
                        "Abschnitt 3: Löschfristen, Betroffenenrechte und Audit-Protokolle. Gemäß Art. 17 DSGVO werden "
                        "personenbezogene Anfrageinhalte in Audit-Logs automatisch pseudonymisiert (E-Mails, IBANs und "
                        "Telefonnummern werden vor der Speicherung maskiert). Die reguläre Aufbewahrungsfrist für "
                        "Zugriffsprotokolle beträgt 90 Tage; Datenexporte nach Art. 20 DSGVO werden innerhalb von "
                        "72 Stunden als strukturiertes JSON-Paket bereitgestellt. Datenschutzvorfälle müssen der "
                        "zuständigen Aufsichtsbehörde (BayLDA) gemäß Art. 33 DSGVO binnen 72 Stunden gemeldet werden."
                    ),
                ],
            },
            {
                "title": "Notion: Wartungshandbuch CNC-Fräszentrum AW-500X & Störungscode AW-404",
                "filename": "notion_wartungshandbuch_aw500x.md",
                "source_type": "notion",
                "department": "Engineering",
                "confidentiality": "Internal",
                "tags": ["aw-500x", "aw-404", "cnc", "wartung", "störung"],
                "content": (
                    "# Wartungshandbuch CNC-Fräszentrum AW-500X\n\n"
                    "## Störungscode AW-404 — Kühlmitteldruck-Abfall\n"
                    "Sinkt der Hochdruck-Kühlmitteldruck an der Hauptspindel länger als 8 Sekunden unter 4,2 bar, "
                    "löst die Steuerung den Störungscode AW-404 aus und fährt die Spindel innerhalb von 12 Sekunden "
                    "kontrolliert in die Notabschaltung (Eilgang-Stopp). Vor dem Wiederanlauf muss der Feinstfilter "
                    "ET-8821 geprüft und das Druckregelventil V-19 entlüftet werden.\n\n"
                    "## Planmäßige Wartungsintervalle\n"
                    "Die präventive Hauptwartung der AW-500X ist alle 2.500 Betriebsstunden oder spätestens nach "
                    "12 Monaten durchzuführen. Die maximale Spindeldrehzahl beträgt 18.000 rpm bei einer "
                    "Positioniergenauigkeit von ±0,005 mm.\n\n"
                    "## 24/7 Bereitschaftsdienst München\n"
                    "Kunden mit Platin-Wartungsvertrag erreichen den technischen Bereitschaftsdienst unter der "
                    "Service-Kennung MUC-OPS-24 mit garantierter Fernwartungs-Reaktionszeit von 2 Stunden und "
                    "Vor-Ort-Einsatz in DACH innerhalb von 8 Stunden."
                ),
            },
            {
                "title": "CSV Export: DACH Wartungsverträge & Ersatzteil-SLAs 2026",
                "filename": "wartungsvertraege_ersatzteile_2026.csv",
                "source_type": "db_dump",
                "department": "Finance",
                "confidentiality": "Restricted",
                "tags": ["wartungsvertrag", "sla", "ersatzteile", "csv", "dach"],
                "content": (
                    "vertrag_id,kunde,region,tarif,reaktionszeit_std,jahresgebuehr_eur,kuendigungsfrist_monate,haupt_ersatzteil\n"
                    "WV-2026-01,Bavaria Präzisionstechnik AG,Bayern,Platin 24/7,2,48500,3,ET-8821 Hochdruck-Feinstfilter\n"
                    "WV-2026-02,Schwaben Antriebssysteme GmbH,Baden-Württemberg,Gold Business,4,31200,3,ET-9040 Spindellager-Satz\n"
                    "WV-2026-03,Helvetia Feinmechanik AG,Zürich (CH),Platin 24/7,2,54000,6,ET-8821 Hochdruck-Feinstfilter\n"
                    "WV-2026-04,Donau Werkzeugbau GmbH,Wien (AT),Silber Standard,8,18900,3,ET-7712 Druckregelventil V-19\n"
                    "WV-2026-05,RheinMetallurgik KG,NRW,Gold Business,4,36800,3,ET-9040 Spindellager-Satz\n"
                ),
            },
            {
                "title": "ISO 9001 Qualitätssicherung & 8D-Reklamationsprozess",
                "filename": "ISO_9001_Qualitaetssicherung_Reklamationsprozess.pdf",
                "source_type": "pdf",
                "department": "Operations",
                "confidentiality": "Internal",
                "tags": ["iso9001", "qualität", "8d-report", "gewährleistung"],
                "pages": [
                    (
                        "Abschnitt 1: Fertigungstoleranzen und Endabnahme. Jedes ausgelieferte Bearbeitungszentrum "
                        "durchläuft eine 16-stündige Laser-Interferometrie-Abnahme gemäß DIN ISO 230-2. "
                        "Zulässige Rundlaufabweichung an der Spindelnase ist maximal 0,003 mm; die Wiederholgenauigkeit "
                        "muss innerhalb von ±0,005 mm liegen.\n\n"
                        "Abschnitt 2: Reklamationen, 8D-Report und Gewährleistung. Bei kritischen Qualitätsabweichungen "
                        "erstellt die Qualitätssicherung binnen 24 Stunden Sofortmaßnahmen (D3) und liefert einen "
                        "vollständigen 8D-Report innerhalb von 48 Stunden. Die reguläre Gewährleistungsfrist für "
                        "Neumaschinen beträgt 24 Monate oder 4.000 Betriebsstunden, je nachdem, was zuerst eintritt."
                    ),
                ],
            },
        ],
    },
]
