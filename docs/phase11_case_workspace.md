# Phase 11 — Investigation Workspace & Case Intelligence Documentation

**Project**: SIH 26146 — NTRO  
**Platform**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Component**: Phase 11 Investigation Workspace & Persistent Case Intelligence  
**Status**: Implemented & Verified  

---

## 1. Core Mission & Architectural Role

Phase 11 introduces a **persistent investigator workflow and case management layer** on top of the immutable analytical foundations established in Phases 0–10. 

Prior to Phase 11, the platform delivered multi-signal entity intelligence, unsupervised machine learning anomalies, temporal clustering, correlation outputs, and graph visualizations, but lacked a persistent operational container for human investigators to organize findings, record working hypotheses, track tasks, and preserve historical inquiry snapshots.

Phase 11 solves this without modifying or corrupting upstream analytical semantics:
- **Upstream Phases 0–10 are SEALED and IMMUTABLE**. Phase 11 creates operational workflow records without altering any blockchain, network, graph, ML, or scoring tables.
- **PostgreSQL remains the single source of truth**. All cases, references, notes, actions, and audit logs are persistently stored in relational tables managed via Alembic migration `008_phase11_case_workspace_schema`.
- **DeepPrep and data engines remain completely untouched**.
- **100% Air-Gapped and Offline**: Zero cloud APIs, telemetry, remote font fetches, or external web dependencies.

---

## 2. Non-Negotiable Forensic Principles & Axioms

1. **Workflow Urgency vs. Guilt**:
   - `workflow_priority` (`URGENT`, `HIGH`, `MEDIUM`, `LOW`) governs **operational triage pace** and resource allocation.
   - It **NEVER** represents probability of guilt, criminal culpability, or investigative priority.
   - The UI and API explicitly enforce this distinction.

2. **Investigator Hypotheses vs. Verified Evidence**:
   - Investigator notes are categorized into `OBSERVATION`, `HYPOTHESIS`, `LEAD`, and `PROCEDURAL`.
   - Hypotheses and notes are human interpretations and **must NEVER be represented or admitted as evidence**.
   - Direct empirical evidence is strictly referenced via `case_evidence_references` pointing to Phase 3 authoritative records with immutable provenance IDs.

3. **Cross-Case Recurrence Semantics**:
   - When an entity (e.g. peer IP or Bitcoin address) is referenced in multiple investigations, the platform flags recurrence (e.g. *"Referenced in 2 investigations"*).
   - The system displays a mandatory forensic disclaimer:
     > *"Cross-case recurrence indicates investigative co-occurrence across case files. It does NOT imply criminal association, ownership, identity, or guilt."*

4. **Analytical Finding Snapshots**:
   - When attaching Phase 9 findings to a case, the platform captures a **frozen snapshot** of the priority score (0.00–100.00), confidence band, methodology version, summary, and signal references at attachment time.
   - Snapshots are never dynamically recomputed or overwritten when future scoring runs occur.

5. **Strict Ground-Truth Firewall**:
   - Phase 11 operational code has zero dependency on synthetic scenarios or ground-truth files. Operational workflows exclusively handle empirical and analytical artifacts.

---

## 3. Database Schema (Migration 008)

All tables use `UUID` or `BigInteger` primary keys, foreign keys with safe cascading confined exclusively to case-owned children, and explicit indices for bounded querying.

```
investigation_cases (1)
  ├── case_entity_references (N)   [FK: investigation_cases.id ON DELETE CASCADE]
  ├── case_finding_references (N)  [FK: investigation_cases.id ON DELETE CASCADE]
  ├── case_evidence_references (N) [FK: investigation_cases.id ON DELETE CASCADE]
  ├── case_notes (N)               [FK: investigation_cases.id ON DELETE CASCADE]
  ├── case_actions (N)             [FK: investigation_cases.id ON DELETE CASCADE]
  └── case_activity_events (N)     [FK: investigation_cases.id ON DELETE CASCADE]
```

### Table Definitions:

1. **`investigation_cases`**:
   - `id`: UUID (Primary Key)
   - `case_number`: VARCHAR(50) (Unique, formatted sequentially as `CASE-YYYY-XXXX`)
   - `title`: VARCHAR(255) (Case headline)
   - `description`: TEXT (Scope and objectives)
   - `status`: VARCHAR(30) (`ACTIVE`, `ARCHIVED`, `CLOSED`)
   - `priority`: VARCHAR(20) (`LOW`, `MEDIUM`, `HIGH`, `URGENT` - Workflow urgency)
   - `lead_investigator`: VARCHAR(100) (Assignee)
   - `tags`: JSONB (Categorical tags)
   - `created_at`, `updated_at`, `closed_at`: TIMESTAMPTZ

2. **`case_entity_references`**:
   - `id`: UUID
   - `case_id`: UUID (FK)
   - `entity_type`: VARCHAR(50) (`IP`, `TRANSACTION`, `ADDRESS`)
   - `entity_id`: VARCHAR(128)
   - `reference_role`: VARCHAR(50) (`PRIMARY`, `SUPPORTING`, `CONTEXT`, `FOLLOW_UP`)
   - `investigator_note`: TEXT
   - `added_at`: TIMESTAMPTZ, `added_by`: VARCHAR(100)
   - Constraint: Unique `(case_id, entity_type, entity_id)`

3. **`case_finding_references`**:
   - `id`: UUID
   - `case_id`: UUID (FK)
   - `finding_type`: VARCHAR(50) (`PRIORITY_EVALUATION`, `ML_ANOMALY`, `TEMPORAL_FINDING`, `CORRELATION`)
   - `source_id`: VARCHAR(128)
   - `entity_type`: VARCHAR(50), `entity_id`: VARCHAR(128)
   - `investigative_priority`: FLOAT (Frozen Phase 9 score, 0–100)
   - `confidence_band`: VARCHAR(30)
   - `methodology_version`: VARCHAR(30)
   - `finding_summary`: TEXT
   - `evidence_references`: JSONB (Signal context)
   - `added_at`: TIMESTAMPTZ

4. **`case_evidence_references`**:
   - `id`: UUID
   - `case_id`: UUID (FK)
   - `evidence_class`: VARCHAR(50) (`OBSERVED`, `DERIVED`, `INFERRED`)
   - `evidence_source`: VARCHAR(50) (`BLOCKCHAIN_TX`, `NETWORK_OBSERVATION`, `UNIFIED_OBSERVATION`, `CORRELATION`)
   - `source_record_id`: VARCHAR(128)
   - `description`: TEXT
   - `provenance_ids`: JSONB (Array of integers linking back to `record_provenance`)
   - `added_at`: TIMESTAMPTZ

5. **`case_notes`**:
   - `id`: UUID
   - `case_id`: UUID (FK)
   - `author`: VARCHAR(100)
   - `note_type`: VARCHAR(50) (`OBSERVATION`, `HYPOTHESIS`, `LEAD`, `PROCEDURAL`)
   - `text`: TEXT
   - `linked_entity_type`, `linked_entity_id`: Optional entity context
   - `created_at`, `updated_at`: TIMESTAMPTZ

6. **`case_actions`**:
   - `id`: UUID
   - `case_id`: UUID (FK)
   - `title`: VARCHAR(255)
   - `description`: TEXT
   - `status`: VARCHAR(30) (`TODO`, `IN_PROGRESS`, `BLOCKED`, `DONE`, `DISMISSED`)
   - `priority`: VARCHAR(20) (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`)
   - `assigned_to`: VARCHAR(100)
   - `created_at`, `completed_at`: TIMESTAMPTZ

7. **`case_activity_events`**:
   - `id`: BIGINT (Autoincrement Primary Key)
   - `case_id`: UUID (FK)
   - `event_type`: VARCHAR(50) (`CASE_CREATED`, `STATUS_CHANGED`, `ENTITY_LINKED`, `FINDING_ATTACHED`, `EVIDENCE_REFERENCED`, `NOTE_ADDED`, `ACTION_CREATED`, `ACTION_COMPLETED`)
   - `actor`: VARCHAR(100)
   - `summary`: TEXT
   - `event_metadata`: JSONB
   - `created_at`: TIMESTAMPTZ

---

## 4. API Specification (`/api/v1/cases`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/cases` | List cases with bounded pagination, status, priority, and text search |
| `POST` | `/api/v1/cases` | Open a new case (generates sequential `CASE-YYYY-XXXX`) |
| `GET` | `/api/v1/cases/{id}` | Get full case dossier (entities, findings, evidence, notes, actions, timeline) |
| `PATCH` | `/api/v1/cases/{id}` | Update case metadata, status, or workflow urgency |
| `DELETE` | `/api/v1/cases/{id}` | Delete or archive case (cascade limited to case children only) |
| `POST` | `/api/v1/cases/{id}/entities` | Link entity reference (validates entity type & avoids duplicate linking) |
| `DELETE` | `/api/v1/cases/{id}/entities/{ref_id}` | Remove entity reference from case |
| `POST` | `/api/v1/cases/{id}/findings` | Attach frozen Phase 9 finding snapshot |
| `POST` | `/api/v1/cases/{id}/evidence` | Reference Phase 3 authoritative evidence record |
| `GET` | `/api/v1/cases/{id}/notes` | List investigator notes and working hypotheses |
| `POST` | `/api/v1/cases/{id}/notes` | Add investigator note or hypothesis |
| `PATCH` | `/api/v1/cases/{id}/notes/{note_id}` | Edit note text or type |
| `DELETE` | `/api/v1/cases/{id}/notes/{note_id}` | Delete note |
| `POST` | `/api/v1/cases/{id}/actions` | Create follow-up action task |
| `PATCH` | `/api/v1/cases/{id}/actions/{act_id}` | Update action status, priority, or assignee |
| `DELETE` | `/api/v1/cases/{id}/actions/{act_id}` | Delete action |
| `GET` | `/api/v1/cases/{id}/timeline` | Retrieve chronological audit events |
| `GET` | `/api/v1/cases/cross-case/recurring` | List recurring entities detected across $\ge N$ cases |
| `GET` | `/api/v1/cases/cross-case/entities/{type}/{id}` | List all cases referencing a specific entity |

---

## 5. Frontend Visual Experience & Phase 10 Graph Integration

1. **Case Dashboard (`CaseDashboard.tsx`)**:
   - Metrics HUD: Total Cases, Active Inquiries, Urgent Triage, Recurring Entities.
   - Status & Urgency filtering and search bar.
   - Recurring Entities drawer with cross-case co-occurrence summary.
   - Interactive case cards showing entity, finding, and task counts.

2. **Case Detail Workspace (`CaseDetailWorkspace.tsx`)**:
   - Multi-tab investigative console:
     - **Overview**: Objectives, timeline telemetry, quick metrics, status transitions.
     - **Linked Entities**: Entities table with roles, recurrence badges, and **"Inspect in Graph"** deep-link.
     - **Findings Snapshots**: Frozen Phase 9 priority score, confidence classification, and methodology.
     - **Referenced Evidence**: Phase 3 evidence records with class badges and provenance IDs.
     - **Notes & Hypotheses**: Strict separation banner, hypothesis tags, and investigator authoring.
     - **Action Tracker**: Action items with status toggles, assignees, and completion timestamps.
     - **Audit Timeline**: Chronological event stream with explicit workflow audit timestamp labels.

3. **Phase 10 Investigation Graph Bi-Directional Integration**:
   - **From Case Entity $\to$ Graph**: Clicking *"Inspect in Graph"* loads the entity directly into the Phase 10 Graph Workspace, centers the camera, and spotlights its neighborhood.
   - **From Graph $\to$ Case Dossier**: Selecting any node in the graph opens the Context Intelligence Panel with an *"Attach to Investigation Case"* button, opening `AttachToCaseModal` to link the entity and snapshot its Phase 9 priority evaluation.

---

## 6. Authoritative Roadmap & Architectural Boundaries

### Phase 11 Implemented Scope:
- Persistent investigator case workspaces and dossiers
- Entity reference linkage with approved vocabulary (`PRIMARY`, `SUPPORTING`, `CONTEXT`, `FOLLOW_UP`)
- Phase 9 frozen analytical finding snapshots
- Phase 3 authoritative evidence references with chain-of-custody provenance IDs
- Investigator notes and hypotheses strictly isolated from evidence
- Structured follow-up action tracking
- Chronological workflow audit timeline
- Basic cross-case recurrence detection ($N \ge 2$) with mandatory non-guilt disclaimers
- Bi-directional integration with Phase 10 Investigation Graph

### Phase 12 Boundary (End-to-End Integration + Scientific Validation):
- Complete end-to-end integration across all pipeline stages
- Full pipeline validation from raw data to case workspaces
- Synthetic benchmark evaluation against known forensic scenarios
- Sensitivity, performance, and boundary validation
- Scientific validation and statistical sanity checks
- Consistency checks across: Ingestion $\to$ Correlation $\to$ Graph $\to$ Temporal $\to$ Features $\to$ ML $\to$ Intelligence $\to$ Cases

### Phase 13 Boundary (Offline Deployment + Final Hardening):
- Offline and air-gapped Linux deployment validation
- Security and permission hardening
- Performance and query hardening
- Distribution packaging
- Final forensic documentation and user guides
- SIH competition demo readiness
- Final production verification

*(Note: Future reporting/export/cryptographic signing/RBAC capabilities represent potential future extensions outside the core Phase 11–13 platform pipeline).*
