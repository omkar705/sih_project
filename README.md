# Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

[![Status](https://img.shields.io/badge/Release-v1.0.0%20Sealed-brightgreen.svg)](RELEASE.md)
[![Runtime](https://img.shields.io/badge/Python-3.12-brightgreen.svg)](#6-prerequisites)
[![Architecture](https://img.shields.io/badge/Air--Gapped-Offline--First-darkgreen.svg)](#13-offline-first-principle)
[![Tests](https://img.shields.io/badge/Tests-300%20Platform%20Tests%20Passed-success.svg)](#10-how-to-run-tests)
[![SIH](https://img.shields.io/badge/SIH-26146-orange.svg)](#2-sih-problem-statement)

---

## 1. Project Name
**Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform**

---

## 2. SIH Problem Statement
- **Problem ID**: SIH 26146
- **Title**: AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic
- **Organization**: National Technical Research Organisation (NTRO)

---

## 3. Product Purpose & Philosophy

### Product Purpose
Build a complete, local, air-gapped investigative platform that ingests bulk Bitcoin transaction data and network telemetry (in CSV, JSON, and XML), correlates network-layer observations (IP/port/timing) with blockchain-layer data (wallet/TXID/amount), constructs an entity/transaction graph, applies explainable machine learning to prioritize anomalous patterns, and presents ranked investigative leads through an interactive visual console.

### Core Philosophy: "Evidence, Not Verdicts"
The platform does **not** replace the human investigator or issue automated determinations of criminal guilt. It helps human analysts navigate and filter large transaction datasets to surface explainable leads.

The architecture strictly distinguishes:
- **Observed Facts**: Immutable network packets, recorded block timestamps, transaction inputs/outputs.
- **Derived Features**: Calculated fan-outs, temporal deltas, flow volumes, address degrees.
- **Inferred Relationships**: Heuristic co-spend clusters, multi-hop payment chains.
- **Investigative Hypotheses**: Priority-ranked leads for human analyst verification.

> [!IMPORTANT]
> The system **never** equates:
> - `Anomaly == Crime`
> - `IP == Person`
> - `Address == Person`
> - `Cluster == Identity`
> - `Network Observation == Transaction Origin`
> - `Risk / Priority == Probability of Guilt`

---

## 4. High-Level Architecture

The end-to-end data pipeline follows a sequential, verified flow:

```
RAW OBSERVATIONS (CSV / JSON / XML)
      |
      v
DATA VALIDATION & NORMALIZATION (Phase 2)
      |
      v
POSTGRESQL PERSISTENCE (Phase 3 - 12 Authoritative Tables)
      |
      v
CROSS-LAYER CORRELATION (Phase 4 - 3 Correlation Tables)
      |
      v
ENTITY & RELATIONSHIP GRAPH (NetworkX Analytics) [Phase 5]
      |
      v
TEMPORAL & BEHAVIORAL FEATURE ENGINEERING [Phase 6]
      |
      v
AI / ML ANOMALY DETECTION (Isolation Forest + Clustering) [Phase 6]
      |
      v
EVIDENCE FUSION & INVESTIGATIVE PRIORITY [Phase 7]
      |
      v
EXPLAINABLE LEADS & PROVENANCE DOSSIER [Phase 7]
      |
      v
FASTAPI REST BACKEND (Python 3.12)
      |
      v
REACT INVESTIGATION CONSOLE (TypeScript + Tailwind CSS) [Phase 8]
      |
      v
HUMAN INVESTIGATOR REVIEW
```

---

## 5. Current Implementation Status (Phases 0 - 4 Completed)

### Phase 0: Engineering Foundation
- [x] Isolated project architecture with zero port collisions.
- [x] Authoritative Python 3.12 backend container with FastAPI.
- [x] PostgreSQL 16 service with persistent Docker volume storage (port 5434).
- [x] React + TypeScript + Vite frontend console with Tailwind CSS (port 3001).
- [x] Environment variable configuration with safe `.env.example` template.
- [x] Git safety rules preventing secret and dataset leaks.
- [x] Structured health, liveness, and readiness diagnostics.
- [x] Standardized error handling and credential-redacting logging.

### Phase 1: Synthetic Dataset Engine
- [x] Deterministic scenario-driven Bitcoin synthetic transaction generator (11 scenarios).
- [x] Network observation telemetry generator with hop latency and relay simulation.
- [x] Strict scientific isolation: ground-truth benchmark labels separated from analytical outputs.
- [x] Cryptographic audit manifests for all generated datasets.

### Phase 2: Ingestion & Data Quality Pipeline
- [x] Format-agnostic ingestion supporting CSV, NDJSON, JSON arrays, and XML.
- [x] Authoritative secure XML parsing with `defusedxml` (forbid DTD, entities, external references).
- [x] Record-family-aware 4-tier validation matrix (Syntactic, Structural, Semantic, Cross-Record).
- [x] Non-destructive forensic quarantine capturing error codes and raw malformed payloads.
- [x] Two-layer provenance: deterministic record-derived provenance vs operational run manifests.

### Phase 3: PostgreSQL Persistence Layer
- [x] Exactly 12 authoritative application persistence tables (plus Alembic tracking).
- [x] Declarative, bidirectional Alembic migration `001_phase3_schema`.
- [x] Deterministic address `tx_count` invariant: $\max(\max_{s \in S(A)} s, |T(A)|)$.
- [x] Content-Hash Decision Gate isolating material collisions in `evidence_conflicts` (no silent overwrites).
- [x] Canonical JSON network observation fingerprinting with sorted field boundaries.
- [x] Parent-first persistence & orphan child quarantine: Child records require an existing parent transaction; orphan child records are quarantined with `ORPHAN_CHILD_RECORD` rather than represented by synthetic stubs.
- [x] Exact financial precision (`BIGINT` satoshis, `NUMERIC(16,8)` BTC, zero float).
- [x] Forensic immutability with `ON DELETE RESTRICT` on quarantine and conflict records.

### Phase 4: Cross-Layer Evidence Correlation Engine
- [x] Exactly 3 correlation persistence tables: `correlation_runs`, `evidence_correlations`, `correlation_evidence_links`.
- [x] Declarative, bidirectional Alembic migration `002_phase4_correlation_schema`.
- [x] Deterministic correlation identity using SHA-256 and database uniqueness constraint.
- [x] Complete multi-run and multi-file provenance preservation through `correlation_evidence_links` junction table without arbitrary truncation.
- [x] Dual-transaction failure atomicity: relationship writes roll back on exception, while audit run record survives with `status=FAILED` and error details.
- [x] Source evidence immutability verified across all 8 Phase 3 persistence tables.
- [x] Rules A–E implemented with controlled non-attributive vocabulary:
  - Rule A: `NETWORK_TO_TRANSACTION` (`OBSERVED_ASSOCIATED_WITH_TX`)
  - Rule B: `UNIFIED_TO_TRANSACTION` (`OBSERVED_ASSOCIATED_WITH_TX`)
  - Rule C1: `TRANSACTION_INPUT_ADDRESS` (`SPENT_FROM_INPUT_ADDRESS`)
  - Rule C2: `TRANSACTION_OUTPUT_ADDRESS` (`RECEIVED_TO_OUTPUT_ADDRESS`)
  - Rule D: `NETWORK_TO_ADDRESS_DERIVED` (`DERIVED_LINK_VIA_TRANSACTION`, intermediate TXID preserved)
  - Rule E: `NETWORK_UNIFIED_MATCH` (`CO_OBSERVED_TELEMETRY_MATCH`, 100% exact 6-field equality)
- [x] Complete test suite passing: 109 passed tests in Docker Python 3.12 runtime.

### Phase 5: Entity Resolution & Evidence Graph Engine
- [x] In-memory `networkx.MultiDiGraph` analytical projection constructed strictly from PostgreSQL authoritative source of truth.
- [x] Strictly whitelisted node types: `IP`, `TRANSACTION`, `ADDRESS` only. Zero fabricated entities (person, wallet owner, criminal, organization).
- [x] Multi-edge preservation: distinct evidence relationships between identical endpoints remain independent MultiDiGraph edges with deterministic distinct edge IDs.
- [x] Critical Requirement 1: `NETWORK_UNIFIED_MATCH` represented as `IP -> IP` edge only while strictly preserving observation-level evidence (network fingerprint, source observation ID, unified observation ID, correlation ID, 6-field exact match context, non-intrinsic disclaimer).
- [x] Critical Requirement 2: Deterministic canonical graph representation with SHA-256 and standard cryptographic collision resistance; volatile operational execution metadata excluded from hash.
- [x] Critical Requirement 4: Explicit `OBSERVED` vs `DERIVED` edge partition; `NETWORK_DERIVED_ADDRESS` preserves intermediate transaction TXID.
- [x] Critical Requirement 6: Source immutability verified across all 15 Phase 3 and Phase 4 tables.
- [x] Critical Requirement 7: Empty database state produces valid empty MultiDiGraph and deterministic hash.
- [x] 10-point Graph integrity validation matrix enforced via `EvidenceGraphValidator`.
- [x] Operational audit lifecycle (`RUNNING` -> `SUCCESS` | `FAILED`) tracked in `graph_runs` PostgreSQL table.
- [x] Complete test suite passing: 135 passed tests (all 109 Phase 0–4 + 26 Phase 5) in Docker Python 3.12 runtime.

---

## 6. Prerequisites

### Production / Container Runtime (Recommended)
- **Docker Desktop** (version 24.0+ or Docker Engine 29+)
- **Docker Compose** (v2.20+ or v5.4.0+)
- WSL2 with Ubuntu (for Windows hosts)

### Local Development Runtime (Optional for direct host running)
- **Python**: 3.12.x (Docker handles this automatically; host machine Python 3.13/3.14 is unaffected)
- **Node.js**: 20.x or 24.x
- **npm**: 10.x or 11.x
- **Git**: 2.40+

---

## 7. Environment Configuration

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. The default `.env` is pre-configured with safe development defaults and non-conflicting port bindings:
   ```ini
   # Application
   APP_NAME=Offline-First Bitcoin Investigative Intelligence Platform
   APP_ENV=development
   APP_HOST=0.0.0.0
   APP_PORT=8001
   API_V1_PREFIX=/api/v1
   DEBUG=true

   # Secrets (Local development only)
   APP_SECRET_KEY=sih_dev_secret_key_8f3d6c9a2e1b4f7a0d5c8e2b6a9d1e4f
   ALLOWED_ORIGINS=http://localhost:3001,http://127.0.0.1:3001

   # Air-Gap Enforcement
   OFFLINE_MODE_STRICT=true

   # PostgreSQL
   POSTGRES_USER=sih_user
   POSTGRES_PASSWORD=sih_secure_dev_password_2026
   POSTGRES_DB=sih_intel_db
   DB_HOST=postgres
   DB_PORT=5432

   # Host Port Mappings
   HOST_FRONTEND_PORT=3001
   HOST_BACKEND_PORT=8001
   HOST_DB_PORT=5434
   ```

---

## 8. How to Start the System

### Option A: Complete Docker Compose Stack (Recommended)
Start all services (PostgreSQL, Backend, Frontend) in the background:
```bash
docker compose up -d --build
```

Verify service status:
```bash
docker compose ps
```

Access the services in your browser:
- **Frontend Console**: [http://localhost:3001](http://localhost:3001)
- **Backend Health Check**: [http://localhost:8001/api/v1/health](http://localhost:8001/api/v1/health)
- **Backend Interactive API Docs**: [http://localhost:8001/docs](http://localhost:8001/docs)

### Option B: Using Developer Script (PowerShell)
```powershell
.\scripts\start-dev.ps1
```

---

## 9. How to Stop the System

### Docker Compose
```bash
docker compose down
```

To stop containers while preserving persistent database data:
```bash
docker compose stop
```

To stop and remove containers, networks, and persistent database volumes (Clean Reset):
```bash
docker compose down -v
```

### Using Developer Script (PowerShell)
```powershell
.\scripts\stop-dev.ps1
```

---

## 10. How to Run Tests

### Authoritative Container Test Execution (Recommended)
Run the full automated test suite (Phases 0 through 13) inside the authoritative Docker Python 3.12 environment:
```bash
docker exec sih-backend pytest tests/ -v -m "not slow"
# Output: 300 passed in ~145s
```

### Backend Test Suite (Direct Host)
Run unit tests inside the backend directory:
```bash
cd backend
pip install -r requirements/test.txt
pytest tests/ -v
```

### Frontend Build & Type Check
Verify TypeScript compilation and Vite build:
```bash
cd frontend
npm install
npm run build
```

### Developer Test Script (PowerShell)
```powershell
.\scripts\run-tests.ps1
```

---

## 11. Port Mappings & Isolation Policy

To avoid conflicts with existing projects (such as DeepPrep on ports `3000`, `8000`, and `5433`), this platform utilizes dedicated host ports:

| Service | Container Service Name | Internal Container Port | Host Bound Port | Collision Avoided |
| :--- | :--- | :---: | :---: | :--- |
| **Frontend** | `sih-frontend` | `3001` | **`3001`** | DeepPrep Frontend (`3000`) |
| **Backend** | `sih-backend` | `8001` | **`8001`** | DeepPrep Backend (`8000`) |
| **Database** | `sih-postgres` | `5432` | **`5434`** | PostgreSQL default (`5432`) & DeepPrep (`5433`) |

---

## 12. Security Rules

1. **Zero Committed Secrets**: `.env` is listed in `.gitignore` and is never committed. Only `.env.example` is tracked.
2. **Data Directory Segregation**:
   - `data/raw/`: Raw ingest data (never committed).
   - `data/processed/`: Normalized records (never committed).
   - `data/generated/`: Synthetic dataset generation outputs (never committed).
   - `data/reference/`: Local reference assets (e.g. offline GeoLite2 database).
3. **Structured Log Sanitization**: All log handlers automatically scrub credentials, passwords, tokens, and database connection strings.
4. **Information Leak Prevention**: Stack traces and raw internal exceptions are suppressed from external API responses in non-development modes; errors generate unique correlation IDs.

---

## 13. Offline-First Principle

- The platform is designed for **air-gapped and restricted environments**.
- **No Silent Online Fallbacks**: The platform never falls back to online LLMs, public blockchain explorers, or remote GeoIP web services.
- **Explicit Failure Mode**: If a required local service (e.g., PostgreSQL or a local GeoIP MMDB) is absent, the system fails clearly with actionable diagnostics rather than attempting an unvetted fallback (such as silently switching to SQLite).

---

## 14. Project Implementation & Release Status (Phases 0–13 Sealed)

The platform has completed all 14 engineering phases and is officially frozen under **Release v1.0.0**:

- [x] **Phase 0**: Engineering Foundation, Docker, PostgreSQL, Initial Schemas
- [x] **Phase 1**: Synthetic Data Generator, Schemas & Integrity Constraints
- [x] **Phase 2**: Deterministic Ingestion Engine, Adapters, Quarantine & Normalization
- [x] **Phase 3**: PostgreSQL Persistence, Idempotency & Evidence Provenance
- [x] **Phase 4**: Cross-Layer Evidence Correlation Engine (P2P Broadcast <-> Blockchain TX)
- [x] **Phase 5**: Multi-Modal Evidence Graph Projection (NetworkX MultiDiGraph)
- [x] **Phase 6**: Temporal Dynamics, Velocity Acceleration & Burst Detection
- [x] **Phase 7**: Closed Behavioral Feature Registry (47 Approved Entity-Scoped Features: 16 IP, 15 TRANSACTION, 16 ADDRESS)
- [x] **Phase 8**: Unsupervised AI/ML Anomaly Detection Engine (Isolation Forest)
- [x] **Phase 9**: Multi-Subsystem Investigative Priority Lead Scoring & Explainability
- [x] **Phase 10**: Advanced Investigation Graph Workspace (Cytoscape.js, Focus Mode, Bounded Paths)
- [x] **Phase 11**: Formal Case Management Workspace, Investigator Notes & Evidence Attachment
- [x] **Phase 12**: End-to-End Operational Pipeline & Scientific Validation Harness
- [x] **Phase 13**: Offline Linux Distribution, Security Hardening & SIH Release Preparation

### Core Documentation Suite
- **[Operations Manual](docs/operations_manual.md)**: Deployment, air-gapped installation, maintenance, backup/restore.
- **[SIH Demonstration Runbook](docs/sih_demonstration_runbook.md)**: 10-step evaluator guide for technical judges.
- **[Threat Model & Security Posture](docs/threat_model_security.md)**: STRIDE analysis, forensic chain of custody, non-attribution safeguards.
- **[Unified Architecture Reference](docs/architecture_reference.md)**: Comprehensive architectural synthesis.
- **[Release Notes](RELEASE.md)**: Version 1.0.0 manifest, component matrix, and checksums.


