#!/usr/bin/env bash
# ==============================================================================
# Automated PostgreSQL Database Backup Script
# Bitcoin Investigative Intelligence Platform | Release v1.0.0
# ==============================================================================
set -euo pipefail

BACKUP_DIR="backups"
TIMESTAMP=$(date -u +"%Y%m%d_%H%M%SZ")
BACKUP_FILE="${BACKUP_DIR}/btc_intel_db_backup_${TIMESTAMP}.sql.gz"
CONTAINER_NAME="${1:-btc-intel-backend}"
DB_CONTAINER="${2:-btc-intel-postgres}"

# Check for production container naming
if docker ps --format '{{.Names}}' | grep -q "btc-intel-prod-postgres"; then
    DB_CONTAINER="btc-intel-prod-postgres"
fi

mkdir -p "${BACKUP_DIR}"

echo "=================================================================="
echo "Starting Integrity-Verifiable PostgreSQL Database Backup"
echo "Timestamp: ${TIMESTAMP}"
echo "Container: ${DB_CONTAINER}"
echo "=================================================================="

# Source environment variables if .env exists
if [[ -f ".env" ]]; then
    ENV_USER=$(grep -E '^POSTGRES_USER=' .env | head -1 | cut -d'=' -f2- | tr -d '"' | tr -d "'" || true)
    ENV_PASS=$(grep -E '^POSTGRES_PASSWORD=' .env | head -1 | cut -d'=' -f2- | tr -d '"' | tr -d "'" || true)
    ENV_DB=$(grep -E '^POSTGRES_DB=' .env | head -1 | cut -d'=' -f2- | tr -d '"' | tr -d "'" || true)
    [[ -n "${ENV_USER}" ]] && POSTGRES_USER="${ENV_USER}"
    [[ -n "${ENV_PASS}" ]] && POSTGRES_PASSWORD="${ENV_PASS}"
    [[ -n "${ENV_DB}" ]] && POSTGRES_DB="${ENV_DB}"
fi

DB_USER="${POSTGRES_USER:-btc_intel_user}"
DB_NAME="${POSTGRES_DB:-btc_intel_db}"

# Execute pg_dump inside container and pipe to gzip
echo "[1/2] Dumping database '${DB_NAME}'..."
docker exec -e PGPASSWORD="${POSTGRES_PASSWORD:-btc_intel_dev_password_2026}" \
    "${DB_CONTAINER}" pg_dump -U "${DB_USER}" -d "${DB_NAME}" --clean --if-exists | gzip -9 > "${BACKUP_FILE}"

# Generate SHA-256 checksum
echo "[2/2] Generating cryptographic checksum..."
sha256sum "${BACKUP_FILE}" > "${BACKUP_FILE}.sha256"

BACKUP_SIZE=$(du -h "${BACKUP_FILE}" | cut -f1)
echo "=================================================================="
echo "Backup completed successfully:"
echo "  - File:     ${BACKUP_FILE} (${BACKUP_SIZE})"
echo "  - Checksum: ${BACKUP_FILE}.sha256"
echo "=================================================================="
