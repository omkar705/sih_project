"""TEST-M21, TEST-M22: Ground-truth firewall isolation tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifies that the operational ML code has zero references to ground-truth tokens:
- scenario_id
- suspicious_like
- behavioral_label
- ground_truth.csv
- rationale
"""

import ast
from pathlib import Path


def test_operational_ml_ground_truth_firewall():
    """TEST-M21, TEST-M22: Verify operational ML files contain zero ground-truth tokens."""
    ml_dir = Path(__file__).resolve().parent.parent.parent / "app" / "ml"
    assert ml_dir.exists() and ml_dir.is_dir()

    prohibited_ground_truth_tokens = [
        "scenario_id",
        "suspicious_like",
        "behavioral_label",
        "ground_truth.csv",
        "rationale",
    ]

    # Evaluation tool is explicitly quarantined and separate; operational modules must be pure
    operational_py_files = [
        f for f in ml_dir.rglob("*.py") if f.name != "evaluation.py"
    ]

    for py_file in operational_py_files:
        code = py_file.read_text(encoding="utf-8")
        # Check AST for variable names, attribute names, string constants
        tree = ast.parse(code, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                for token in prohibited_ground_truth_tokens:
                    assert token != node.id, (
                        f"Firewall Violation: token '{token}' found in variable name at {py_file.name}:{node.lineno}"
                    )
            elif isinstance(node, ast.Attribute):
                for token in prohibited_ground_truth_tokens:
                    assert token != node.attr, (
                        f"Firewall Violation: token '{token}' found in attribute at {py_file.name}:{node.lineno}"
                    )
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                for token in prohibited_ground_truth_tokens:
                    assert token not in node.value, (
                        f"Firewall Violation: token '{token}' found in string constant at {py_file.name}:{node.lineno}"
                    )
