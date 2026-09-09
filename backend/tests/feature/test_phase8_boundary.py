"""Strict Phase 8 boundary and ground-truth firewall verification tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifications:
- TEST-F23: Strict Phase 8 boundary (zero ML imports in Phase 7)
- TEST-F34: Synthetic ground-truth firewall isolation
- Feature naming safety in the closed registry
"""

import ast
import os
import re
from pathlib import Path

from app.feature.definitions import (
    ADDRESS_FEATURE_DEFINITIONS,
    FORBIDDEN_NAME_PATTERNS,
    IP_FEATURE_DEFINITIONS,
    TX_FEATURE_DEFINITIONS,
)


def test_strict_phase8_boundary_no_ml_imports():
    """TEST-F23: Verify that app/feature/ contains zero ML imports or algorithm references."""
    feature_dir = Path(__file__).resolve().parent.parent.parent / "app" / "feature"
    assert feature_dir.exists() and feature_dir.is_dir()

    prohibited_modules = {
        "sklearn",
        "scikit-learn",
        "xgboost",
        "lightgbm",
        "catboost",
        "torch",
        "torchvision",
        "torchaudio",
        "tensorflow",
        "keras",
        "scipy.cluster",
        "statsmodels",
    }

    prohibited_terms = [
        "IsolationForest",
        "DBSCAN",
        "KMeans",
        "OneClassSVM",
        "LocalOutlierFactor",
        "fit_predict",
        "predict_proba",
        "classifier",
        "anomaly_score",
        "risk_score",
    ]

    for py_file in feature_dir.rglob("*.py"):
        code = py_file.read_text(encoding="utf-8")
        tree = ast.parse(code, filename=str(py_file))

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_mod = alias.name.split(".")[0]
                    assert root_mod not in prohibited_modules, (
                        f"Phase 8 Boundary Violation: Prohibited ML module '{alias.name}' "
                        f"imported in {py_file.name}."
                    )
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root_mod = node.module.split(".")[0]
                    assert root_mod not in prohibited_modules, (
                        f"Phase 8 Boundary Violation: Prohibited ML module '{node.module}' "
                        f"imported in {py_file.name}."
                    )

        # Identify docstring line ranges from AST
        docstring_lines: set[int] = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                    expr = node.body[0]
                    if isinstance(expr.value.value, str):
                        for ln in range(expr.lineno, (expr.end_lineno or expr.lineno) + 1):
                            docstring_lines.add(ln)

        # Check for prohibited terms in code lines (excluding comments and docstrings)
        lines = code.splitlines()
        for idx, line in enumerate(lines, 1):
            if idx in docstring_lines:
                continue
            clean_line = line.strip()
            if clean_line.startswith("#"):
                continue
            for term in prohibited_terms:
                assert term not in clean_line, (
                    f"Phase 8 Boundary Violation: Prohibited ML term '{term}' "
                    f"found at {py_file.name}:{idx}."
                )


def test_synthetic_ground_truth_firewall_isolation():
    """TEST-F34: Verify that app/feature/ contains zero references to synthetic ground-truth labels."""
    feature_dir = Path(__file__).resolve().parent.parent.parent / "app" / "feature"
    assert feature_dir.exists()

    prohibited_ground_truth_tokens = [
        "scenario_id",
        "suspicious_like",
        "behavioral_label",
        "ground_truth.csv",
        "expected_outcome",
    ]

    for py_file in feature_dir.rglob("*.py"):
        code = py_file.read_text(encoding="utf-8")
        for token in prohibited_ground_truth_tokens:
            assert token not in code, (
                f"Ground-Truth Firewall Violation: Prohibited ground-truth token '{token}' "
                f"found in {py_file.name}."
            )


def test_no_conclusion_bearing_feature_names_in_registry():
    """Verify that all approved feature definitions in the closed registry pass naming safety."""
    all_defs = IP_FEATURE_DEFINITIONS + TX_FEATURE_DEFINITIONS + ADDRESS_FEATURE_DEFINITIONS
    assert len(all_defs) >= 45  # 16 + 15 + 16 = 47 approved features

    for fdef in all_defs:
        for pattern in FORBIDDEN_NAME_PATTERNS:
            assert not pattern.match(fdef.name), (
                f"Naming Safety Violation: Approved feature '{fdef.name}' "
                f"matches forbidden conclusion pattern '{pattern.pattern}'."
            )
