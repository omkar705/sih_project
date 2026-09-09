# Platform Architecture & Pipeline Design

**Platform Identity**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**SIH Problem Statement**: SIH 26146 — AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic  
**Stakeholder**: National Technical Research Organisation (NTRO)  
**Current Phase**: Phase 0 — Engineering Foundation  

---

## 1. Core Investigative Philosophy: "Evidence, Not Verdicts"

The platform is engineered for sensitive, restricted, offline investigative environments. It functions as an **investigative lead-generation and analysis aid**, not an automated verdict machine.

```
+-------------------------------------------------------------------------+
|                         INVESTIGATIVE PIPELINE                          |
|                                                                         |
|  RAW OBSERVATIONS                                                       |
|       |                                                                 |
|       v                                                                 |
|  DATA VALIDATION (CSV / JSON / XML)                                     |
|       |                                                                 |
|       v                                                                 |
|  CROSS-LAYER CORRELATION (Network IP/Port/Timing + Blockchain Wallet/TX)|
|       |                                                                 |
|       v                                                                 |
|  ENTITY / RELATIONSHIP MODEL (Observed Facts vs. Inferred Links)        |
|       |                                                                 |
|       v                                                                 |
|  INTELLIGENCE GRAPH (NetworkX Analytics)                                |
|       |                                                                 |
|       v                                                                 |
|  TEMPORAL + GRAPH + BEHAVIOURAL FEATURE EXTRACTION                      |
|       |                                                                 |
|       v                                                                 |
|  AI / ML (Isolation Forest Anomaly Scoring + Entity Clustering)         |
|       |                                                                 |
|       v                                                                 |
|  EVIDENCE FUSION & INVESTIGATIVE PRIORITY RANKING                       |
|       |                                                                 |
|       v                                                                 |
|  EXPLAINABLE ALERTS & PROVENANCE                                        |
|       |                                                                 |
|       v                                                                 |
|  HUMAN INVESTIGATOR (Interactive Cytoscape.js Graph + Audit Trail)      |
+-------------------------------------------------------------------------+
```

### Inviolable Scientific Distinctions
Throughout all data models, analytical routines, and user interfaces, the platform strictly enforces the following distinctions:

| Never Conflate | Correct Investigative Understanding |
| :--- | :--- |
| **Anomaly != Crime** | Statistical outliers indicate unusual transaction morphology, not unlawful conduct. |
| **IP != Person** | An IP address identifies a network observation point (proxy, relay node, VPN, NAT), never a legal individual. |
| **Address != Person** | A Bitcoin address is an asymmetric cryptographic script/hash, not a person or entity identity. |
| **Cluster != Identity** | A wallet cluster represents co-spend heuristics or behavioral grouping, not a verified owner. |
| **Network Observation != Origin** | First-seen relay telemetry does not prove the transaction creator or sender identity. |
| **Risk Score != Guilt** | Investigative priority rank reflects triage urgency for human review, not probability of guilt. |

---

## 2. Layered System Architecture

```
+-------------------------------------------------------------------+
|                        FRONTEND INTERFACE                         |
|  React 18 + TypeScript + Vite + Tailwind CSS                      |
|  - Real-time Health Diagnostics (Phase 0)                         |
|  - [Future] Interactive Cytoscape.js Link-Analysis Graph          |
|  - [Future] Explainable Lead Dossier & Case Management            |
+---------------------------------+---------------------------------+
                                  |
               HTTP REST API (Host Port: 8001 / Proxy: 3001)
                                  |
+---------------------------------v---------------------------------+
|                        BACKEND RUNTIME                            |
|  Python 3.12 (Docker Container: sih-backend)                      |
|  FastAPI Framework with Pydantic & Structured Logging             |
|                                                                   |
|  [Phase 0 Active]                                                 |
|  - App Config & Strict Offline Enforcement                        |
|  - Health & Diagnostics Probes (/api/v1/health)                   |
|  - PostgreSQL Lifecycle & Connection Management                   |
|  - Safe Credential-Redacting Logging & Error Handling             |
|                                                                   |
|  [Future Phases]                                                  |
|  - Multi-format Ingestion: CSV, JSON, XML (Pandas, lxml)          |
|  - Cross-Layer Correlation Engine (IP/Time <-> TXID/Output)       |
|  - Graph Intelligence (NetworkX MultiDiGraph)                     |
|  - AI/ML Anomaly Engine (scikit-learn Isolation Forest)           |
|  - Entity Clustering (DBSCAN / K-Means)                           |
|  - Offline GeoIP Mapping (MaxMind GeoLite2 MMDB)                  |
|  - Lead Ranking, Evidence Provenance & Confidence Scoring         |
+---------------------------------+---------------------------------+
                                  |
               SQLAlchemy Connection Pool (Host Port: 5434)
                                  |
+---------------------------------v---------------------------------+
|                        PERSISTENT STORAGE                         |
|  PostgreSQL 16 (Alpine Container: sih-postgres)                   |
|  - Persistent Named Volume: sih_pgdata                            |
|  - [Phase 0 Active] Connectivity, Healthcheck, Init Scripts       |
|  - [Future] Normalized Blockchain & Telemetry Schema              |
|  - [Future] Alembic Schema Migrations                             |
+-------------------------------------------------------------------+
```

---

## 3. Strict Offline & Security Policies

1. **Air-Gapped Operation**:
   - The platform operates entirely without external internet connectivity.
   - Core capabilities never rely on cloud LLMs, online blockchain explorers, remote GeoIP lookup services, or third-party analytical APIs.
   - Any absence of a local dependency (e.g. missing GeoIP MMDB file or unreachable PostgreSQL service) results in an explicit, informative diagnostic failure. Silent fallbacks (such as auto-switching to SQLite or hitting an online API) are strictly forbidden.

2. **Data Classification & Segregation**:
   - `data/raw/`: Raw ingest files (CSV/JSON/XML). Ignored in Git.
   - `data/processed/`: Sanitized, validated datasets. Ignored in Git.
   - `data/generated/`: Synthetic dataset generation outputs. Ignored in Git.
   - `data/reference/`: Local reference data (e.g. offline GeoLite2 database).

3. **Zero Secrets in Code**:
   - All credentials (database credentials, encryption keys) load exclusively from environment variables or `.env`.
   - `.env` is explicitly barred from Git tracking via `.gitignore`.
   - Structured logging automatically redacts passwords, tokens, and sensitive strings.

---

## 4. Phase-by-Phase Roadmap

| Phase | Designation | Scope / Deliverables | Status |
| :---: | :--- | :--- | :---: |
| **Phase 0** | **Engineering Foundation** | Project scaffolding, Docker Compose, Python 3.12, FastAPI, PostgreSQL persistence, non-conflicting ports (3001, 8001, 5434), health diagnostics, unit tests, documentation. | **COMPLETED** |
| **Phase 1** | **Synthetic Dataset Generator** | Deterministic scenario-driven Bitcoin synthetic transaction generator (11 scenarios), isolated ground-truth benchmark labels, cryptographic audit manifest. | **COMPLETED** |
| **Phase 2** | **Ingestion & Data Quality Pipeline** | Format-agnostic ingestion (CSV, JSON array, NDJSON, XML), authoritative safe XML parser (`defusedxml.ElementTree`), column alias mapping, record-family-aware 4-tier validation, non-destructive quarantine, two-layer provenance (deterministic record provenance vs operational manifest). | **COMPLETED** |
| Phase 3 | Persistence & Storage | High-throughput PostgreSQL ingestion storage, SQLAlchemy models, and Alembic schema migrations. | Planned |
| Phase 4 | Cross-Layer Correlation | Time-windowed correlation between network observations (IP, port, timestamp) and blockchain events (TXID, inputs, outputs). | Planned |
| Phase 5 | Graph Intelligence | NetworkX entity/transaction graph construction, degree distribution, centrality, flow analytics. | Planned |
| Phase 6 | Feature Extraction & ML | Behavioral feature engineering, Isolation Forest anomaly detection, clustering. | Planned |
| Phase 7 | Evidence Fusion & Leads | Scoring engine fusing graph anomalies, temporal proximity, and behavioral patterns into explainable leads with confidence intervals. | Planned |
| Phase 8 | Investigation Frontend | React + Cytoscape.js interactive visualization, timeline analysis, lead ranking dashboard. | Planned |
| Phase 9 | Hardening & Air-Gap Audit | End-to-end air-gapped validation on Linux, performance optimization, user guide. | Planned |

---

## 5. Phase 2 — Ingestion & Data Quality Pipeline Specification

### A. Format-Agnostic Parsing & Security
- **CSV**: Standard library `csv.DictReader` with dialect sniffing (comma, semicolon, tab, pipe), UTF-8 BOM cleaning, and 1-based investigator-facing record index tracking.
- **NDJSON / JSONL**: Line-by-line streaming processing ($O(1)$ memory per line).
- **JSON Array**: Bounded in-memory parsing subject to configured `max_file_size_bytes` (100 MB default).
- **XML**: Authoritative `defusedxml.ElementTree` parser configured with:
  - `forbid_dtd=True`: strictly rejects `<!DOCTYPE ...>` (raises `DTDForbidden`)
  - `forbid_entities=True`: strictly rejects entity declarations (raises `EntitiesForbidden`)
  - `forbid_external=True`: strictly forbids external entity resolution (raises `ExternalReferenceForbidden`)
  - Memory-bounded streaming via `iterparse` with per-element clearing (`elem.clear()`).

### B. Two-Layer Provenance & Determinism Separation
1. **Layer A (Deterministic Record Provenance)**: Embedded in each `CanonicalRecord` as `RecordProvenance` (`source_file_sha256`, `source_file_name`, `source_record_index`, `source_record_hash`). Contains strictly immutable evidence-derived properties, with no `run_id` or execution timestamps.
2. **Layer B (Run-Specific Operational Manifest)**: Tracked in `IngestionRunManifest` (`run_id: UUID4`, `started_at`, `completed_at`, `duration_ms`, `total_records`, `valid_records`, `quarantined_records`, `canonical_dataset_hash`).
3. **Cryptographic Content Determinism**: `canonical_dataset_hash` computes SHA-256 over deterministically serialized canonical records (fixed key order, exact integer satoshis, NFC Unicode). Re-running the pipeline on identical evidence yields identical canonical hashes across distinct operational runs.

### C. Record-Family-Aware 4-Tier Validation Matrix
- **Tier 1 (Syntactic)**: Mandatory fields required per schema family (`unified_observation`, `transaction`, `network_observation`, `transaction_input`, `transaction_output`, `address`).
- **Tier 2 (Structural)**: Evaluated conditionally on present fields: IPv4/IPv6 syntax, port $[1, 65535]$, 64-hex TXIDs, ISO 3166-1 alpha-2 countries, uint32 ASNs, Bitcoin address formats.
- **Tier 3 (Semantic)**: Non-negativity on amounts and fees; timestamp bounds (genesis to $+24\text{h}$). Financial conservation check ($|\text{total\_input} - (\text{total\_output} + \text{fee})| \le 10^{-6}$) is strictly conditioned on full `transaction` records and explicitly skipped for network observations and individual UTXOs.
- **Tier 4 (Cross-Record)**: Batch duplicate detection keyed by record family identity keys (`txid`, `observation_id`, network 5-tuple, input/output index, address).

### D. Quarantine & Diagnostic Isolation
Invalid records are never silently dropped or admitted to canonical storage. They are captured in `QuarantinedRecord` with standardized `ErrorCode`, category, reason, line number, and sanitized raw snippet, exportable to JSON.
