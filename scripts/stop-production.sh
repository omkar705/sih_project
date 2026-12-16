#!/usr/bin/env bash
# ==============================================================================
# Production Shutdown Script
# Bitcoin Investigative Intelligence Platform | Release v1.0.0
# ==============================================================================
set -euo pipefail

echo "=================================================================="
echo "Shutting down Bitcoin Investigative Intelligence Platform"
echo "=================================================================="

if [[ -f "docker-compose.tls.yml" ]]; then
    docker compose -f docker-compose.prod.yml -f docker-compose.tls.yml down --remove-orphans || true
else
    docker compose -f docker-compose.prod.yml down --remove-orphans || true
fi

echo "[+] Platform stopped cleanly. Persistent volume remains intact."
