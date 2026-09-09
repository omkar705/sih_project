# Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

[![Status](https://img.shields.io/badge/Phase-0%20Foundation-blue.svg)](docs/architecture.md)
[![Runtime](https://img.shields.io/badge/Python-3.12-brightgreen.svg)](#6-prerequisites)
[![Architecture](https://img.shields.io/badge/Air--Gapped-Offline--First-darkgreen.svg)](#13-offline-first-principle)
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
DATA VALIDATION & NORMALIZATION
      |
      v
POSTGRESQL STORAGE (Persistent Local Volume)
      |
      v
CROSS-LAYER CORRELATION (Network-layer <-> Blockchain-layer)
      |
      v
ENTITY & RELATIONSHIP GRAPH (NetworkX Analytics)
      |
      v
TEMPORAL & BEHAVIORAL FEATURE ENGINEERING
      |
      v
AI / ML ANOMALY DETECTION (Isolation Forest + Clustering)
      |
      v
EVIDENCE FUSION & INVESTIGATIVE PRIORITY
      |
      v
EXPLAINABLE LEADS & PROVENANCE DOSSIER
      |
      v
FASTAPI REST BACKEND (Python 3.12)
      |
      v
REACT INVESTIGATION CONSOLE (TypeScript + Tailwind CSS)
      |
      v
HUMAN INVESTIGATOR REVIEW
```

---

## 5. Current Phase 0 Scope

Phase 0 establishes the engineering foundation for the platform:
- [x] Isolated project architecture with zero port collisions.
- [x] Authoritative Python 3.12 backend container with FastAPI.
- [x] PostgreSQL 16 service with persistent Docker volume storage.
- [x] React + TypeScript + Vite frontend console with Tailwind CSS.
- [x] Environment variable configuration with safe `.env.example` template.
- [x] Git safety rules preventing secret and dataset leaks.
- [x] Structured health, liveness, and readiness diagnostics.
- [x] Standardized error handling and credential-redacting logging.
- [x] Automated test suite verifying configuration, API startup, and database error states.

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

### Backend Test Suite (Pytest)
Run unit tests inside the backend directory:
```bash
cd backend
pip install -r requirements/test.txt
pytest tests/ -v
```

Or execute tests inside the running backend container:
```bash
docker compose exec backend pytest tests/ -v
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

## 14. What Is Intentionally NOT Implemented Yet

To preserve engineering rigor and adhere strictly to Phase 0 requirements, the following components are **intentionally not implemented**:
- [ ] Synthetic Bitcoin transaction generator
- [ ] Network observation telemetry generator
- [ ] AI/ML anomaly detection models (Isolation Forest)
- [ ] Entity clustering algorithms (DBSCAN / K-Means)
- [ ] Graph analytics and NetworkX intelligence algorithms
- [ ] Interactive Cytoscape.js link-analysis visualizer
- [ ] Temporal transaction correlation engine
- [ ] Automated risk/priority lead scoring
- [ ] Final case management investigation UI

These modules will be implemented systematically across Phases 1 through 9.
