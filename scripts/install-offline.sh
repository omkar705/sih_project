#!/usr/bin/env bash
# ==============================================================================
# Single-Step Air-Gapped Installation & Bootstrapping Script
# Bitcoin Investigative Intelligence Platform | Release v1.0.0
# ==============================================================================
set -euo pipefail

ENABLE_TLS=false

for arg in "$@"; do
    case $arg in
        --tls)
            ENABLE_TLS=true
            shift
            ;;
    esac
done

echo "=================================================================="
echo "Offline-First Bitcoin Investigative Intelligence Platform"
echo "Starting Air-Gapped Installation (Release v1.0.0)"
echo "=================================================================="

# 1. Verify Checksums if SHA256SUMS is present
if [[ -f "SHA256SUMS" ]]; then
    echo "[1/6] Verifying release package checksums..."
    sha256sum -c SHA256SUMS --quiet || {
        echo "[-] Checksum verification failed! Corrupted release bundle."
        exit 1
    }
    echo "[+] Checksums verified successfully."
else
    echo "[!] Notice: SHA256SUMS not found. Proceeding without bundle integrity check."
fi

# 2. Load Shipped Docker Images
if [[ -d "images" ]] && compgen -G "images/*.tar" > /dev/null; then
    echo "[2/6] Loading pre-built Docker images into local Docker Engine..."
    for img in images/*.tar; do
        echo "  -> Loading ${img}..."
        docker load -i "${img}"
    done
    echo "[+] Docker images loaded."
else
    echo "[!] Notice: images/ directory with .tar archives not found."
    echo "    Assuming Docker images (btc-intel-frontend:1.0.0, btc-intel-backend:1.0.0, postgres:16-alpine) are already present locally."
fi

# 3. Initialize Production Environment Configuration
echo "[3/6] Initializing production environment (.env)..."
if [[ ! -f ".env" ]]; then
    if [[ -f ".env.production.example" ]]; then
        cp .env.production.example .env
        APP_SECRET=$(openssl rand -hex 32)
        PG_PASS=$(openssl rand -hex 16)
        sed -i "s/replace_with_cryptographically_secure_64_character_hex_string/${APP_SECRET}/" .env
        sed -i "s/replace_with_strong_database_password/${PG_PASS}/" .env
        chmod 600 .env
        echo "[+] Generated cryptographically random secrets in .env"
    else
        echo "[-] Error: .env.production.example not found."
        exit 1
    fi
else
    echo "[!] Existing .env found. Preserving current secrets."
fi

# 4. Provision Storage Directories
echo "[4/6] Provisioning data directories and file permissions..."
mkdir -p data/raw data/processed data/generated data/models data/reference data/evaluation/manifests data/evaluation/reports
chmod -R 775 data || true

# 5. Bootstrap Platform Containers
echo "[5/6] Bootstrapping platform containers..."
if [[ "${ENABLE_TLS}" == "true" ]]; then
    ./scripts/start-production.sh --tls
else
    ./scripts/start-production.sh
fi

# 6. Execute System Verification & Smoke Test
echo "[6/6] Running system verification and health audit..."
sleep 10
./scripts/verify-installation.sh --smoke

echo "=================================================================="
echo "INSTALLATION COMPLETE [SUCCESS]"
echo "Platform is operational in strict air-gapped mode."
echo "Access Frontend Console: http://localhost:3001"
if [[ "${ENABLE_TLS}" == "true" ]]; then
    echo "Access TLS Console:      https://localhost:8443"
fi
echo "=================================================================="
