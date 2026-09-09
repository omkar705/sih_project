"""Test suite for Phase 11 Notes, Hypotheses, Actions, and Timeline.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from starlette.testclient import TestClient


def test_case_notes_crud_and_hypotheses(client: TestClient):
    """Verify notes lifecycle, distinguishing working hypotheses from observations."""
    create_res = client.post(
        "/api/v1/cases",
        json={"title": "Case Notes & Hypotheses Test"},
    )
    assert create_res.status_code == 201
    case_id = create_res.json()["id"]

    # 1. Add OBSERVATION note
    obs_res = client.post(
        f"/api/v1/cases/{case_id}/notes",
        json={
            "note_type": "OBSERVATION",
            "text": "Observed 3 outputs created with matching 0.5 BTC amounts.",
            "author": "analyst_alpha",
            "linked_entity_type": "TRANSACTION",
            "linked_entity_id": "tx:1111111111111111111111111111111111111111111111111111111111111111",
        },
    )
    assert obs_res.status_code == 201
    obs_data = obs_res.json()
    assert obs_data["note_type"] == "OBSERVATION"
    assert "Observed 3 outputs" in obs_data["text"]
    note_id = obs_data["id"]

    # 2. Add HYPOTHESIS note
    hyp_res = client.post(
        f"/api/v1/cases/{case_id}/notes",
        json={
            "note_type": "HYPOTHESIS",
            "text": "Working hypothesis: transaction pattern resembles peel chain or automated dispersal.",
            "author": "lead_investigator",
        },
    )
    assert hyp_res.status_code == 201
    assert hyp_res.json()["note_type"] == "HYPOTHESIS"

    # 3. List notes
    list_res = client.get(f"/api/v1/cases/{case_id}/notes")
    assert list_res.status_code == 200
    notes = list_res.json()
    assert len(notes) == 2

    # 4. Update note
    patch_res = client.patch(
        f"/api/v1/cases/{case_id}/notes/{note_id}",
        json={"text": "Updated observation: exactly 4 outputs created."},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["text"] == "Updated observation: exactly 4 outputs created."

    # 5. Delete note
    del_res = client.delete(f"/api/v1/cases/{case_id}/notes/{note_id}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True


def test_case_actions_lifecycle(client: TestClient):
    """Verify action task creation, status updates, and completed_at timestamping."""
    create_res = client.post(
        "/api/v1/cases",
        json={"title": "Action Tasks Test Case"},
    )
    case_id = create_res.json()["id"]

    # 1. Create action
    create_act_res = client.post(
        f"/api/v1/cases/{case_id}/actions",
        json={
            "title": "Correlate peer network observations with relay nodes",
            "description": "Check if peer IP was broadcasting other UTXOs in the same hour.",
            "priority": "HIGH",
            "assigned_to": "officer_patel",
            "linked_entity_type": "IP",
            "linked_entity_id": "ip:192.0.2.1",
        },
    )
    assert create_act_res.status_code == 201
    act_data = create_act_res.json()
    assert act_data["status"] == "TODO"
    assert act_data["priority"] == "HIGH"
    assert act_data["completed_at"] is None
    act_id = act_data["id"]

    # 2. Update to IN_PROGRESS
    prog_res = client.patch(
        f"/api/v1/cases/{case_id}/actions/{act_id}",
        json={"status": "IN_PROGRESS"},
    )
    assert prog_res.status_code == 200
    assert prog_res.json()["status"] == "IN_PROGRESS"
    assert prog_res.json()["completed_at"] is None

    # 3. Update to DONE
    done_res = client.patch(
        f"/api/v1/cases/{case_id}/actions/{act_id}",
        json={"status": "DONE"},
    )
    assert done_res.status_code == 200
    done_data = done_res.json()
    assert done_data["status"] == "DONE"
    assert done_data["completed_at"] is not None


def test_case_activity_timeline_audit(client: TestClient):
    """Verify sequential activity events are generated for every case workflow action."""
    create_res = client.post(
        "/api/v1/cases",
        json={"title": "Audit Trail Timeline Test"},
    )
    case_id = create_res.json()["id"]

    # Perform actions
    client.post(
        f"/api/v1/cases/{case_id}/entities",
        json={"entity_type": "IP", "entity_id": "ip:192.0.2.1"},
    )
    client.post(
        f"/api/v1/cases/{case_id}/notes",
        json={"note_type": "OBSERVATION", "text": "Audit test note."},
    )
    client.post(
        f"/api/v1/cases/{case_id}/actions",
        json={"title": "Audit test task"},
    )

    # Fetch timeline
    timeline_res = client.get(f"/api/v1/cases/{case_id}/timeline")
    assert timeline_res.status_code == 200
    events = timeline_res.json()
    assert len(events) >= 4

    types = [e["event_type"] for e in events]
    assert "CASE_CREATED" in types
    assert "ENTITY_LINKED" in types
    assert "NOTE_ADDED" in types
    assert "ACTION_CREATED" in types
