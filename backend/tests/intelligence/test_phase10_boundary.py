"""Strict boundary verification tests for Phase 10 isolation.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifies that Phase 9 backend does NOT implement Phase 10 functionality:
- Zero Cytoscape.js visual components or layout engines
- Zero case management or investigator notes models
- Zero cross-case link analysis
"""

import ast
from pathlib import Path
import pytest


def test_phase10_boundary_no_cytoscape_or_ui_rendering():
    """Verify backend has zero Cytoscape.js rendering or UI layout code."""
    base_dir = Path(__file__).resolve().parent.parent.parent / "app"
    intel_dir = base_dir / "intelligence"
    api_file = base_dir / "api" / "v1" / "investigations.py"

    prohibited_ui_tokens = [
        "cytoscape.js",
        "cose-bilkent",
        "dagre",
        "cola",
        "react-dom",
        "case_notes",
        "investigator_notes",
        "case_management",
        "cross_case",
    ]

    files_to_check = list(intel_dir.rglob("*.py")) + [api_file]

    for py_file in files_to_check:
        code = py_file.read_text(encoding="utf-8").lower()
        for token in prohibited_ui_tokens:
            assert token not in code, (
                f"Phase 10 Boundary Violation: token '{token}' found in {py_file.name}"
            )


def test_phase10_boundary_graph_endpoint_is_pure_json_data():
    """Verify that graph endpoint returns structured data and does not contain UI rendering code."""
    from app.intelligence.schemas import GraphNeighborhoodResponse

    fields = GraphNeighborhoodResponse.model_fields
    assert "nodes" in fields
    assert "edges" in fields
    assert "hops" in fields
    # Does not have layout, style, or render functions
    assert "layout" not in fields
    assert "stylesheet" not in fields
