"""AST static analysis test strictly enforcing the ground-truth firewall.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

CRITICAL NON-NEGOTIABLE PRINCIPLE:
Operational pipeline and analytical code must have ZERO knowledge of ground truth,
scenario labels, or evaluation modules.
"""

import ast
import os
from pathlib import Path
import pytest

OPERATIONAL_PACKAGES = [
    "app/api",
    "app/cases",
    "app/core",
    "app/correlation",
    "app/db",
    "app/feature",
    "app/graph",
    "app/ingestion",
    "app/intelligence",
    "app/ml",
    "app/pipeline",
    "app/temporal",
]

FORBIDDEN_MODULE_SUBSTRINGS = [
    "app.evaluation",
    "evaluation",
    "app.synthetic.ground_truth",
]

FORBIDDEN_SYMBOLS = [
    "GroundTruthRecord",
    "GroundTruthManager",
    "GroundTruthLoader",
]


def test_operational_code_ground_truth_firewall():
    """Verify that zero operational modules import evaluation or ground truth."""
    base_dir = Path("backend/app")
    if not base_dir.exists():
        base_dir = Path("app")

    violations = []

    for pkg_rel in OPERATIONAL_PACKAGES:
        pkg_dir = base_dir.parent / pkg_rel if (base_dir.parent / pkg_rel).exists() else Path(pkg_rel)
        if not pkg_dir.exists():
            continue

        for py_file in pkg_dir.rglob("*.py"):
            with open(py_file, "r", encoding="utf-8") as f:
                content = f.read()

            try:
                tree = ast.parse(content, filename=str(py_file))
            except Exception as e:
                violations.append(f"Parse error in {py_file}: {e}")
                continue

            for node in ast.walk(tree):
                # Check import ...
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        for forbidden in FORBIDDEN_MODULE_SUBSTRINGS:
                            if forbidden in alias.name:
                                violations.append(
                                    f"Illegal import '{alias.name}' in {py_file}:{node.lineno}"
                                )

                # Check from ... import ...
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    for forbidden in FORBIDDEN_MODULE_SUBSTRINGS:
                        if forbidden in mod:
                            violations.append(
                                f"Illegal from-import '{mod}' in {py_file}:{node.lineno}"
                            )

                    for alias in node.names:
                        if alias.name in FORBIDDEN_SYMBOLS:
                            violations.append(
                                f"Illegal symbol '{alias.name}' imported in {py_file}:{node.lineno}"
                            )

    assert not violations, (
        f"GROUND TRUTH FIREWALL VIOLATIONS DETECTED:\n" + "\n".join(violations)
    )
