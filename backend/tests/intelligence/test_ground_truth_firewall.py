"""Ground-truth firewall isolation tests for Phase 9 Investigative Intelligence Layer.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifies that operational Phase 9 intelligence and API code contain zero references
to ground-truth simulation tokens:
- scenario_id
- suspicious_like
- behavioral_label
- ground_truth.csv
- rationale
"""

import ast
from pathlib import Path
import pytest


def test_operational_intelligence_ground_truth_firewall():
    """Verify operational Phase 9 files contain zero ground-truth tokens."""
    base_dir = Path(__file__).resolve().parent.parent.parent / "app"
    intel_dir = base_dir / "intelligence"
    api_file = base_dir / "api" / "v1" / "investigations.py"

    assert intel_dir.exists() and intel_dir.is_dir()
    assert api_file.exists() and api_file.is_file()

    prohibited_ground_truth_tokens = [
        "scenario_id",
        "suspicious_like",
        "behavioral_label",
        "ground_truth.csv",
        "rationale",
    ]

    files_to_check = list(intel_dir.rglob("*.py")) + [api_file]

    for py_file in files_to_check:
        code = py_file.read_text(encoding="utf-8")
        tree = ast.parse(code, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                for token in prohibited_ground_truth_tokens:
                    assert token != node.id, (
                        f"Ground-Truth Firewall Violation: token '{token}' found in variable name at {py_file.name}:{node.lineno}"
                    )
            elif isinstance(node, ast.Attribute):
                for token in prohibited_ground_truth_tokens:
                    assert token != node.attr, (
                        f"Ground-Truth Firewall Violation: token '{token}' found in attribute at {py_file.name}:{node.lineno}"
                    )
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                for token in prohibited_ground_truth_tokens:
                    assert token not in node.value, (
                        f"Ground-Truth Firewall Violation: token '{token}' found in string constant at {py_file.name}:{node.lineno}"
                    )
