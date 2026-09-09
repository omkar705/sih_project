"""Tests for application health and diagnostics endpoints."""

from starlette.testclient import TestClient


def test_root_endpoint(client: TestClient):
    """Verify root status endpoint returns application metadata."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "platform" in data
    assert "Offline-First" in data["platform"]
    assert data["phase"] == "Phase 0 - Engineering Foundation"
    assert data["offline_mode"] is True


def test_liveness_probe(client: TestClient):
    """Verify rapid liveness probe succeeds."""
    response = client.get("/api/v1/health/liveness")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_health_check_structure(client: TestClient):
    """Verify structured health check returns proper sub-checks and metadata."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] in ["healthy", "degraded"]
    assert "application" in data
    assert data["application"]["offline_mode_strict"] is True
    assert "checks" in data
    assert data["checks"]["api"]["status"] == "healthy"
    assert "database" in data["checks"]


def test_not_found_handling(client: TestClient):
    """Verify structured error format on non-existent routes."""
    response = client.get("/api/v1/nonexistent_resource")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["status_code"] == 404
