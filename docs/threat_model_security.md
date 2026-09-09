# Threat Model & Security Posture Specification

**Project**: SIH 26146 — NTRO: AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic  
**System**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Target Release**: Release v1.0.0 (Phase 13 Hardened Production Release)

---

## 1. Threat Model & Environmental Assumptions

### Environmental Security Baseline
1. **Physical Air-Gap**: The host machine is physically or logically isolated from the public internet. No external interfaces route packets to public WAN subnets.
2. **Untrusted Data Ingress**: Evidence files (`.csv`, `.json`, `.xml`) originate from untrusted external telemetry capture devices and may contain corrupt rows, malformed encoding, injection payloads, or schema anomalies.
3. **Auditable Investigation Environment**: Multiple forensic analysts may access the workspace concurrently over a trusted local LAN or directly on a local forensic console.

---

## 2. STRIDE Threat Analysis & Defensive Mitigations

| Threat Category | Potential Attack Vector | Platform Defensive Mitigation |
|---|---|---|
| **Spoofing** | Forged raw telemetry injected to frame legitimate addresses | Cryptographic SHA-256 fingerprinting on raw files; immutable `RecordProvenanceModel` storing source file hash, row offset, and ingestion timestamp. |
| **Tampering** | Modification of evidence or priority scores in PostgreSQL | Append-only analytical semantics; unique constraints on priority runs; write permissions restricted; checksummed PostgreSQL database backups with SHA-256 manifests. |
| **Repudiation** | Investigator denying actions or modifying case notes without audit | Case audit logs (`investigation_case_actions`) tracking investigator ID, action type, previous state, new state, and timestamps. |
| **Information Disclosure** | Leakage of sensitive investigative leads over insecure channels | Strict air-gap enforcement; optional TLSv1.3 encryption on port 8443; PostgreSQL port closed to external interfaces; log sanitization of credentials. |
| **Denial of Service** | Gigabyte-scale CSV uploads crashing backend or depleting memory | Nginx `client_max_body_size 100M`; generator-based chunk ingestion; container CPU and memory quotas (Docker deploy limits); bounded graph query depth ($\le 2$ hops). |
| **Elevation of Privilege** | Container breakout or root takeover of host system | Containers execute as unprivileged users (`appuser` UID 10001, `nginx` UID 101); read-only frontend root filesystem; minimized Linux capabilities. |

---

## 3. Cryptographic Custody & Forensic Guarantees

### Immutability Invariants
- **Phase 3 Authoritative Evidence**: Raw blockchain transactions and network observations are never overwritten or deleted during normal operations. Duplicate ingestion attempts update provenance records or are safely flagged as duplicates without altering original data.
- **Quarantine Isolation**: Malformed, schema-violating, or structurally corrupt records are moved into `quarantined_records` with error diagnostics, ensuring that clean data is never tainted by unverified inputs.
- **Deterministic Prioritization**: Priority scores are computed strictly through deterministic formulas from stored signals and versioned parameters. Re-running prioritization on identical signals yields bitwise-identical results.

---

## 4. Forensic Non-Attribution Policy

The platform enforces strict terminology and methodological safeguards to prevent false investigative conclusions:
1. **No Real-World Identity Association**: The system processes pseudonymous Bitcoin addresses, transaction IDs, and IP addresses. It never automatically maps an IP or address to an individual, physical organization, or passport identity.
2. **Correlation $\neq$ Transaction Origin**: A network peer relaying a Bitcoin transaction over P2P gossip protocol is an intermediary router, not proven to be the transaction creator or sender.
3. **Anomaly $\neq$ Illegality**: High velocity, coin mixing, or burst behavior may occur during exchange batching, consolidation, or automated merchant processing. All priority scores are explicitly labeled as operational triage suggestions.
