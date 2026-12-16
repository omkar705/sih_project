#!/usr/bin/env bash
# ==============================================================================
# Automated PostgreSQL Database Restore Script
# Bitcoin Investigative Intelligence Platform | Release v1.0.0
# ==============================================================================
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <path_to_backup_file.sql.gz> [db_container_name]"
    exit 1
fi

BACKUP_FILE="$1"
DB_CONTAINER="${2:-btc-intel-postgres}"

if docker ps --format '{{.Names}}' | grep -q "btc-intel-prod-postgres"; then
    DB_CONTAINER="btc-intel-prod-postgres"
fi

if [[ ! -f "${BACKUP_FILE}" ]]; then
    echo "[-] Error: Backup file not found: ${BACKUP_FILE}"
    exit 1
fi

echo "=================================================================="
echo "Starting Integrity-Verifiable PostgreSQL Database Restore"
echo "Target Container: ${DB_CONTAINER}"
echo "Backup File:      ${BACKUP_FILE}"
echo "=================================================================="

# Verify checksum if .sha256 file is present
CHECKSUM_FILE="${BACKUP_FILE}.sha256"
if [[ -f "${CHECKSUM_FILE}" ]]; then
    echo "[1/3] Verifying SHA-256 backup checksum..."
    sha256sum -c "${CHECKSUM_FILE}"
else
    echo "[!] Warning: No checksum file found at ${CHECKSUM_FILE}. Skipping checksum verification."
fi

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

echo "[2/3] Restoring database '${DB_NAME}' from compressed dump..."
gunzip -c "${BACKUP_FILE}" | docker exec -i -e PGPASSWORD="${POSTGRES_PASSWORD:-btc_intel_dev_password_2026}" \
    "${DB_CONTAINER}" psql -U "${DB_USER}" -d "${DB_NAME}"

echo "[3/3] Verifying schema migration head..."
docker exec "${DB_CONTAINER}" psql -U "${DB_USER}" -d "${DB_NAME}" -c "SELECT version_num FROM alembic_version;"

echo "=================================================================="
echo "Database restored successfully."
echo "=================================================================="
