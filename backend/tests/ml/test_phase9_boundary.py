"""TEST-M33: Strict Phase 9 boundary verification tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifies that app/ml/ contains zero implementations of future Phase 9 responsibilities:
- risk_score
- confidence_fusion
- priority_score
- investigative_priority
- evidence_fusion
- case_priority
- threat_score
"""

import ast
from pathlib import Path


def test_strict_phase9_boundary():
    """TEST-M33: Verify that app/ml/ contains zero references to prohibited Phase 9 concepts."""
    ml_dir = Path(__file__).resolve().parent.parent.parent / "app" / "ml"
    assert ml_dir.exists() and ml_dir.is_dir()

    prohibited_phase9_tokens = [
        "risk_score",
        "confidence_fusion",
        "priority_score",
        "investigative_priority",
        "evidence_fusion",
        "case_priority",
        "threat_score",
    ]

    for py_file in ml_dir.rglob("*.py"):
        code = py_file.read_text(encoding="utf-8")
        tree = ast.parse(code, filename=str(py_file))

        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                for token in prohibited_phase9_tokens:
                    assert token != node.id, (
                        f"Phase 9 Boundary Violation: token '{token}' found in variable name at {py_file.name}:{node.lineno}"
                    )
            elif isinstance(node, ast.Attribute):
                for token in prohibited_phase9_tokens:
                    assert token != node.attr, (
                        f"Phase 9 Boundary Violation: token '{token}' found in attribute at {py_file.name}:{node.lineno}"
                    )
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                for token in prohibited_phase9_tokens:
                    assert token not in node.value.lower(), (
                        f"Phase 9 Boundary Violation: token '{token}' found in string constant at {py_file.name}:{node.lineno}"
                    )
