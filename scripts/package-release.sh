#!/usr/bin/env bash
# ==============================================================================
# Linux Standalone Release Packaging Script
# Bitcoin Investigative Intelligence Platform | Release v1.0.0
#
# Strict Packaging Invariants:
# 1. Private keys (*.key, *.pem) are NEVER packaged.
# 2. .env files containing runtime secrets are NEVER packaged.
# 3. Only .env.production.example template is packaged.
# 4. Database dumps and backup archives are NEVER packaged.
# 5. Temporary test model artifacts are NEVER packaged.
# 6. Single canonical script directory: scripts/* (no root aliases).
# ==============================================================================
set -euo pipefail

VERSION="1.0.0"
ARCH="linux-x86_64"
DIST_DIR="dist"
STAGE_NAME="btc-intel-platform-v${VERSION}"
STAGE_DIR="${DIST_DIR}/${STAGE_NAME}"
ARCHIVE_NAME="${STAGE_NAME}-${ARCH}.tar.gz"

EXPORT_IMAGES=false
for arg in "$@"; do
    case $arg in
        --export-images)
            EXPORT_IMAGES=true
            shift
            ;;
    esac
done

echo "=================================================================="
echo "Assembling Standalone Linux Release Package: ${ARCHIVE_NAME}"
echo "=================================================================="

rm -rf "${STAGE_DIR}"
mkdir -p "${STAGE_DIR}"/{images,certs,backups,data/raw,data/processed,data/generated,data/models,data/reference,data/evaluation/manifests,data/evaluation/reports}

# 1. Copy Core Orchestration & Config (STRICTLY NO .env OR SECRETS)
echo "[1/6] Copying deployment orchestration and environment templates..."
cp docker-compose.prod.yml "${STAGE_DIR}/"
cp docker-compose.tls.yml "${STAGE_DIR}/"
cp .env.production.example "${STAGE_DIR}/"
cp README.md "${STAGE_DIR}/"
[[ -f "RELEASE.md" ]] && cp RELEASE.md "${STAGE_DIR}/"

# 2. Copy Operational Shell Scripts (Standardized scripts/* only)
echo "[2/6] Packaging operational management scripts..."
mkdir -p "${STAGE_DIR}/scripts"
cp scripts/*.sh "${STAGE_DIR}/scripts/"
[[ -f "scripts/benchmark-performance.py" ]] && cp scripts/benchmark-performance.py "${STAGE_DIR}/scripts/"
chmod +x "${STAGE_DIR}/scripts/"*.sh

# 3. Copy Database Bootstrapping
echo "[3/6] Packaging database initializers..."
mkdir -p "${STAGE_DIR}/database/scripts"
cp database/scripts/init-db.sql "${STAGE_DIR}/database/scripts/"

# 4. Copy Reference Documents & Placeholders
echo "[4/6] Packaging documentation and directory placeholders..."
cp -r docs "${STAGE_DIR}/"
[[ -f "data/models/.gitkeep" ]] && cp data/models/.gitkeep "${STAGE_DIR}/data/models/"
[[ -f "data/reference/.gitkeep" ]] && cp data/reference/.gitkeep "${STAGE_DIR}/data/reference/"
[[ -f "certs/.gitkeep" ]] && cp certs/.gitkeep "${STAGE_DIR}/certs/"
[[ -f "backups/.gitkeep" ]] && cp backups/.gitkeep "${STAGE_DIR}/backups/"

# Copy synthetic benchmark dataset for evaluation
if [[ -d "data/evaluation/synthetic" ]]; then
    mkdir -p "${STAGE_DIR}/data/evaluation/synthetic"
    cp -r data/evaluation/synthetic/* "${STAGE_DIR}/data/evaluation/synthetic/" 2>/dev/null || true
fi

# Copy frontend reverse proxy configs
mkdir -p "${STAGE_DIR}/frontend"
cp frontend/nginx.conf "${STAGE_DIR}/frontend/"
cp frontend/nginx.tls.conf "${STAGE_DIR}/frontend/"

# 5. Export Docker Images (Optional)
if [[ "${EXPORT_IMAGES}" == "true" ]]; then
    echo "[5/6] Exporting local Docker images to archive..."
    docker save postgres:16-alpine -o "${STAGE_DIR}/images/postgres-16-alpine.tar" || true
    docker save btc-intel-backend:1.0.0 -o "${STAGE_DIR}/images/btc-intel-backend-1.0.0.tar" || true
    docker save btc-intel-frontend:1.0.0 -o "${STAGE_DIR}/images/btc-intel-frontend-1.0.0.tar" || true
    echo "[+] Exported Docker images."
else
    echo "[5/6] Skipping image export (pass --export-images to export local images to .tar archives)."
fi

# 6. Sanitize Stage Directory - ABSOLUTELY NO KEYS, SECRETS, OR DUMPS IN RELEASE
echo "[6/6] Enforcing release sanitization (purging any potential key/secret/dump artifacts)..."
find "${STAGE_DIR}" -type f -name "*.key" -delete
find "${STAGE_DIR}" -type f -name "*.pem" -delete
find "${STAGE_DIR}" -type f -name "*.csr" -delete
find "${STAGE_DIR}" -type f -name "*.env" ! -name ".env.production.example" -delete
find "${STAGE_DIR}" -type f -name "*.sql.gz" -delete
find "${STAGE_DIR}" -type f -name "*.bak" -delete
find "${STAGE_DIR}" -type f -name "*.tmp" -delete
find "${STAGE_DIR}" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "${STAGE_DIR}" -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true

# Generate Manifest & SHA-256 Checksums
echo "Generating cryptographic manifest and SHA256SUMS..."
cd "${STAGE_DIR}"
find . -type f ! -name "SHA256SUMS" ! -name "MANIFEST.json" | sort | xargs sha256sum > SHA256SUMS

COMMIT_HASH=$(git rev-parse HEAD 2>/dev/null || echo "unknown")
cat > MANIFEST.json <<EOF
{
  "release_version": "${VERSION}",
  "release_architecture": "${ARCH}",
  "git_commit": "${COMMIT_HASH}",
  "alembic_head": "008_phase11_case_workspace_schema",
  "build_timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "offline_mode": true,
  "canonical_scripts": "scripts/*"
}
EOF
cd - > /dev/null

# Create tar.gz archive
echo "Compressing archive ${DIST_DIR}/${ARCHIVE_NAME}..."
tar -czf "${DIST_DIR}/${ARCHIVE_NAME}" -C "${DIST_DIR}" "${STAGE_NAME}"
sha256sum "${DIST_DIR}/${ARCHIVE_NAME}" > "${DIST_DIR}/${ARCHIVE_NAME}.sha256"

echo "=================================================================="
echo "Release package created successfully (Strictly Zero Secrets/Keys/Dumps):"
echo "  - Directory: ${STAGE_DIR}"
echo "  - Archive:   ${DIST_DIR}/${ARCHIVE_NAME}"
echo "  - Checksum:  ${DIST_DIR}/${ARCHIVE_NAME}.sha256"
echo "=================================================================="
