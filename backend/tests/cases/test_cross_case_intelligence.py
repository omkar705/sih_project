"""Test suite for Cross-Case Intelligence, Source Immutability, and Ground-Truth Firewall.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import ast
from pathlib import Path
import pytest
from starlette.testclient import TestClient
from sqlalchemy import select, func

from app.db.session import get_session_factory
from app.db.models.blockchain import BlockchainTransactionModel
from app.db.models.network import NetworkObservationModel


def test_cross_case_entity_recurrence(client: TestClient):
    """Verify cross-case entity recurrence detection without guilt attribution."""
    # 1. Create Case Alpha
    res_a = client.post("/api/v1/cases", json={"title": "Operation Alpha"})
    case_a_id = res_a.json()["id"]

    # 2. Create Case Beta
    res_b = client.post("/api/v1/cases", json={"title": "Operation Beta"})
    case_b_id = res_b.json()["id"]

    # 3. Link recurring IP to both cases
    recurring_ip = "ip:203.0.113.99"
    client.post(
        f"/api/v1/cases/{case_a_id}/entities",
        json={"entity_type": "IP", "entity_id": recurring_ip, "reference_role": "PRIMARY"},
    )
    client.post(
        f"/api/v1/cases/{case_b_id}/entities",
        json={"entity_type": "IP", "entity_id": recurring_ip, "reference_role": "CONTEXT"},
    )

    # 4. Query recurring entities
    recur_res = client.get("/api/v1/cases/cross-case/recurring?min_cases=2")
    assert recur_res.status_code == 200
    recur_data = recur_res.json()
    assert recur_data["total_count"] >= 1

    matched = [it for it in recur_data["items"] if it["entity_id"] == recurring_ip]
    assert len(matched) == 1
    assert matched[0]["case_count"] >= 2
    assert "criminal" not in matched[0]["disclaimer"].lower() or "not imply" in matched[0]["disclaimer"].lower()

    # 5. Lookup cases for this specific entity
    lookup_res = client.get(f"/api/v1/cases/cross-case/entities/IP/{recurring_ip}")
    assert lookup_res.status_code == 200
    lookup_data = lookup_res.json()
    assert lookup_data["case_count"] >= 2
    case_ids = [c["id"] for c in lookup_data["cases"]]
    assert case_a_id in case_ids
    assert case_b_id in case_ids


def test_source_evidence_immutability_on_case_deletion(client: TestClient):
    """Verify that deleting a case NEVER cascades or deletes Phase 3 authoritative evidence."""
    factory = get_session_factory()
    with factory() as db:
        initial_tx_count = db.execute(select(func.count(BlockchainTransactionModel.txid))).scalar() or 0
        initial_net_count = db.execute(select(func.count(NetworkObservationModel.id))).scalar() or 0

    # Create a case and link an existing transaction
    create_res = client.post("/api/v1/cases", json={"title": "Immutability Test Case"})
    case_id = create_res.json()["id"]

    client.post(
        f"/api/v1/cases/{case_id}/entities",
        json={
            "entity_type": "TRANSACTION",
            "entity_id": "tx:1111111111111111111111111111111111111111111111111111111111111111",
            "reference_role": "PRIMARY",
        },
    )

    # Delete the case
    del_res = client.delete(f"/api/v1/cases/{case_id}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True

    # Confirm Phase 3 tables remain 100% identical in row count
    with factory() as db:
        final_tx_count = db.execute(select(func.count(BlockchainTransactionModel.txid))).scalar() or 0
        final_net_count = db.execute(select(func.count(NetworkObservationModel.id))).scalar() or 0

    assert final_tx_count == initial_tx_count
    assert final_net_count == initial_net_count


def test_ground_truth_firewall_cases():
    """Verify AST compliance: Phase 11 operational code must never import synthetic ground truth."""
    cases_dir = Path("/app/app/cases") if Path("/app/app/cases").exists() else Path("backend/app/cases")
    forbidden_modules = {"synthetic_scenarios", "ground_truth", "synthetic_entities"}

    for py_file in cases_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for forbidden in forbidden_modules:
                        assert forbidden not in alias.name, f"Ground-truth violation in {py_file}: {alias.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    for forbidden in forbidden_modules:
                        assert forbidden not in node.module, f"Ground-truth violation in {py_file}: {node.module}"
