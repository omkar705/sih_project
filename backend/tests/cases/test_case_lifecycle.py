"""Test suite for Phase 11 Case Lifecycle and Entity References.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import uuid
import pytest
from starlette.testclient import TestClient


def test_create_and_get_case(client: TestClient):
    """Verify case creation with sequential case_number and detail retrieval."""
    payload = {
        "title": "Investigation into High-Velocity Fan-Out",
        "description": "Investigating rapid UTXO dispersal observed across 3 hops.",
        "priority": "HIGH",
        "tags": ["fan_out", "high_velocity"],
        "created_by": "lead_investigator",
    }
    create_res = client.post("/api/v1/cases", json=payload)
    assert create_res.status_code == 201
    case = create_res.json()

    assert "id" in case
    assert case["case_number"].startswith("CASE-")
    assert case["title"] == payload["title"]
    assert case["status"] == "OPEN"
    assert case["priority"] == "HIGH"
    assert "fan_out" in case["tags"]

    case_id = case["id"]

    # Retrieve case dossier
    get_res = client.get(f"/api/v1/cases/{case_id}")
    assert get_res.status_code == 200
    dossier = get_res.json()
    assert dossier["id"] == case_id
    assert dossier["case_number"] == case["case_number"]
    assert len(dossier["entities"]) == 0
    assert len(dossier["recent_activity"]) >= 1
    assert dossier["recent_activity"][0]["event_type"] == "CASE_CREATED"


def test_update_case_status_and_workflow_priority(client: TestClient):
    """Verify status and priority transitions with audit timeline logging."""
    create_res = client.post(
        "/api/v1/cases",
        json={"title": "Status Transition Case", "priority": "LOW"},
    )
    assert create_res.status_code == 201
    case_id = create_res.json()["id"]

    # Update to CLOSED and CRITICAL workflow urgency
    patch_res = client.patch(
        f"/api/v1/cases/{case_id}",
        json={"status": "CLOSED", "priority": "CRITICAL"},
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["status"] == "CLOSED"
    assert updated["priority"] == "CRITICAL"
    assert updated["closed_at"] is not None

    # Check timeline has STATUS_CHANGED event
    timeline_res = client.get(f"/api/v1/cases/{case_id}/timeline")
    assert timeline_res.status_code == 200
    events = timeline_res.json()
    event_types = [e["event_type"] for e in events]
    assert "STATUS_CHANGED" in event_types or "CASE_UPDATED" in event_types


def test_link_entities_and_deduplication(client: TestClient):
    """Verify linking entities to a case, role assignment, and deduplication."""
    create_res = client.post(
        "/api/v1/cases",
        json={"title": "Entity Linking Case", "priority": "MEDIUM"},
    )
    case_id = create_res.json()["id"]

    # Link IP
    link_ip_res = client.post(
        f"/api/v1/cases/{case_id}/entities",
        json={
            "entity_type": "IP",
            "entity_id": "ip:192.0.2.1",
            "reference_role": "PRIMARY",
            "investigator_note": "Initial broadcast relay observation.",
        },
    )
    assert link_ip_res.status_code == 201
    ref_data = link_ip_res.json()
    assert ref_data["entity_type"] == "IP"
    assert ref_data["entity_id"] == "ip:192.0.2.1"
    assert ref_data["reference_role"] == "PRIMARY"

    # Link Transaction
    link_tx_res = client.post(
        f"/api/v1/cases/{case_id}/entities",
        json={
            "entity_type": "TRANSACTION",
            "entity_id": "tx:1111111111111111111111111111111111111111111111111111111111111111",
            "reference_role": "SUPPORTING",
        },
    )
    assert link_tx_res.status_code == 201

    # Link duplicate IP (should be idempotent / update role)
    dup_res = client.post(
        f"/api/v1/cases/{case_id}/entities",
        json={
            "entity_type": "IP",
            "entity_id": "ip:192.0.2.1",
            "reference_role": "PRIMARY",
            "investigator_note": "Updated investigator note.",
        },
    )
    assert dup_res.status_code in [200, 201]

    # Verify list of entities has exactly 2 unique entities
    list_res = client.get(f"/api/v1/cases/{case_id}/entities")
    assert list_res.status_code == 200
    entities = list_res.json()
    assert len(entities) == 2


def test_invalid_entity_type_rejected(client: TestClient):
    """Verify that artificial entities (e.g. PERSON, SUSPECT, OWNER) are strictly rejected."""
    create_res = client.post(
        "/api/v1/cases",
        json={"title": "Forensic Boundary Case"},
    )
    case_id = create_res.json()["id"]

    bad_res = client.post(
        f"/api/v1/cases/{case_id}/entities",
        json={
            "entity_type": "PERSON",
            "entity_id": "John Doe",
            "reference_role": "PRIMARY",
        },
    )
    assert bad_res.status_code == 400
    res_data = bad_res.json()
    err_msg = res_data.get("detail") or res_data.get("error", {}).get("message", "")
    assert "Invalid entity_type" in err_msg


def test_invalid_reference_role_rejected(client: TestClient):
    """Verify non-approved roles like SUSPECT_INFRASTRUCTURE are strictly rejected."""
    create_res = client.post(
        "/api/v1/cases",
        json={"title": "Role Validation Case"},
    )
    case_id = create_res.json()["id"]

    for bad_role in ["SUSPECT_INFRASTRUCTURE", "ASSOCIATED", "INTERMEDIARY", "CRIMINAL_NODE"]:
        res = client.post(
            f"/api/v1/cases/{case_id}/entities",
            json={
                "entity_type": "IP",
                "entity_id": "ip:192.0.2.1",
                "reference_role": bad_role,
            },
        )
        assert res.status_code == 422


def test_attach_finding_and_evidence_references(client: TestClient):
    """Verify attaching frozen Phase 9 finding snapshots and evidence references."""
    create_res = client.post(
        "/api/v1/cases",
        json={"title": "Findings and Evidence Case"},
    )
    case_id = create_res.json()["id"]

    # Attach Phase 9 finding
    finding_res = client.post(
        f"/api/v1/cases/{case_id}/findings",
        json={
            "finding_type": "PRIORITY_EVALUATION",
            "source_id": "eval_priority_192.0.2.1",
            "entity_type": "IP",
            "entity_id": "ip:192.0.2.1",
            "investigative_priority": 42.0,
            "confidence_band": "MODERATE",
            "methodology_version": "1.0.0",
            "finding_summary": "High temporal correlation with subsequent fan-out transaction.",
            "evidence_references": {"signals": ["TEMPORAL", "CORRELATION"]},
        },
    )
    assert finding_res.status_code == 201
    f_data = finding_res.json()
    assert f_data["investigative_priority"] == 42.0
    assert f_data["confidence_band"] == "MODERATE"
    assert f_data["methodology_version"] == "1.0.0"

    # Attach evidence reference
    evidence_res = client.post(
        f"/api/v1/cases/{case_id}/evidence",
        json={
            "evidence_class": "OBSERVED",
            "evidence_source": "NETWORK_OBSERVATION",
            "source_record_id": "obs_network_999",
            "description": "Captured broadcast packet on TCP port 8333.",
            "provenance_ids": [101, 102],
        },
    )
    assert evidence_res.status_code == 201
    ev_data = evidence_res.json()
    assert ev_data["evidence_class"] == "OBSERVED"
    assert ev_data["provenance_ids"] == [101, 102]
