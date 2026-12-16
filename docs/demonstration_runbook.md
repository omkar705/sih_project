# System Demonstration & Walkthrough Runbook

**Platform**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Version**: v1.0.0  
**Execution Environment**: Air-Gapped / Isolated Workstation  
**Dataset Basis**: Controlled Synthetic Demonstration Dataset

---

## Forensic Terminology & Scientific Disclaimers

Before walking through the system, note the platform's core scientific safeguards:

> [!IMPORTANT]
> 1. **Priority $\neq$ Guilt**: Investigative priority scores reflect operational triage urgency for analytical leads. They **never** determine legal culpability, criminal intent, or identity attribution.
> 2. **Anomaly $\neq$ Crime**: Statistical anomalies and timing outliers are analytical leads requiring human corroboration, not proof of wrongdoing.
> 3. **Correlation $\neq$ Proof**: Co-occurrence between P2P broadcast timestamps and block-confirmed transactions indicates temporal alignment, not deterministic origin.
> 4. **Epistemic Class Distinction**:
>    - `OBSERVED`: Direct factual telemetry recorded by network sensors or blockchain ledgers.
>    - `DERIVED`: Multi-hop deterministic graph paths or correlation links.
>    - `INFERRED`: Machine learning anomaly scores and statistical clustering.
> 5. **Controlled Synthetic Dataset**: This walkthrough runs exclusively on the project's generated synthetic dataset, engineered to model Bitcoin transaction and network telemetry fields. It does not involve real-world intercepts or live user data.

---

## 10-Step Walkthrough

### Step 1: Application-Level Offline Verification & System Health
1. Verify that the platform runs cleanly offline:
   ```bash
   ./scripts/verify-installation.sh
   ```
   The static AST audit confirms zero external URLs, zero CDNs, and zero remote endpoints.
2. Review the 8-point diagnostic output verifying that the API, PostgreSQL, Alembic migrations (`008_phase11_case_workspace_schema`), storage paths, and ML models are operational.
3. Note GeoIP status:
   - Identifies whether local MMDB enrichment (`GeoLite2-City.mmdb`) is available or whether the system is operating in embedded ISO-country normalization registry mode.
4. Open the web console at `http://localhost:3001`.

---

### Step 2: Multi-Modal Ingestion & Quarantine Isolation
1. Navigate to the **Ingestion Console** (or execute the ingestion pipeline).
2. Ingest synthetic demonstration files modeling network and blockchain telemetry:
   - Blockchain transactions (`transactions.csv`)
   - Network peer telemetry (`network_observations.csv`)
3. Key behaviors:
   - Deterministic SHA-256 evidence hashing computed before persistence.
   - Syntactic and structural validation against strict schemas.
   - Automatic quarantine of corrupt records (`quarantined_records`) without halting valid record persistence.

---

### Step 3: Cross-Layer Evidence Correlation
1. Navigate to the **Correlations View** / API results.
2. Observe how the platform correlates:
   - Layer 3/4 network broadcast observations (IP address, port, timestamp, ASN) with Layer 7 blockchain transactions (TXID, inputs, outputs, fee).
   - Generates deterministic correlation keys (`SHA-256`).
   - Records correlation confidence scores and supporting provenance IDs.

---

### Step 4: Interactive Evidence Graph Workspace
1. Navigate to the **Investigation Graph** tab.
2. Explore the visual entity language:
   - **IP Addresses**: Cyber blue rounded rectangles with country code and ASN badges.
   - **Transactions**: Amber rotated diamonds displaying satoshi/BTC values.
   - **Addresses**: Emerald ellipses displaying transaction counts.
   - **Priority Halos**: CRITICAL (rose), HIGH (amber), MEDIUM (sky), LOW (slate).
   - **Epistemic Borders**: Solid borders for `OBSERVED` telemetry vs dashed borders for `DERIVED` correlation links.
3. Interactive tools:
   - **Hover Spotlight**: Hovering dims unrelated nodes while highlighting immediate 1-hop neighbors.
   - **Neighborhood Expansion**: Double-click an entity to dynamically expand 1 hop from PostgreSQL without rearranging the existing layout.
   - **Focus Mode**: Isolate the selected subgraph with animated camera zooming.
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
1. Inspect the behavioral feature registry and ML anomaly outputs:
   - Closed behavioral feature registry with 47 approved entity-scoped features (16 IP, 15 TRANSACTION, 16 ADDRESS).
   - Metrics include fan-in/fan-out ratios, value velocity, observation interval variance, and graph structural metrics.
2. Unsupervised **Isolation Forest** inference:
   - Anomaly scores normalized to $0.0 - 100.0$.
   - Post-hoc heuristic explanation using empirical feature deviation/marginal contribution (not exact tree, Shapley, or causal attribution).

---

### Step 7: Investigative Priority Lead Generation
1. Review the top-ranked investigative leads:
   - Ordered deterministically by `priority_score DESC, entity_id ASC`.
   - Multi-subsystem score breakdown (Graph + Temporal + ML + Correlation + Behavioral).
   - Confidence bands (`HIGH`, `MEDIUM`, `LOW`) based on corroborated evidence count.
2. Review the neutral forensic explanation generated for each lead.

---

### Step 8: Case Workspace & Formal Evidence Attachment
1. Navigate to the **Cases Workspace** tab.
2. Create a new case:
   - Title: `Operation Vanguard - Flow Analysis`
   - Case Number: `CASE-2026-0001`
   - Priority: `HIGH`
3. Attach prioritized findings:
   - Select top high-priority transactions and observed IP addresses.
   - Assign investigative reference roles: `PRIMARY`, `SUPPORTING`, `CONTEXT`, `FOLLOW_UP`.
4. Add investigator notes categorized by `OBSERVATION`, `HYPOTHESIS`, `LEAD`, or `PROCEDURAL`.
5. Create follow-up action items and track status transitions.

---

### Step 9: Cryptographic Provenance & Chain of Custody
1. Select any intelligence finding in the Case Workspace.
2. Inspect the unbroken audit trail:
   - `InvestigativePriorityRecord`
   - $\to$ `MLAnomalyResult` & `TemporalFinding`
   - $\to$ `BehavioralFeatureRecord`
   - $\to$ `EvidenceCorrelationRecord`
   - $\to$ `RecordProvenanceModel` (Authoritative Evidence)
   - $\to$ Raw evidence file SHA-256 hash.

---

### Step 10: Scientific Validation & Benchmark Reporting
1. Review empirical benchmark evaluation outputs from `backend/app/evaluation/`:
   - Measured ranking metrics on the synthetic benchmark dataset: Precision@10, NDCG@10, PR-AUC.
2. Inspect the 5-Configuration Ablation Study:
   - `FULL_SIGNAL_SET` vs `ML_ONLY` vs `TEMPORAL_GRAPH` vs `CORRELATION_BEHAVIORAL` vs `NO_CROSS_LAYER`.
   - Compare ranking performance across signal subsets under the strict ground-truth firewall.
