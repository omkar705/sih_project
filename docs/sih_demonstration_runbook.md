# SIH Competition Demonstration Runbook & Evaluator Script

**Problem Statement**: SIH 26146 — NTRO: AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic  
**Platform**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Target Audience**: Smart India Hackathon (SIH) Technical Judges & NTRO Domain Evaluators  
**Execution Environment**: Strict Air-Gapped / Isolated Linux Workstation  
**Dataset Basis**: Controlled Synthetic Demonstration Dataset (Modeling SIH-Required Metadata Fields)

---

## Forensic Terminology & Scientific Disclaimers

Before beginning the evaluation, please note the platform's non-negotiable scientific safeguards:

> [!IMPORTANT]
> 1. **Priority $\neq$ Guilt**: Investigative priority scores reflect operational triage urgency for analytical leads. They **never** determine legal culpability, criminal intent, or identity attribution.
> 2. **Anomaly $\neq$ Crime**: Statistical anomalies and timing outliers are analytical leads requiring human corroboration, not proof of wrongdoing.
> 3. **Correlation $\neq$ Proof**: Co-occurrence between P2P broadcast timestamps and block-confirmed transactions indicates temporal alignment, not deterministic origin.
> 4. **Epistemic Class Distinction**:
>    - `OBSERVED`: Direct factual telemetry recorded by network sensors or blockchain ledgers.
>    - `DERIVED`: Multi-hop deterministic graph paths or correlation links.
>    - `INFERRED`: Machine learning anomaly scores and statistical clustering.
> 5. **Controlled Synthetic Dataset**: This demonstration executes exclusively on the project's generated synthetic dataset, engineered to model the specific Bitcoin and network telemetry fields defined in SIH Problem Statement 26146. It does not imply access to or exposure of classified or live NTRO operational data.

---

## 10-Step Demonstration Narrative

### Step 1: Application-Level Offline Verification & System Health
1. Demonstrate that the platform is verified offline at the application level:
   ```bash
   ./scripts/verify-installation.sh
   ```
   Show the evaluator that the static AST audit confirms zero external URLs, zero CDNs, and zero remote endpoints.
2. Review the 8-point diagnostic output verifying that API, PostgreSQL, Alembic migrations (`008_phase11_case_workspace_schema`), storage paths, and ML models are operational.
3. Note GeoIP status:
   - Identifies whether local MMDB enrichment (`GeoLite2-City.mmdb`) is available or whether the system is operating in embedded ISO-country normalization registry mode.
4. Open browser to `http://localhost:3001`.

---

### Step 2: Multi-Modal Ingestion & Quarantine Isolation
1. Navigate to the **Ingestion Console**.
2. Ingest synthetic demonstration files modeling SIH telemetry:
   - Blockchain transactions (`transactions.csv`)
   - Network peer telemetry (`network_observations.csv`)
3. Point out:
   - Deterministic SHA-256 evidence hashing computed before persistence.
   - Syntactic and structural validation against strict schemas.
   - Automatic quarantine of corrupt records (`quarantined_records`) without halting valid record persistence.

---

### Step 3: Cross-Layer Evidence Correlation
1. Navigate to the **Correlations View**.
2. Highlight how the platform correlates:
   - Layer 3/4 network broadcast observations (IP address, port, timestamp, ASN) with Layer 7 blockchain transactions (TXID, inputs, outputs, fee).
   - Generates deterministic correlation keys (`SHA-256(txid || ip || timestamp_window)`).
   - Records correlation confidence scores and supporting provenance IDs.

---

### Step 4: Interactive Evidence Graph Workspace
1. Navigate to the **Investigation Graph Canvas**.
2. Demonstrate the visual entity language:
   - **IP Addresses**: Cyber blue rounded rectangles with country code and ASN badges.
   - **Transactions**: Amber rotated diamonds displaying satoshi/BTC values.
   - **Addresses**: Emerald ellipses displaying transaction counts.
   - **Priority Halos**: CRITICAL (rose), HIGH (amber), MEDIUM (sky), LOW (slate).
   - **Epistemic Borders**: Solid borders for `OBSERVED` telemetry vs dashed borders for `DERIVED` correlation links.
3. Demonstrate interactive tools:
   - **Hover Spotlight**: Hovering dims unrelated nodes to 15% opacity while highlighting immediate 1-hop neighbors at 100%.
   - **Neighborhood Expansion**: Double-click an entity to dynamically expand 1 hop from the database without rearranging existing layout.
   - **Focus Mode**: Click Focus Mode to isolate the selected subgraph with animated camera zooming.
   - **Bounded Path Finding**: Select two entities and compute bounded shortest paths ($\le 6$ hops) across multi-modal edges.

---

### Step 5: Temporal Timeline Playback & Dynamics
1. Open the bottom **Temporal Timeline Slider**.
2. Click **Play** to observe temporal event progression:
   - Visual playback of transaction flow over time.
   - Automatic highlighting of temporal burst intervals ($\ge 5$ transactions in $< 60$ seconds).
   - Rapid sequential relay patterns across intermediary addresses.

---

### Step 6: Behavioral Feature Extraction & ML Anomaly Inference
1. Navigate to **Feature Engineering & ML Models**.
2. Explain the closed behavioral feature registry:
   - Phase 7 closed behavioral feature registry with 47 approved entity-scoped features (16 IP, 15 TRANSACTION, 16 ADDRESS).
   - Metrics include fan-in/fan-out ratios, value velocity, observation interval variance, and graph structural metrics.
3. View the unsupervised **Isolation Forest** inference:
   - Anomaly scores normalized to $0.0 - 100.0$.
   - Post-hoc heuristic explanation using empirical feature deviation/marginal contribution; not exact tree attribution, Shapley attribution, causal attribution, or probability.

---

### Step 7: Investigative Priority Lead Generation
1. Navigate to the **Priorities Triage Table**.
2. Review the top ranked investigative leads:
   - Ordered deterministically by `priority_score DESC, entity_id ASC`.
   - Multi-subsystem score breakdown (Graph + Temporal + ML + Correlation + Behavioral).
   - Confidence bands (`HIGH`, `MEDIUM`, `LOW`) based on corroborated evidence count.
3. Review the plain-language, neutral forensic explanation:
   - *"Entity exhibits rapid sequential transfer pattern and anomalous value velocity corroborated across 2 independent subsystems."*

---

### Step 8: Case Workspace & Formal Evidence Attachment
1. Navigate to the **Case Management Workspace**.
2. Create a new case:
   - Title: `Operation Vanguard - Flow Analysis`
   - Case Number: `CASE-2026-NTRO-001`
   - Classification: `RESTRICTED`
3. Attach prioritized findings:
   - Select top 2 high-priority transactions and primary observed IP address.
   - Assign investigative reference roles: `PRIMARY`, `SUPPORTING`, `CONTEXT`, `FOLLOW_UP`.
4. Add investigator notes with Markdown formatting.
5. Create follow-up tasks (e.g., *"Request subpoena for exchange deposit address"*).

---

### Step 9: Cryptographic Provenance & Chain of Custody
1. Select any intelligence finding in the Case Workspace.
2. Click **View Chain of Custody**.
3. Walk the evaluator through the complete unbroken audit trail:
   - `InvestigativePriorityRecord`
   - $\to$ `MLAnomalyResult` & `TemporalFinding`
   - $\to$ `BehavioralFeatureRecord`
   - $\to$ `EvidenceCorrelationRecord`
   - $\to$ `RecordProvenanceModel` (Phase 3 Authoritative Evidence)
   - $\to$ Raw evidence file SHA-256 hash.
4. Emphasize: *Every single finding in this platform traces back to an immutable raw file hash.*

---

### Step 10: Scientific Validation & Benchmark Reporting
1. Navigate to **Scientific Validation Reports**.
2. Present the empirical benchmark evaluation:
   - Measured ranking metrics on the synthetic benchmark dataset: Precision@10, NDCG@10, PR-AUC.
3. Display the 5-Configuration Ablation Study:
   - `FULL_SIGNAL_SET` vs `ML_ONLY` vs `TEMPORAL_GRAPH` vs `CORRELATION_BEHAVIORAL` vs `NO_CROSS_LAYER`.
   - Review benchmark observations comparing the five evaluation-only configurations on the synthetic dataset, noting that multi-signal fusion provides the highest top-$K$ precision on the benchmark.

---

## Conclusion & Judge Takeaway
The platform demonstrates an offline-first, mathematically sound, forensically auditable, and production-hardened intelligence system designed specifically for national security and law enforcement cyber forensic workflows.
