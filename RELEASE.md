# Official Release Notes — Version 1.0.0

**Project**: SIH 26146 — NTRO: AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic  
**Platform**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Release Version**: `v1.0.0` (Production Freeze & Final Seal)  
**Release Date**: September 10, 2026  
**Final Alembic Head**: `008_phase11_case_workspace_schema`  
**Git Working Tree**: Clean / Sealed

---

## 1. Executive Summary

Version 1.0.0 marks the final, fully hardened, scientifically validated release of the SIH 26146 platform. The system ingests raw Bitcoin transaction and network telemetry, executes deterministic cross-layer correlation, projects multi-modal evidence graphs, computes temporal and behavioral features, performs unsupervised machine learning anomaly detection, synthesizes prioritized investigative leads, and enables interactive graph and case management under strict air-gapped conditions.

---

## 2. Platform Component Matrix

| Subsystem | Primary Technologies | Authority & Boundary |
|---|---|---|
| **Authoritative Core** | Python 3.12, FastAPI, SQLAlchemy 2.0 | Authoritative backend API and pipeline orchestration |
| **Authoritative Database** | PostgreSQL 16 Alpine, Alembic | Single source of truth for all evidence, graphs, and cases |
| **Graph Intelligence** | NetworkX 3.4.2, Cytoscape.js | In-memory graph projection and interactive visual canvas |
| **Machine Learning** | scikit-learn 1.6.1, NumPy, Pandas | Unsupervised Isolation Forest anomaly detection |
| **Investigative Console**| React 18, TypeScript, Vite, TailwindCSS | Air-gapped single-page investigative web interface |
| **Production Proxy** | Nginx Alpine | Hardened reverse proxy, security headers, optional TLS |
| **Deployment Engine** | Docker Engine 24+, Docker Compose v2.20+ | Standalone container orchestration with CPU/RAM caps |

---

## 3. Key Achievements & Capabilities Delivered

### Phases 0–3: Engineering Foundation & Authoritative Persistence
- Air-gapped project structure with strict offline invariants.
- Deterministic ingestion adapters for CSV, JSON, and XML formats.
- Complete quarantine isolation for malformed or conflicting records.
- Unbroken chain of custody via `RecordProvenanceModel` storing source file hashes and row offsets.

### Phases 4–7: Analytics, Graph & Feature Engineering
- Sub-second cross-layer correlation linking P2P broadcast observations to confirmed blockchain transactions.
- Multi-modal evidence graph distinguishing factual `OBSERVED` telemetry from analytical `DERIVED` links.
- Temporal burst analysis and coordinated relay detection.
- Phase 7 closed behavioral feature registry with 47 approved entity-scoped features (16 IP, 15 TRANSACTION, 16 ADDRESS).

### Phases 8–11: AI/ML, Intelligence Fusion & Case Workspace
- Unsupervised Isolation Forest anomaly detection with post-hoc heuristic explanation using empirical feature deviation/marginal contribution; not exact tree attribution, Shapley attribution, causal attribution, or probability.
- Multi-subsystem investigative priority lead scoring adhering to epistemic independence.
- High-performance Cytoscape.js investigation graph with Focus Mode and Bounded Path Finding.
- Formal Case Management Workspace with audit trails, investigator notes, and evidence attachment.

### Phases 12–13: Validation Harness & Production Hardening
- 8-stage operational pipeline orchestrator connecting Phases 2 through 9.
- Post-hoc scientific validation harness with strict ground-truth firewall.
- 5-configuration ablation study evaluating benchmark ranking performance across signal family subsets.
- Hardened Linux distribution with dual-profile orchestration (HTTP / TLS on port 8443).
- Comprehensive 8-point health diagnostic endpoint (`/api/v1/health`).
- Complete operator manuals, evaluator runbooks, and disaster recovery backup/restore scripts.

---

## 4. Verification & Validation Metrics

- **Backend Platform Tests**: 300 passed, 0 failed (including 4 Phase 13 hardening tests).
- **Case Workspace Tests**: 12 passed, 0 failed.
- **Phase 13 Hardening Tests**: 4 passed, 0 failed.
- **Frontend Build**: 0 TypeScript errors; Vite production build succeeds cleanly.
- **Offline Compliance**: 0 external network requests; zero CDN or remote font dependencies.
- **Database Schema**: Frozen at `008_phase11_case_workspace_schema` (zero new migrations).
- **DeepPrep Invariance**: `DeepPrep/` directory verified completely untouched.

---

## 5. Known Limitations & Forensic Disclaimers

1. **Synthetic Data Calibration**: Performance benchmarks were evaluated on controlled synthetic Bitcoin transaction and network telemetry datasets. Real-world mainnet transaction volumes will require appropriate hardware sizing.
2. **Operational Graph Query Bounds**: To ensure real-time responsiveness and prevent browser rendering lag, neighborhood graph expansion is bounded to $\le 2$ hops.
3. **Forensic Non-Attribution**: Investigative priority scores are designed for operational triage of suspicious-like patterns. They **never** constitute legal proof of guilt, criminality, or personal identity attribution.
