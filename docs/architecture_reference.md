# Platform Unified Architecture Reference (Phases 0–13)

**Project**: SIH 26146 — NTRO: AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic  
**Platform**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Target Release**: Release v1.0.0 (Production Freeze & Final Seal)

---

## 1. Architectural Mission & Core Philosophy

The platform addresses the critical challenge of analyzing Bitcoin transaction traffic under strict national security constraints:
- **Offline-First / Air-Gapped**: Zero cloud services, zero external APIs, zero CDN dependencies.
- **Evidence-Centric**: Every intelligence lead traces back to immutable raw file records and SHA-256 hashes.
- **Single Source of Truth**: PostgreSQL 16 stores all authoritative entities, correlations, graphs, signals, cases, and audit logs.
- **Scientifically Validated**: Information retrieval and anomaly metrics benchmarked against isolated ground truth without leaking labels to operational code.

---

## 2. End-to-End Operational Pipeline

```text
  [ Raw Ingestion Files (CSV, JSON, XML) ]
                   │
                   ▼
┌────────────────────────────────────────────────────────┐
│ Stage 1: Ingestion, Validation & Normalization (Ph 2) │
│ - Content SHA-256 hashing & Syntactic/Structural checks│
│ - Malformed record quarantine (quarantined_records)   │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Stage 2: Authoritative PostgreSQL Persistence (Ph 3)   │
│ - Atomic batch commits & Idempotent upserts           │
│ - Unbroken custody links (record_provenance)          │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Stage 3: Cross-Layer Evidence Correlation (Ph 4)      │
│ - Broadcast observation to confirmed transaction link  │
│ - Deterministic correlation keys (evidence_correlations)
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Stage 4: Multi-Modal Evidence Graph Projection (Ph 5)  │
│ - In-memory NetworkX MultiDiGraph projection           │
│ - OBSERVED telemetry vs DERIVED correlation edges      │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Stage 5: Temporal Pattern & Burst Analysis (Ph 6)      │
│ - Burst detection (>=5 txs in <60s)                    │
│ - Velocity acceleration & Coordinated relays          │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Stage 6: Canonical Behavioral Feature Engine (Ph 7)    │
│ - Fan-in / Fan-out ratios & Value velocity             │
│ - Closed registry: 47 features (16 IP, 15 TX, 16 ADDR) │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Stage 7: Unsupervised AI/ML Anomaly Engine (Ph 8)     │
│ - Trained Isolation Forest models (data/models/)       │
│ - Normalized anomaly scores & heuristic contributions  │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ Stage 8: Multi-Subsystem Investigative Priority (Ph 9) │
│ - Epistemic independence rules (Graph + Temp + ML + ..)│
│ - Ranked triage leads with explainable caveats         │
└──────────────────────────┬─────────────────────────────┘
                           │
           ┌───────────────┴───────────────┐
           ▼                               ▼
┌───────────────────────────┐   ┌───────────────────────────┐
│ Investigation Graph (Ph10)│   │ Case Workspace (Ph 11)    │
│ - Cytoscape.js canvas     │   │ - Case lifecycle & notes  │
│ - Focus mode & 2-hop bounds│  │ - Role-based attachments  │
└───────────────────────────┘   └───────────────────────────┘
```

---

## 3. Subsystem Architectural Boundaries

### A. Ground-Truth Firewall
- Operational pipeline code (`backend/app/pipeline/`, `backend/app/services/`) has **ZERO** awareness of ground-truth scenarios or labels.
- Scientific evaluation (`backend/app/evaluation/`) runs strictly post-hoc on persisted database entities.

### B. Database Schema & Migration Stability
- Schema migrations are governed by Alembic.
- Head is frozen at: `008_phase11_case_workspace_schema`.
- Zero new database migrations in Phases 12 and 13.

### C. Deployment & Container Architecture (Phase 13)
- Hardened multi-container deployment via Docker Compose (`docker-compose.prod.yml`).
- Dual-profile support:
  - Standard HTTP single-node demo console on port `3001`.
  - Hardened TLS reverse proxy on port `8443` using local private CA automation.
- Resource constraints, JSON logging rotation, non-root container users, and defensive HTTP security headers.
