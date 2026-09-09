"""Canonical graph serialization and deterministic SHA-256 hashing for Phase 5.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Standard Phrasing:
"Deterministic canonical graph representation with SHA-256 and standard
cryptographic collision resistance."

Critical Invariant:
Identical PostgreSQL evidence/correlation state
    -> Identical canonical graph representation
    -> Identical SHA-256

Volatile operational execution metadata (graph_run UUID, timestamps, duration,
status) is strictly excluded from the canonical representation.
"""

from datetime import datetime
import hashlib
import json
from typing import Any, Dict, Tuple
import uuid
import networkx as nx


def _normalize_val_for_json(val: Any) -> Any:
    """Recursively convert values into deterministic JSON-serializable structures."""
    if isinstance(val, (set, frozenset)):
        return sorted([_normalize_val_for_json(x) for x in val])
    elif isinstance(val, (list, tuple)):
        return [_normalize_val_for_json(x) for x in val]
    elif isinstance(val, dict):
        return {str(k): _normalize_val_for_json(v) for k, v in sorted(val.items())}
    elif isinstance(val, datetime):
        return val.isoformat()
    elif isinstance(val, uuid.UUID):
        return str(val)
    elif hasattr(val, "value"):  # Enums
        return val.value
    return val


def canonicalize_and_hash_graph(graph: nx.MultiDiGraph) -> Tuple[str, str]:
    """Compute the deterministic canonical representation and SHA-256 hash of a graph.
    
    Deterministic canonical graph representation with SHA-256 and standard
    cryptographic collision resistance.
    """
    # 1. Canonicalize nodes sorted by deterministic node_id
    canonical_nodes = []
    for node_id in sorted(graph.nodes()):
        node_data = graph.nodes[node_id]
        clean_attrs = {}
        for k, v in node_data.items():
            if not k.startswith("_"):
                clean_attrs[k] = _normalize_val_for_json(v)
        
        canonical_nodes.append({
            "node_id": node_id,
            "node_type": str(node_data.get("node_type", "")),
            "attributes": clean_attrs,
        })

    # 2. Canonicalize edges sorted by deterministic edge_id
    raw_edges = list(graph.edges(keys=True, data=True))
    # Sort edges strictly by (edge_key, source, target)
    raw_edges.sort(key=lambda e: (str(e[2]), str(e[0]), str(e[1])))

    canonical_edges = []
    for u, v, edge_key, data in raw_edges:
        clean_attrs = {}
        for k, val in data.items():
            if not k.startswith("_"):
                clean_attrs[k] = _normalize_val_for_json(val)

        canonical_edges.append({
            "edge_id": str(edge_key),
            "source": str(u),
            "target": str(v),
            "relationship_type": str(data.get("relationship_type", "")),
            "evidence_class": str(data.get("evidence_class", "")),
            "attributes": clean_attrs,
        })

    # 3. Canonical document representing graph structure and evidence content only
    canonical_doc = {
        "nodes": canonical_nodes,
        "edges": canonical_edges,
    }

    # 4. Strict deterministic JSON serialization (sorted keys, stable compact separators)
    canonical_json = json.dumps(
        canonical_doc, sort_keys=True, separators=(",", ":"), default=str
    )

    # 5. SHA-256 hash computation
    graph_hash = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
    return canonical_json, graph_hash
