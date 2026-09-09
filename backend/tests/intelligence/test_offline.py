"""Strict offline and security validation tests for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifies that Phase 9 intelligence and API code contain zero external network
calls or un-isolated socket libraries.
"""

import ast
from pathlib import Path
import pytest


def test_phase9_strict_offline_ast_audit():
    """Verify zero external networking or socket libraries in Phase 9 intelligence and API modules."""
    base_dir = Path(__file__).resolve().parent.parent.parent / "app"
    intel_dir = base_dir / "intelligence"
    api_file = base_dir / "api" / "v1" / "investigations.py"

    prohibited_network_modules = [
        "requests",
        "urllib.request",
        "urllib3",
        "httpx",
        "aiohttp",
        "socket",
        "websockets",
    ]

    files_to_check = list(intel_dir.rglob("*.py")) + [api_file]

    for py_file in files_to_check:
        code = py_file.read_text(encoding="utf-8")
        tree = ast.parse(code, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for prohibited in prohibited_network_modules:
                        assert alias.name != prohibited and not alias.name.startswith(f"{prohibited}."), (
                            f"Offline Violation: prohibited import '{alias.name}' at {py_file.name}:{node.lineno}"
                        )
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    for prohibited in prohibited_network_modules:
                        assert node.module != prohibited and not node.module.startswith(f"{prohibited}."), (
                            f"Offline Violation: prohibited import from '{node.module}' at {py_file.name}:{node.lineno}"
                        )
