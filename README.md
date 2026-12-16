# Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

[![Release](https://img.shields.io/badge/Release-v1.0.0-brightgreen.svg)](RELEASE.md)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB.svg?logo=python&logoColor=white)](#tech-stack)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688.svg?logo=fastapi&logoColor=white)](#tech-stack)
[![React](https://img.shields.io/badge/React%2018-TypeScript-61DAFB.svg?logo=react&logoColor=black)](#tech-stack)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1.svg?logo=postgresql&logoColor=white)](#tech-stack)
[![Architecture](https://img.shields.io/badge/Air--Gapped-Offline--First-darkgreen.svg)](#offline-first--security-guarantees)

An end-to-end, air-gapped forensic analytics and link-investigation platform for Bitcoin transaction flows and P2P network telemetry. Designed around an **"Evidence, Not Verdicts"** architecture, it ingests multi-format telemetry, correlates network-layer observations with on-chain transactions, projects multi-modal evidence graphs, computes temporal and behavioral features, runs unsupervised anomaly detection, and surfaces explainable investigative leads inside an interactive case workspace.

---

## Core Philosophy: "Evidence, Not Verdicts"

Automated analytics should accelerate human investigation without replacing investigator judgment. Every layer in the platform strictly separates:

- **Observed Facts**: Immutable network relay telemetry, block timestamps, transaction inputs/outputs, and raw cryptographic hashes.
- **Derived Relationships**: Deterministic cross-layer correlations and multi-hop graph paths with explicit provenance links.
- **Inferred Signals**: Unsupervised ML anomaly scores, temporal burst detections, and behavioral deviations.
- **Investigator Hypotheses**: Analyst notes, case workflows, and triage priorities managed in persistent case dossiers.

> [!IMPORTANT]
> The platform enforces strict forensic non-attribution invariants across schemas, scoring logic, and UI disclaimers:
> - **Anomaly $\neq$ Crime** — Statistical outliers highlight unusual structure, not unlawful intent.
> - **IP $\neq$ Person** — Network telemetry captures relay/peer observation points, not transaction originators or identities.
> - **Address $\neq$ Identity** — On-chain addresses are cryptographic scripts, not verified legal owners.
> - **Priority $\neq$ Guilt** — Investigative priority scores rank leads for human triage, never probability of culpability.

---

## Key Capabilities

- **Multi-Format Ingestion & Quarantine (`Phase 2`)**: Format-agnostic streaming ingestion for **CSV, NDJSON, JSON arrays, and XML** (hardened with `defusedxml` against DTD/XXE attacks), 4-tier validation, SHA-256 file fingerprinting, and non-destructive quarantine for malformed or orphan records.
- **Authoritative PostgreSQL Persistence (`Phase 3`)**: Normalized relational schema governed by Alembic migrations, exact integer Satoshi precision (`BIGINT` + `NUMERIC(16,8)`), content-hash conflict detection (`evidence_conflicts`), and unbroken $M:N$ record provenance (`record_provenance`).
- **Cross-Layer Evidence Correlation (`Phase 4`)**: Deterministic correlation engine linking layer-3/4 P2P network observations (`src_ip`, `dst_ip`, ports, timestamps, ASN) to layer-7 blockchain transactions and addresses using a controlled non-attributive vocabulary.
- **Multi-Modal Evidence Graph (`Phase 5`)**: In-memory `networkx.MultiDiGraph` projection strictly typed over `IP`, `TRANSACTION`, and `ADDRESS` nodes, partitioning `OBSERVED` telemetry edges from `DERIVED` analytical links with canonical SHA-256 graph hashing.
- **Temporal Dynamics & Burst Mining (`Phase 6`)**: Detects rapid transaction bursts ($\ge 5$ transactions in $< 60$ seconds), velocity acceleration, co-occurrence windows, repeated interactions, and coordinated relay motifs.
- **Closed Behavioral Feature Registry (`Phase 7`)**: Deterministic extraction of **47 entity-scoped features** (16 IP, 15 Transaction, 16 Address) covering fan-in/fan-out ratios, value velocity, interval variance, and graph topology.
- **Unsupervised ML Anomaly Detection (`Phase 8`)**: `scikit-learn` Isolation Forest scoring normalized to `[0, 100]` with post-hoc heuristic feature-deviation explanations.
- **Multi-Subsystem Priority Fusion (`Phase 9`)**: Combines graph, temporal, correlation, behavioral, and ML signals under epistemic independence rules to produce deterministic, explainable triage leads (`HIGH`, `MEDIUM`, `LOW` confidence bands).
- **Interactive Investigation Graph UI (`Phase 10`)**: Cytoscape.js visual workspace featuring priority halos, observed vs. derived edge styling, hover spotlighting, bounded neighborhood expansion ($\le 2$ hops), focus mode, bounded shortest-path search ($\le 6$ hops), and timeline playback.
- **Case Management Workspace (`Phase 11`)**: Full investigation dossiers (`CASE-YYYY-XXXX`) with frozen priority snapshots, role-tagged entity links (`PRIMARY`, `SUPPORTING`, `CONTEXT`, `FOLLOW_UP`), isolated hypothesis notes, follow-up action tracking, cross-case recurrence alerts, and audit timelines.
- **End-to-End Orchestrator & Scientific Validation (`Phases 12–13`)**: 8-stage deterministic pipeline runner paired with a ground-truth-isolated evaluation harness (Precision@K, NDCG@K, PR-AUC, 5-way ablation studies, multi-seed stability) and hardened air-gapped Docker deployment.

---

## System Architecture

```text
  RAW TELEMETRY & BLOCKCHAIN DATA (CSV / JSON / NDJSON / XML)
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │ 1. Ingestion, Validation & Quarantine (FastAPI/Pandas) │
  └───────────────────────────┬────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │ 2. Authoritative Persistence (PostgreSQL 16 + Alembic) │
  │    12 Core Evidence Tables + SHA-256 Chain of Custody  │
  └───────────────────────────┬────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │ 3. Cross-Layer Correlation & Evidence Graph (NetworkX) │
  └───────────────────────────┬────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │ 4. Temporal Analysis + 47 Behavioral Features          │
  └───────────────────────────┬────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │ 5. Isolation Forest ML + Multi-Signal Priority Fusion  │
  └───────────────────────────┬────────────────────────────┘
                              │
            ┌─────────────────┴─────────────────┐
            ▼                                   ▼
  ┌───────────────────────┐           ┌───────────────────────┐
  │ Investigation Graph   │           │ Case Workspace        │
  │ (React + Cytoscape.js)│           │ (Dossiers & Custody)  │
  └───────────────────────┘           └───────────────────────┘
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend API & Pipeline** | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn |
| **Database** | PostgreSQL 16 (Alpine), `psycopg2` |
| **Graph & Analytics** | NetworkX 3.4, Pandas, NumPy, `defusedxml` |
| **Machine Learning** | `scikit-learn` (Isolation Forest), `joblib` |
| **Frontend Console** | React 18, TypeScript, Vite, Tailwind CSS, Cytoscape.js, Lucide Icons |
| **Deployment & Security** | Docker, Docker Compose, Nginx (HTTP & optional TLS 1.2/1.3 reverse proxy), OpenSSL |
| **Testing** | `pytest`, Starlette `TestClient` |

---

## Project Structure

```text
├── backend/
│   ├── alembic/                  # Database schema migrations (head: 008_phase11_case_workspace_schema)
│   ├── app/
│   │   ├── api/v1/               # FastAPI routers (health, pipeline, investigations, cases)
│   │   ├── cases/                # Case management service, repository, and schemas
│   │   ├── core/                 # Config, security headers, offline GeoIP, redacting logger
│   │   ├── correlation/          # Cross-layer correlation rules and service
│   │   ├── db/                   # SQLAlchemy models, session lifecycle, persistence service
│   │   ├── evaluation/           # Ground-truth-isolated metrics, ablations, stability, sensitivity
│   │   ├── feature/              # 47-feature behavioral extractors (IP, TX, Address)
│   │   ├── graph/                # NetworkX MultiDiGraph builder, resolver, canonical hashing
│   │   ├── ingestion/            # CSV/JSON/XML adapters, 4-tier validators, quarantine, provenance
│   │   ├── intelligence/         # Multi-subsystem evidence fusion, priority scoring, explanations
│   │   ├── ml/                   # Isolation Forest training, inference, heuristic explanations
│   │   ├── pipeline/             # 8-stage end-to-end pipeline orchestrator
│   │   ├── synthetic/            # Deterministic 11-scenario synthetic dataset generator
│   │   └── temporal/             # Burst, velocity, motif, and coordination analyzers
│   ├── requirements/             # Pinned Python dependencies
│   └── tests/                    # Automated unit, integration, and hardening tests
├── frontend/
│   └── src/
│       ├── components/cases/     # Case dashboard, dossier workspace, attachment modals
│       ├── components/graph/     # Cytoscape canvas, timeline playback, edge/context panels
│       ├── components/           # System health & diagnostics dashboard
│       ├── services/             # Typed API clients
│       └── types/                # TypeScript domain models
├── database/scripts/             # PostgreSQL initialization SQL
├── docs/                         # Architecture, operations manual, threat model, runbooks
├── scripts/                      # Dev/prod startup, offline install, backup/restore, TLS certs
├── docker-compose.yml            # Local development stack
├── docker-compose.prod.yml       # Hardened production stack
└── docker-compose.tls.yml        # Optional TLS 8443 reverse-proxy overlay
```

---

## Quick Start

### Prerequisites

- **Docker Engine** 24.0+ and **Docker Compose** v2.20+
- *(Optional for local non-container work)* Python 3.12 and Node.js 20+

### 1. Configure Environment

```bash
cp .env.example .env
```

Default port mappings (`docker-compose.yml`):

| Service | Container Name | Internal Port | Host Port |
| :--- | :--- | :---: | :---: |
| **Frontend Console** | `btc-intel-frontend` | `3001` | `3001` |
| **FastAPI Backend** | `btc-intel-backend` | `8001` | `8001` |
| **PostgreSQL 16** | `btc-intel-postgres` | `5432` | `5434` |

### 2. Start the Platform

**Docker Compose (Cross-Platform):**
```bash
docker compose up -d --build
```

**PowerShell (Windows):**
```powershell
.\scripts\start-dev.ps1
```

Once healthy, access:
- **Investigation Console**: [http://localhost:3001](http://localhost:3001)
- **8-Point Health Diagnostics**: [http://localhost:8001/api/v1/health](http://localhost:8001/api/v1/health)
- **Interactive API Docs (Swagger)**: [http://localhost:8001/docs](http://localhost:8001/docs)

### 3. Generate a Synthetic Benchmark Dataset (Optional)

Run the deterministic 11-scenario generator inside the backend container to populate sample CSVs and a cryptographic audit manifest under `data/generated/`:

```bash
docker exec btc-intel-backend python -m app.synthetic.generate --seed 42 --output-dir data/generated
```

### 4. Stop the Platform

```bash
docker compose down        # Stop and remove containers (preserves btc_intel_pgdata volume)
docker compose down -v     # Clean reset including database volume
```

---

## Production & Air-Gapped Deployment

Production orchestration (`docker-compose.prod.yml`) removes host database port exposure, runs containers as non-root users (`appuser` UID 10001 and `nginx`), enforces defensive HTTP security headers (`X-Frame-Options: DENY`, `Content-Security-Policy`, `Cache-Control: no-store`), and supports an optional local CA + TLS 1.2/1.3 reverse proxy on port `8443` (`docker-compose.tls.yml`).

```bash
./scripts/install-offline.sh          # Standard HTTP production deployment (port 3001)
./scripts/install-offline.sh --tls    # Hardened TLS deployment (port 8443)
./scripts/verify-installation.sh      # Pre-flight health, migration, and offline audit
./scripts/backup-db.sh                # Gzipped PostgreSQL backup + SHA-256 checksum
```

See the [Operations Manual](docs/operations_manual.md) for full air-gapped packaging, certificate rotation, and disaster recovery procedures.

---

## Testing & Verification

### Backend Test Suite (Containerized Python 3.12)

```bash
docker exec btc-intel-backend pytest tests/ -v -m "not slow"
```

### Direct Host Checks

```bash
# Backend unit/integration tests (requires Python 3.12 + requirements/test.txt)
cd backend
pytest tests/ -v

# Frontend TypeScript check & production build
cd frontend
npm install
npm run typecheck
npm run build
```

---

## Offline-First & Security Guarantees

- **Zero External Network Dependencies**: No cloud LLM calls, no public blockchain explorer APIs, no remote GeoIP lookups, and no external CDN fonts or scripts.
- **Explicit Failure Over Silent Fallback**: Missing local services (e.g., unreachable PostgreSQL or absent local `GeoLite2-City.mmdb`) surface structured diagnostics instead of falling back to SQLite or online APIs.
- **Credential-Redacting Logging**: Log formatters automatically redact passwords, tokens, secret keys, and database URLs.
- **Git Hygiene**: `.env`, raw/generated datasets, database dumps, and private TLS keys (`*.key`, `*.pem`) are excluded via `.gitignore`.

---

## Documentation

- **[Unified Architecture Reference](docs/architecture_reference.md)** — End-to-end 8-stage pipeline design, ground-truth firewall, and subsystem boundaries.
- **[Platform Architecture & Schema Design](docs/architecture.md)** — Ingestion validation matrix, 12-table persistence invariants, and layered design.
- **[Operations & Deployment Manual](docs/operations_manual.md)** — Air-gapped installation, backup/restore, TLS certificate generation, and troubleshooting.
- **[Demonstration & Walkthrough Runbook](docs/demonstration_runbook.md)** — 10-step walkthrough covering ingestion, graph exploration, ML scoring, and chain-of-custody verification.
- **[Threat Model & Security Posture](docs/threat_model_security.md)** — STRIDE threat analysis, immutability guarantees, and forensic non-attribution policy.
- **[Synthetic Dataset Specification](docs/synthetic_dataset_specification.md)** — Data dictionary and 11 benign/suspicious-like simulation scenarios.
- **[Release Notes (v1.0.0)](RELEASE.md)** — Component matrix, verification summary, and known limitations.
