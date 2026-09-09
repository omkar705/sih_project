# Platform Operations & Deployment Manual

**Project**: SIH 26146 — NTRO: AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic  
**System**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**Target Release**: Release v1.0.0  
**Target Environment**: Linux x86_64 (Ubuntu 22.04/24.04 LTS, Debian 12, RHEL 9)

---

## 1. System Requirements

### Hardware Specifications
- **Architecture**: x86_64 / amd64
- **Processor**: 4 physical CPU cores minimum (8 cores recommended for large evaluation runs)
- **Memory (RAM)**: 8 GB minimum (16 GB recommended)
- **Disk Space**: 20 GB free disk space on SSD/NVMe (for container images, PostgreSQL database, and evidence files)

### Software Prerequisites
- **Operating System**: Linux kernel $\ge 5.15$
- **Container Runtime**: Docker Engine $\ge 24.0$
- **Orchestration**: Docker Compose v2.20+
- **OpenSSL**: Version 1.1.1 or 3.0+ (for local certificate generation)
- **Core Utilities**: `bash`, `tar`, `gzip`, `sha256sum`, `curl`

---

## 2. Air-Gapped Installation Procedure

The platform is designed to install and operate strictly without internet connectivity.

### Step 1: Transfer Release Bundle
Transfer the release archive to the target air-gapped workstation:
```bash
scp sih-platform-v1.0.0-linux-x86_64.tar.gz user@airgap-host:/opt/
```

### Step 2: Extract Archive
```bash
cd /opt
tar -xzf sih-platform-v1.0.0-linux-x86_64.tar.gz
cd sih-platform-v1.0.0
```

### Step 3: Verify Cryptographic Checksums
```bash
sha256sum -c SHA256SUMS
```
Ensure all files report `OK`.

### Step 4: Execute Automated Installation
Run the single-step installation script:
```bash
chmod +x scripts/*.sh
./scripts/install-offline.sh
```

To enable the optional hardened TLS profile on port 8443:
```bash
./scripts/install-offline.sh --tls
```

The installer will:
1. Load pre-built Docker images (`postgres:16-alpine`, `sih-backend:1.0.0`, `sih-frontend:1.0.0`).
2. Generate a secure `.env` file with cryptographically random secrets (`openssl rand -hex 32`).
3. Set appropriate permissions (`chmod 600 .env`, `chmod -R 775 data`).
4. Start the production containers via Docker Compose.
5. Execute pre-flight diagnostics and verify PostgreSQL migration alignment.
6. Run an automated synthetic smoke test and emit `installation_verification_report.json`.

---

## 3. Routine Operations

### Starting the Platform
```bash
./scripts/start-production.sh
# Or with TLS enabled:
./scripts/start-production.sh --tls
```

### Stopping the Platform
```bash
./scripts/stop-production.sh
```
*Note: Persistent database storage (`sih_prod_pgdata`) is preserved across restarts.*

### Verifying System Health
```bash
./scripts/verify-installation.sh
```
To run an end-to-end synthetic test during verification:
```bash
./scripts/verify-installation.sh --smoke
```

### Accessing Platform Consoles
- **Standard HTTP Web Console**: `http://localhost:3001`
- **Hardened TLS Web Console**: `https://localhost:8443`
- **Backend Health Diagnostics**: `http://localhost:3001/api/v1/health`

---

## 4. Backup & Disaster Recovery

### Creating a Database Backup
Execute the automated backup utility:
```bash
./scripts/backup-db.sh
```
This produces a timestamped, gzip-compressed SQL dump in `backups/`:
```text
backups/sih_db_backup_20260910_030000Z.sql.gz
backups/sih_db_backup_20260910_030000Z.sql.gz.sha256
```

### Restoring from a Backup
```bash
./scripts/restore-db.sh backups/sih_db_backup_YYYYMMDD_HHMMSSZ.sql.gz
```
The restore script:
1. Verifies the SHA-256 checksum of the backup archive.
2. Streams the decompressed dump into PostgreSQL via `psql`.
3. Validates that the Alembic migration head matches `008_phase11_case_workspace_schema`.

---

## 5. Security & Network Hardening

### Network Isolation
In production mode (`docker-compose.prod.yml`):
- PostgreSQL port 5432 is **not published** to host network interfaces. It communicates strictly within the internal Docker bridge network `sih_prod_network`.
- Backend port 8001 is kept internal to the Docker network and accessed only via the Nginx reverse proxy.
- Frontend port 3001 is the sole HTTP ingress port.

### TLS Certificate Management & Private Key Protection
- The release package **never** contains pre-generated private keys (`*.key`).
- Local CA and server certificates are generated on demand on the deployment machine:
```bash
./scripts/generate-certs.sh <hostname> <ip_address>
# Example:
./scripts/generate-certs.sh forensics-workstation 192.168.1.100
```
- **Validity & Rotation**: Certificates are generated with a documented operational validity period of 365 days (1 year). Re-running `generate-certs.sh` rotates certificates locally without service interruption.
- Root CA certificate (`certs/ca.crt`) can be installed into client operating system or browser trust stores.

### GeoIP Subsystem Semantics
The platform enforces a strict distinction between geographic enrichment modes:
1. **Offline MMDB Geographic Enrichment**:
   - Enabled when the operator provides `GeoLite2-City.mmdb` in `data/reference/`.
   - Resolves city names and geographic coordinates offline with zero network lookups.
   - Status reported in health diagnostics as `mmdb_enrichment_available: true`.
2. **Embedded ISO Country Normalization Registry**:
   - Active at all times in Phase 2 ingestion (`app/ingestion/normalizers/geo.py`).
   - Validates uppercase 2-letter ISO 3166-1 alpha-2 country codes against an embedded offline lookup table.
   - Does **not** provide city or ASN enrichment.

### Performance & Memory Observation
- Memory consumption is measured dynamically for the specified benchmark workload via `scripts/benchmark-performance.py`.
- Unmeasured or theoretical memory guarantees are avoided; actual resident memory usage and throughput are recorded in benchmark reports.

---

## 6. Storage & Directory Layout

- `data/raw/`: Drop directory for incoming evidence files (`.csv`, `.json`, `.xml`).
- `data/processed/`: Standardized, normalized canonical records.
- `data/generated/`: Synthetic dataset generation outputs.
- `data/models/`: Serialized scikit-learn anomaly detection models (`.joblib`).
- `data/reference/`: Offline reference files (e.g., `GeoLite2-City.mmdb`).
- `data/evaluation/manifests/`: JSON execution manifests for every 8-stage pipeline run.
- `data/evaluation/reports/`: Scientific validation and benchmark reports.

---

## 7. Troubleshooting & Diagnostics

| Symptom | Probable Cause | Corrective Action |
|---|---|---|
| `./scripts/verify-installation.sh` reports `Backend container not running` | Docker engine not started or container failed to bootstrap | Run `docker compose -f docker-compose.prod.yml logs backend` to inspect startup errors |
| `/api/v1/health` reports status `degraded` with migration error | Database uninitialized or migration not applied | Run `docker exec sih-prod-backend alembic current` to verify migration state |
| Evidence upload fails with HTTP 413 | Evidence file exceeds 100MB | Adjust `client_max_body_size` in `frontend/nginx.conf` or split evidence batch |
| Browser shows untrusted certificate warning on port 8443 | Self-signed private CA certificate not in browser trust store | Import `certs/ca.crt` into browser Authorities store or use standard HTTP on port 3001 |
| Container logs show permission denied writing to `data/` | Host UID differs from container `appuser` (UID 10001) | Run `chmod -R 775 data/` on host |
