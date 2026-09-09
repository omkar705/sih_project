# Phase 10 — Advanced / WOW Investigation Graph Documentation

**Project**: SIH 26146 — NTRO  
**Platform**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Component**: Phase 10 Advanced Investigation Graph & Visual Intelligence Workspace  
**Status**: Implemented & Tested (Ready for Review)

---

## 1. Core Product & Forensic Principles

The Investigation Graph is the central visual centerpiece and hero feature of the platform. It provides human investigators with an interactive, evidence-grounded visual workspace to explore transaction haystacks without replacing investigator judgment.

### Non-Negotiable Forensic Axioms
1. **"Graph proximity is not identity attribution."**  
   Co-occurrence or topological adjacency in the evidence graph does not establish that two addresses or IP addresses belong to the same entity, person, or organization.
2. **"Network observation is not proof of transaction origin."**  
   Observing a transaction broadcast from an IP address indicates network-layer relay or propagation telemetry. It does not establish that the IP originated, controlled, or authorized the Bitcoin transaction.
3. **"Investigative priority is not probability of guilt."**  
   Investigative priority scores and bands rank entities for triage attention based on multi-signal evidence fusion. They do not represent legal culpability or crime probability.
4. **"ML anomaly is an analytical signal, not a criminal determination."**  
   Unsupervised Isolation Forest anomaly scores identify statistical outliers in behavioral feature space. They are analytical leads requiring human corroboration.
5. **"Evidence-Centric Ontology."**  
   Nodes strictly represent observed or derived forensic entities: `IP`, `TRANSACTION`, and `ADDRESS`. The platform strictly prohibits artificial "suspect", "criminal", or "owner" entity nodes.

---

## 2. Visual & Interaction Architecture

### Visual Language
- **IP Address Nodes**:
  - Shape: Rounded rectangle (`round-rectangle`).
  - Base Palette: `#0284c7` (Sky) with `#38bdf8` accent border.
  - Labeling: Compact IP address with country code badge (e.g., `192.0.2.1 [US]`).
  - Tooltip: Country, ASN, observed transaction co-occurrences, priority band, anomaly flag.
- **Transaction Nodes**:
  - Shape: Diamond (`diamond`).
  - Base Palette: `#d97706` (Amber) with `#fbbf24` accent border.
  - Labeling: Compact TXID prefix (e.g., `TX:11111111...`).
  - Tooltip: Block timestamp, total inputs, total outputs, satoshis, transaction fee.
- **Bitcoin Address Nodes**:
  - Shape: Ellipse (`ellipse`).
  - Base Palette: `#059669` (Emerald) with `#34d399` accent border.
  - Labeling: Compact address prefix (e.g., `ADDR:1Address...`).
  - Tooltip: Script type, transaction count, first seen, last seen.

### Priority Halos & Indicators
- **CRITICAL Priority**: `#f43f5e` (Rose-500) thick border / halo.
- **HIGH Priority**: `#f59e0b` (Amber-500) medium border / halo.
- **MEDIUM Priority**: `#0284c7` (Sky-600) defined border.
- **LOW Priority**: `#64748b` (Slate-500) standard border.

### Edge Semantics & Epistemic Distinctions
- **OBSERVED Relationships**:
  - Direct telemetry: `NETWORK_OBSERVED_TRANSACTION`, `UNIFIED_OBSERVED_TRANSACTION`, `SPENDS_OUTPUT`, `CREATES_OUTPUT`, `NETWORK_UNIFIED_MATCH`.
  - Visuals: Solid line, directional arrow, high contrast.
- **DERIVED Relationships**:
  - Analytical correlations: `NETWORK_DERIVED_ADDRESS`, multi-hop co-occurrences.
  - Visuals: Dashed line (`line-style: dashed`), subtle styling.

---

## 3. Interaction Mechanics

1. **Hover Spotlight**:
   - Hovering over any node highlights the node, its direct 1st-order neighbors, and connecting edges at 100% opacity.
   - All unrelated nodes and edges are dimmed to 15% opacity, creating an instant spotlight effect while preserving global investigation context.
   - Displays a floating HUD tooltip with concise metadata.
2. **Left Click Node Selection**:
   - Focuses and locks the neighborhood spotlight.
   - Opens the Right Context Intelligence Panel displaying priority score (0.00 to 100.00 scale), "Why Flagged" forensic explanation, contributing signals, uncertainty statement, and deterministic next actions.
3. **Left Click Edge Selection**:
   - Highlights the relationship.
   - Opens the Edge Evidence Panel displaying source, target, relationship semantics, timestamps, TXID, correlation ID, and forensic disclaimers.
4. **Double Click Dynamic Expansion**:
   - Triggers incremental 1-hop or 2-hop graph expansion from the backend.
   - Smoothly merges newly discovered entities and relationships without destroying existing graph positions or restarting layout from scratch.
   - Deduplicates elements by canonical ID.
5. **Focus Mode**:
   - Temporarily isolates the selected entity and its immediate neighborhood, filtering out the remaining graph to simplify analysis in dense clusters. Includes a one-click "Exit Focus" control.
6. **Bounded Path Investigation**:
   - Allows investigators to select a Start Entity and Target Entity.
   - Invokes backend bounded BFS search (`GET /api/v1/investigations/paths`) up to 6 hops.
   - Renders hop-by-hop relationships and highlights the path with glowing amber edges and auto-pan.
7. **Temporal Timeline & Playback**:
   - Bottom timeline slider spans the real investigation time range.
   - Playback controls (Play, Pause, Step Forward, Step Backward, 1x/2x/5x speed, Reset).
   - Dynamically filters relationships and highlights temporal findings (bursts, high velocity, coordinated activity).
8. **Visual Investigation Modes**:
   - `Topology`: Standard layout.
   - `Priority`: Emphasizes High/Critical priority entities.
   - `ML Anomaly`: Emphasizes entities with active Isolation Forest anomaly signals.
   - `Temporal`: Emphasizes time-dependent relationships.
   - `Evidence`: Contrasts direct `OBSERVED` vs analytical `DERIVED` relationships.

---

## 4. Performance & Bounded Graph Strategy

- **Bounded Initial Load**: Never renders an unbounded graph. Loads the root target neighborhood (1-hop) and expands on demand.
- **Incremental Expansion**: Double-click requests bounded hops (capped at 1-2 hops per request), preventing browser memory exhaustion.
- **Instance Lifecycle**: Cytoscape instances are properly destroyed (`cy.destroy()`) on component unmount, preventing memory leaks.
- **Force-Directed Layout**: Cytoscape built-in `cose` layout runs with animated stabilization and bounded node repulsion.

---

## 5. Offline-First Security & Audit

- **Zero External Network Dependencies**:
  - No external fonts (uses system UI monospace and sans-serif stacks).
  - No CDN scripts (Cytoscape.js and Lucide-React bundled locally via Vite).
  - No remote map tiles, external analytics, or online geolocation services.
- **Audit Verification**: Passed AST and regex audit confirming zero external URL references in application logic.

---

## 6. Explicit Phase 11 Boundary

The following capabilities are strictly reserved for Phase 11 and are NOT present in Phase 10:
- Case persistence and workspaces database.
- Investigator note-taking database.
- Institutional memory.
- Cross-case link analysis.
- Federated investigation data sharing.
