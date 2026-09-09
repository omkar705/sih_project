# Phase 12 — End-to-End Integration + Scientific Validation Documentation

**Project**: SIH 26146 — NTRO  
**Platform**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Component**: Phase 12 End-to-End Pipeline Orchestration & Scientific Evaluation Harness  
**Status**: Implemented, Verified, and Sealed  

---

## 1. Executive Summary & Mission Scope

Phase 12 integrates all sealed analytical layers (Phases 0 through 11) into an automated, deterministic 8-stage operational pipeline orchestrator accompanied by an isolated, scientifically rigorous evaluation harness.

Prior to Phase 12, each investigative capability (ingestion, persistence, multi-modal correlation, NetworkX graph modeling, temporal pattern mining, behavioral feature extraction, Isolation Forest ML anomaly scoring, priority fusion, and case workspace management) operated as verified individual subsystems.

Phase 12 establishes:
1. **End-to-End Operational Pipeline Orchestrator**: Coordinates Stages 1 through 8 with strict stage contracts, canonical execution hashes, and machine-readable audit manifests.
2. **Strict Ground-Truth Firewall**: Scientific evaluation and ground truth annotations remain completely isolated in `backend/app/evaluation/`. Operational pipeline modules have zero awareness of ground-truth or scenario labels.
3. **Scientifically Rigorous Evaluation Metrics**: Precision@K, Recall@K, NDCG@K, Mean Reciprocal Rank (MRR), Precision-Recall AUC (PR-AUC), ROC-AUC, Top-K Yield, and Scenario Coverage without calibrated guilt claims.
4. **Evaluation-Only Ranking Ablations**: 5 comparative signal family ranking experiments that quantify multi-signal fusion value without altering Phase 9 production scoring formulas.
5. **Bounded Sensitivity & Stability Distributions**: Enforces graph traversal hops $\le 2$ in operational scopes, quantifies threshold trade-offs, and computes multi-seed rank correlation distributions.
6. **12-Point Data Quality & Deep Custody Chain Auditing**: Automated verification of entity presence, non-negative satoshis, temporal integrity, and unbroken backward custody from case references back to source raw evidence files.

---

## 2. Non-Negotiable Guardrails & Scientific Integrity

| Guardrail | Enforcement Mechanism | Verification Result |
| :--- | :--- | :--- |
| **Sealed Phases 0–11** | Zero modification of analytical semantics, fusion formulas, weights, or scoring code. | Confirmed untouched |
| **PostgreSQL Source of Truth** | All forensic evidence, graph metadata, anomalies, priorities, and cases reside in PostgreSQL. | Confirmed |
| **Zero Database Migrations** | Alembic migration head remains strictly at `008_phase11_case_workspace_schema`. | Verified `008` head |
| **Ground-Truth Firewall** | AST scan ensures zero imports of `app.evaluation` or ground truth in `app.pipeline` or operational services. | Verified AST audit |
| **Evaluation-Only Ablations** | Ablation runner only computes temporary comparative rankings; Phase 9 production priority records remain immutable. | Verified DB immutability |
| **Operational Graph Bound** | Graph expansion in operational contexts is bounded to $\le 2$ hops. Larger hops are restricted to offline analytical research. | Enforced in sensitivity |
| **No Auto-Case Creation** | Pipeline execution never automatically generates investigation cases. Cases require human investigator initiation. | Verified workflow test |
| **Ranking Signals $\ne$ Guilt** | Priority scores (0.00–100.00) are investigative triage signals, never probabilities of guilt or culpability. | Enforced across reports |
| **Strict Offline Operation** | Air-gapped execution; zero external HTTP/socket connections, telemetry, or cloud dependencies. | Verified socket intercept test |

---

## 3. The 8-Stage Operational Pipeline Orchestrator

The pipeline orchestrator executes sequential stage contracts, preserving provenance links and computing canonical hashes at each boundary:

```
[ Raw Evidence Files ]
         │
         ▼
[ Stage 1: Ingestion & Validation ] (Phase 2)
  ├── Strict schema parsing (CSV/JSON)
  ├── Anomaly quarantine & conflict recording
  └── Evidence file SHA-256 hashing
         │
         ▼
[ Stage 2: PostgreSQL Persistence ] (Phase 3)
  ├── Batch transaction & input/output persistence
  ├── Network observation cataloging
  └── RecordProvenanceModel audit links
         │
         ▼
[ Stage 3: Multi-Modal Correlation ] (Phase 4)
  ├── Temporal co-occurrence windowing
  ├── Direct topology & behavioral correlations
  └── EvidenceCorrelationModel generation
         │
         ▼
[ Stage 4: Evidence Graph Engine ] (Phase 5)
  ├── MultiDiGraph in-memory projection
  ├── Canonical graph state hashing
  └── GraphRunModel persistence
         │
         ▼
[ Stage 5: Temporal Intelligence ] (Phase 6)
  ├── Burst, rapid relay, and peeling chain mining
  └── TemporalFindingModel generation
         │
         ▼
[ Stage 6: Behavioral Feature Engine ] (Phase 7)
  ├── Entity feature vector extraction
  └── BehavioralFeatureRecordModel generation
         │
         ▼
[ Stage 7: AI/ML Anomaly Engine ] (Phase 8)
  ├── Unsupervised Isolation Forest training
  └── MLAnomalyResultModel inference (scores 0.0–100.0)
         │
         ▼
[ Stage 8: Investigative Intelligence ] (Phase 9)
  ├── Multi-subsystem evidence fusion
  ├── Independent evidence verification
  └── InvestigativePriorityModel generation (scores 0.00–100.00)
```

Each stage execution is governed by a `StageContract` recording:
- `stage_name`: Explicit `StageName` enum value
- `status`: `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`, or `SKIPPED`
- `start_time` / `end_time` / `duration_seconds`
- `record_counts`: Detailed stage metrics (valid, quarantined, duplicate, evaluated)
- `result_hash`: Canonical SHA-256 result hash
- `error_diagnostics`: Structured exception details if failure occurs

When any stage experiences a critical failure, downstream stages are immediately marked `SKIPPED`, and an immutable `PipelineRunManifest` is saved to disk and exposed via read-only API.

---

## 4. Scientific Evaluation Package (`app.evaluation`)

The evaluation package operates strictly post-hoc on persisted pipeline runs:

### A. Ground-Truth Loader (`ground_truth.py`)
Loads isolated synthetic ground truth records (`GroundTruthRecord`) generated from controlled simulation scenarios. Supports querying whether an entity is explicitly annotated as `suspicious_like` or `benign`.

### B. Mathematical Metrics Calculator (`metrics.py`)
Computes unbiased statistical ranking and classification curves:
- **Precision@K & Recall@K**: Evaluated at cutoffs $K \in [5, 10, 20, 50]$.
- **NDCG@K**: Discounted cumulative gain using binary relevance $\mathrm{rel}_i \in \{0, 1\}$.
- **Mean Reciprocal Rank (MRR)**: $1 / \mathrm{rank}_1$ of the first positive entity.
- **PR-AUC**: Numerical integration of the Precision-Recall curve.
- **ROC-AUC**: Numerical integration of True Positive Rate vs. False Positive Rate.
- **Top-K Yield**: Percentage of flagged suspicious-like entities within top $K$ ranks.
- **Operational Binary Metrics**: False Positive Rate (FPR) and False Negative Rate (FNR) evaluated at the default threshold of 60.0.

### C. Signal Family Ablations (`ablations.py`)
Compares multi-signal priority performance against 4 isolated evaluation-only configurations:
1. `FULL_SIGNAL_SET`: Full production baseline (ML + Temporal + Graph + Correlation + Behavioral).
2. `ABLATION_ML_ONLY`: Ranks entities exclusively by normalized ML anomaly scores.
3. `ABLATION_TEMPORAL_GRAPH`: Ranks entities by structural graph and temporal findings.
4. `ABLATION_CORRELATION_BEHAVIORAL`: Ranks entities by cross-layer correlation and behavioral features.
5. `ABLATION_NO_CROSS_LAYER`: Omits cross-layer network-blockchain correlation signals.

### D. Bounded Sensitivity Analysis (`sensitivity.py`)
- Sweeps priority decision thresholds across `[40.0, 50.0, 60.0, 70.0, 80.0]`.
- Sweeps ranking cutoffs $K \in [5, 10, 20, 50]$.
- Enforces strict operational graph hop limits $\le 2$, with $> 2$ hops explicitly categorized as offline analytical scalability research.

### E. Multi-Seed Stability Distributions (`stability.py`)
Quantifies empirical ranking stability across controlled random seeds (e.g., 42, 101, 2024):
- Pairwise Spearman rank correlation coefficient ($\rho$) distribution.
- Kendall tau ($\tau$) rank correlation distribution.
- Top-5, Top-10, and Top-20 Jaccard set similarities across seeds.
- Mean score variation across entity evaluations.
- Maximum rank displacement.

### F. 12-Point Forensic Data Quality Validator (`data_quality.py`)
1. Presence of expected entity types.
2. Zero negative satoshi financial amounts across inputs, outputs, and fees.
3. Presence of valid non-null timestamps.
4. Absence of duplicate transactions or observation keys.
5. Orphan input quarantine integrity.
6. Provenance continuity for all ingested entities.
7. Valid cross-layer correlation link references.
8. Graph projection run consistency.
9. Behavioral feature record validity.
10. ML normalized anomaly score bounds ($[0.0, 100.0]$).
11. Phase 9 investigative priority score bounds ($[0.00, 100.00]$).
12. Case reference foreign-key integrity without dangling pointers.

### G. Deep Custody Chain Provenance Validator (`provenance_validator.py`)
Traces complete backward custody chains for 6 core finding and entity types:
- Transaction records $\rightarrow$ `RecordProvenanceModel` $\rightarrow$ `IngestionRunModel` $\rightarrow$ `EvidenceFileModel`
- Network observations $\rightarrow$ `RecordProvenanceModel` $\rightarrow$ `IngestionRunModel` $\rightarrow$ `EvidenceFileModel`
- Address records $\rightarrow$ `AddressTransactionModel` $\rightarrow$ Transaction custody chain
- Correlations $\rightarrow$ `CorrelationEvidenceLinkModel` $\rightarrow$ Source record provenance
- Temporal findings $\rightarrow$ `TemporalAnalysisRunModel` $\rightarrow$ Underlying transactions/observations
- ML anomaly results $\rightarrow$ `MLInferenceRunModel` $\rightarrow$ `MLModel` $\rightarrow$ `BehavioralFeatureRecordModel`

---

## 5. Read-Only Pipeline Manifest API

Implemented in `backend/app/api/v1/pipeline.py` and registered in `backend/app/api/v1/router.py`:
- `GET /api/v1/pipeline/runs`: List summary of historical pipeline runs with overall status, duration, and dataset name.
- `GET /api/v1/pipeline/runs/{pipeline_run_id}`: Retrieve full machine-readable audit manifest with stage contracts, record counts, and canonical hashes.

This endpoint is strictly read-only and requires zero mutations or database migrations.
