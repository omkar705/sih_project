"""FastAPI investigation endpoints tests for Phase 10 Graph Extensions.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from starlette.testclient import TestClient


def test_graph_neighborhood_metadata_enrichment_and_hops(client: TestClient):
    """Test graph neighborhood returns enriched node and edge attributes and handles 2 hops."""
    # 1. Trigger intelligence run to ensure data is evaluated
    post_res = client.post("/api/v1/investigations/runs", json={})
    assert post_res.status_code == 201

    # 2. Get prioritized entities
    p_res = client.get("/api/v1/investigations/priorities?limit=10")
    assert p_res.status_code == 200
    p_items = p_res.json().get("items", [])

    if p_items:
        first = p_items[0]
        e_type = first["entity_type"]
        e_id = first["entity_id"]

        # 3. Query 1-hop graph
        g1_res = client.get(f"/api/v1/investigations/entities/{e_type}/{e_id}/graph?hops=1")
        assert g1_res.status_code == 200
        g1 = g1_res.json()
        assert g1["entity_type"] == e_type
        assert g1["entity_id"] == e_id
        assert g1["hops"] == 1
        assert "nodes" in g1
        assert "edges" in g1
        assert len(g1["nodes"]) >= 1

        # Check root node attributes
        root = next((n for n in g1["nodes"] if n["id"] == e_id), None)
        assert root is not None
        assert "epistemic_status" in root
        assert root["type"] == e_type

        # 4. Query 2-hop graph
        g2_res = client.get(f"/api/v1/investigations/entities/{e_type}/{e_id}/graph?hops=2")
        assert g2_res.status_code == 200
        g2 = g2_res.json()
        assert g2["hops"] == 2
        assert len(g2["nodes"]) >= len(g1["nodes"])


def test_path_investigation_endpoint(client: TestClient):
    """Test bounded path investigation endpoint between two entities."""
    # Trigger run
    client.post("/api/v1/investigations/runs", json={})

    # Query path between same entity
    same_res = client.get(
        "/api/v1/investigations/paths?source_type=IP&source_id=192.0.2.1&target_type=IP&target_id=192.0.2.1"
    )
    assert same_res.status_code == 200
    same_data = same_res.json()
    assert same_data["found"] is True
    assert same_data["path_length"] == 0
    assert "disclaimer" in same_data

    # Query path between two non-connected or arbitrary entities
    path_res = client.get(
        "/api/v1/investigations/paths?source_type=IP&source_id=192.0.2.1&target_type=IP&target_id=198.51.100.99&max_hops=3"
    )
    assert path_res.status_code == 200
    path_data = path_res.json()
    assert "found" in path_data
    assert "steps" in path_data
    assert "disclaimer" in path_data
    assert "Observed/derived relationship path" in path_data["disclaimer"]


def test_entity_search_endpoint(client: TestClient):
    """Test fast deterministic entity search."""
    # Empty query should fail validation (min_length=1)
    bad_res = client.get("/api/v1/investigations/search?query=")
    assert bad_res.status_code == 422

    # Valid search query
    search_res = client.get("/api/v1/investigations/search?query=192&limit=5")
    assert search_res.status_code == 200
    s_data = search_res.json()
    assert "query" in s_data
    assert "results_count" in s_data
    assert "items" in s_data
    assert s_data["results_count"] <= 5
