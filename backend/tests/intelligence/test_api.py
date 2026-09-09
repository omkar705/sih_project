"""FastAPI investigation endpoints tests for Phase 9."""

import uuid
import pytest
from starlette.testclient import TestClient


def test_trigger_run_and_query_endpoints(client: TestClient):
    """Test full cycle: trigger run -> list priorities -> query entity priority,

    explanation, graph, and timeline.
    """
    # 1. Trigger intelligence run
    post_res = client.post("/api/v1/investigations/runs", json={})
    assert post_res.status_code == 201
    run_data = post_res.json()
    assert run_data["status"] == "SUCCESS"
    assert "id" in run_data
    run_id = run_data["id"]

    # 2. Get run by ID
    get_run_res = client.get(f"/api/v1/investigations/runs/{run_id}")
    assert get_run_res.status_code == 200
    assert get_run_res.json()["id"] == run_id

    # 3. List historical runs
    runs_list_res = client.get("/api/v1/investigations/runs?limit=10")
    assert runs_list_res.status_code == 200
    runs_list = runs_list_res.json()
    assert runs_list["total_count"] >= 1
    assert any(r["id"] == run_id for r in runs_list["items"])

    # 4. List prioritized entities
    priorities_res = client.get(f"/api/v1/investigations/priorities?run_id={run_id}&limit=50")
    assert priorities_res.status_code == 200
    p_data = priorities_res.json()
    assert "items" in p_data

    # If database has evaluated entities from prior phases
    if p_data["items"]:
        first_item = p_data["items"][0]
        e_type = first_item["entity_type"]
        e_id = first_item["entity_id"]

        # Verify deterministic descending sorting
        scores = [item["priority_score"] for item in p_data["items"]]
        assert scores == sorted(scores, reverse=True)

        # 5. Get entity priority details
        detail_res = client.get(f"/api/v1/investigations/priorities/{e_type}/{e_id}?run_id={run_id}")
        assert detail_res.status_code == 200
        detail = detail_res.json()
        assert detail["entity_id"] == e_id
        assert detail["priority_score"] == first_item["priority_score"]
        assert "uncertainty_summary" in detail
        assert "suggested_actions" in detail

        # 6. Get entity consolidated intelligence
        intel_res = client.get(f"/api/v1/investigations/entities/{e_type}/{e_id}?run_id={run_id}")
        assert intel_res.status_code == 200
        intel = intel_res.json()
        assert intel["entity_id"] == e_id
        assert "core_metrics" in intel

        # 7. Get entity explanation
        expl_res = client.get(f"/api/v1/investigations/entities/{e_type}/{e_id}/explanations?run_id={run_id}")
        assert expl_res.status_code == 200
        expl = expl_res.json()
        assert "narrative_summary" in expl
        assert "evidence_summary" in expl
        assert "uncertainty_statement" in expl

        # 8. Get entity graph neighborhood
        graph_res = client.get(f"/api/v1/investigations/entities/{e_type}/{e_id}/graph?hops=1")
        assert graph_res.status_code == 200
        graph_data = graph_res.json()
        assert "nodes" in graph_data
        assert "edges" in graph_data
        assert any(n["id"] == e_id for n in graph_data["nodes"])

        # 9. Get entity timeline
        timeline_res = client.get(f"/api/v1/investigations/entities/{e_type}/{e_id}/timeline?limit=20")
        assert timeline_res.status_code == 200
        timeline_data = timeline_res.json()
        assert "events" in timeline_data


def test_api_error_handling_and_validation(client: TestClient):
    """Verify HTTP error status codes: 404 for unknown resources and 422 for invalid bounds."""
    # Unknown entity priority
    res404 = client.get("/api/v1/investigations/priorities/IP/999.999.999.999")
    assert res404.status_code == 404

    # Unknown entity explanation
    expl404 = client.get("/api/v1/investigations/entities/IP/999.999.999.999/explanations")
    assert expl404.status_code == 404

    # Unknown run ID
    fake_run_id = str(uuid.uuid4())
    run404 = client.get(f"/api/v1/investigations/runs/{fake_run_id}")
    assert run404.status_code == 404

    # Validation error: limit exceeding 100
    res422 = client.get("/api/v1/investigations/priorities?limit=250")
    assert res422.status_code == 422
