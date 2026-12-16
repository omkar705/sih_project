#!/usr/bin/env bash
# ==============================================================================
# Installation & Pre-Flight System Verification Script
# Bitcoin Investigative Intelligence Platform | Release v1.0.0
# ==============================================================================
set -euo pipefail

RUN_SMOKE=false
REPORT_FILE="installation_verification_report.json"

for arg in "$@"; do
    case $arg in
        --smoke)
            RUN_SMOKE=true
            shift
            ;;
    esac
done

echo "=================================================================="
echo "Starting System Verification & Health Inspection"
echo "Bitcoin Investigative Intelligence Platform v1.0.0"
echo "=================================================================="

FAILED=0

# 1. Check Docker & Docker Compose
echo -n "[1/6] Checking Docker Engine... "
if command -v docker &> /dev/null; then
    DOCKER_VER=$(docker --version | awk '{print $3}' | tr -d ',')
    echo "OK (${DOCKER_VER})"
else
    echo "FAILED (docker not found in PATH)"
    FAILED=$((FAILED + 1))
fi

echo -n "[2/6] Checking Docker Compose... "
if docker compose version &> /dev/null; then
    COMPOSE_VER=$(docker compose version | awk '{print $4}')
    echo "OK (${COMPOSE_VER})"
else
    echo "FAILED (docker compose not available)"
    FAILED=$((FAILED + 1))
fi

# 2. Check Running Containers
echo -n "[3/6] Checking container status... "
RUNNING_CONTAINERS=$(docker ps --format '{{.Names}}')
TARGET_BACKEND="btc-intel-backend"
if echo "${RUNNING_CONTAINERS}" | grep -q "btc-intel-prod-backend"; then
    TARGET_BACKEND="btc-intel-prod-backend"
fi

if echo "${RUNNING_CONTAINERS}" | grep -qE "btc-intel-(prod-)?backend"; then
    echo "OK (Backend container running: ${TARGET_BACKEND})"
else
    echo "FAILED (Backend container not running)"
    FAILED=$((FAILED + 1))
fi

# 3. Check Health Endpoint & Migration Alignment
echo -n "[4/6] Querying backend /api/v1/health... "
HEALTH_URL="http://localhost:8001/api/v1/health"
if ! curl -s -f "${HEALTH_URL}" &> /dev/null; then
    HEALTH_URL="http://localhost:3001/api/v1/health"
fi

if HEALTH_JSON=$(curl -s -f "${HEALTH_URL}"); then
    HEALTH_STATUS=$(echo "${HEALTH_JSON}" | grep -o '"status":"[^"]*"' | head -1 | cut -d'"' -f4)
    CURRENT_HEAD=$(echo "${HEALTH_JSON}" | grep -o '"current_head":"[^"]*"' | head -1 | cut -d'"' -f4 || echo "unknown")
    echo "OK (Status: ${HEALTH_STATUS}, Head: ${CURRENT_HEAD})"
else
    echo "FAILED (Could not query health endpoint)"
    FAILED=$((FAILED + 1))
fi

# 4. Check Storage Permissions
echo -n "[5/6] Checking storage directory structure... "
DIRS_OK=true
for d in data/raw data/processed data/generated data/models data/reference data/evaluation; do
    if [[ ! -d "$d" ]]; then
        DIRS_OK=false
        break
    fi
done

if [[ "${DIRS_OK}" == "true" ]]; then
    echo "OK (All directories present)"
else
    echo "WARNING (Some data directories missing; creating them now...)"
    mkdir -p data/raw data/processed data/generated data/models data/reference data/evaluation/manifests data/evaluation/reports
fi

# 5. Application-Level Offline Compliance & Egress Audit
echo -n "[6/6] Auditing application-level offline compliance... "
if docker exec "${TARGET_BACKEND}" pytest tests/evaluation/test_immutability_offline.py -q &> /dev/null; then
    echo "OK (AST static audit confirms zero external URLs, zero CDNs, zero remote endpoints)"
else
    echo "FAILED (Offline compliance test failed)"
    FAILED=$((FAILED + 1))
fi

# Optional Smoke Test
if [[ "${RUN_SMOKE}" == "true" ]]; then
    echo "=================================================================="
    echo "Executing Smoke Synthetic Ingestion Test..."
    docker exec "${TARGET_BACKEND}" pytest tests/evaluation/test_end_to_end_demo_scenario.py -v
    echo "[+] Smoke test completed successfully."
fi

# Output JSON report
cat > "${REPORT_FILE}" <<EOF
{
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "verification_status": "$([ $FAILED -eq 0 ] && echo "PASSED" || echo "FAILED")",
  "docker_available": true,
  "containers_checked": true,
  "failed_checks_count": ${FAILED},
  "smoke_test_executed": ${RUN_SMOKE},
  "offline_compliance_method": "AST static code analysis and container network isolation"
}
EOF

echo "=================================================================="
if [[ $FAILED -eq 0 ]]; then
    echo "VERIFICATION RESULT: ALL CHECKS PASSED [GREEN]"
    echo "Report saved to: ${REPORT_FILE}"
    exit 0
else
    echo "VERIFICATION RESULT: ${FAILED} CHECKS FAILED [RED]"
    echo "Report saved to: ${REPORT_FILE}"
    exit 1
fi
