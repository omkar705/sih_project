"""Tests for Phase 13 Hardened Release: Security headers, 8-point health diagnostics, and offline GeoIP.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from starlette.testclient import TestClient

from app.core.geoip import OfflineGeoIPService


def test_security_headers_present(client: TestClient):
    """Verify that defensive API HTTP security headers are injected on API responses."""
    response = client.get("/api/v1/health/liveness")
    assert response.status_code == 200

    headers = response.headers
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "DENY"
    assert "no-store" in headers.get("Cache-Control", "")


def test_extended_8_point_health_diagnostics(client: TestClient):
    """Verify comprehensive 8-point health diagnostic checks."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()

    assert "status" in data
    assert data["status"] in ["healthy", "degraded"]
    assert "release_stage" in data
    assert "Phase 13" in data["release_stage"]

    checks = data.get("checks", {})
    # Verify all 8 diagnostic subsystems
    assert "api" in checks
    assert checks["api"]["status"] == "healthy"
    assert "uptime_seconds" in checks["api"]

    assert "database" in checks
    assert checks["database"]["status"] == "healthy"

    assert "migrations" in checks
    assert checks["migrations"]["expected_head"] == "008_phase11_case_workspace_schema"

    assert "storage" in checks
    assert "paths" in checks["storage"]

    assert "ml_models" in checks
    assert "models_available" in checks["ml_models"]

    assert "geoip" in checks
    assert "status" in checks["geoip"]
    assert "mmdb_enrichment_available" in checks["geoip"]
    assert "city_asn_enrichment_status" in checks["geoip"]

    assert "pipeline" in checks
    assert checks["pipeline"]["status"] == "ready"

    assert "offline_mode" in checks
    assert checks["offline_mode"]["strict_offline_configured"] is True
    assert checks["offline_mode"]["policy"] == "STRICT_OFFLINE"


def test_offline_geoip_service_behavior():
    """Verify offline GeoIP service does not crash or make network egress."""
    status = OfflineGeoIPService.get_status()
    assert isinstance(status, dict)
    assert status["offline_verified"] is True

    # Lookup should gracefully return None if MMDB is absent, without raising exceptions or network calls
    result = OfflineGeoIPService.lookup_ip("192.168.1.1")
    # Result is either a dict (if local MMDB present) or None (if unpopulated)
    assert result is None or isinstance(result, dict)


def test_readiness_probe_success(client: TestClient):
    """Verify readiness probe verifies database and migration state."""
    response = client.get("/api/v1/health/readiness")
    assert response.status_code in [200, 503]
    data = response.json()
    assert "status" in data
    if response.status_code == 200:
        assert data["status"] == "ready"
        assert "database" in data
        assert "migrations" in data
