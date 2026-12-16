#!/usr/bin/env bash
# ==============================================================================
# Production Startup Script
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

if [[ ! -f ".env" ]]; then
    if [[ -f ".env.production.example" ]]; then
        echo "[!] No .env found. Copying from .env.production.example..."
        cp .env.production.example .env
        # Generate random secrets
        APP_SECRET=$(openssl rand -hex 32)
        PG_PASS=$(openssl rand -hex 16)
        sed -i "s/replace_with_cryptographically_secure_64_character_hex_string/${APP_SECRET}/" .env
        sed -i "s/replace_with_strong_database_password/${PG_PASS}/" .env
        chmod 600 .env
        echo "[+] Generated secure random credentials in .env"
    else
        echo "[-] Error: .env file missing."
        exit 1
    fi
fi

# Ensure data directories exist
mkdir -p data/raw data/processed data/generated data/models data/reference data/evaluation/manifests data/evaluation/reports

echo "=================================================================="
echo "Starting Bitcoin Investigative Intelligence Platform (Production)"
echo "=================================================================="

if [[ "${ENABLE_TLS}" == "true" ]]; then
    if [[ ! -f "certs/server.crt" ]]; then
        echo "[!] TLS requested but certs/server.crt not found. Generating local certificates..."
        ./scripts/generate-certs.sh
    fi
    echo "[+] Launching with Hardened TLS Profile (Port 8443)..."
    docker compose -f docker-compose.prod.yml -f docker-compose.tls.yml up -d
else
    echo "[+] Launching with Standard Production Profile (Port 3001)..."
    docker compose -f docker-compose.prod.yml up -d
fi

echo "Waiting for services to become healthy..."
sleep 5

docker compose -f docker-compose.prod.yml ps
echo "=================================================================="
echo "Platform started. Run './scripts/verify-installation.sh' to verify."
echo "Web Console: http://localhost:3001"
if [[ "${ENABLE_TLS}" == "true" ]]; then
    echo "TLS Console: https://localhost:8443"
fi
echo "=================================================================="
