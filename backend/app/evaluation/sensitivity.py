"""Parameter sensitivity analysis for Phase 12 validation harness.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

CRITICAL OPERATIONAL BOUNDARY:
Phase 10 Graph API strictly limits neighborhood expansion to hops <= 2.
Operational sensitivity is evaluated strictly within [1, 2].
Any evaluation beyond 2 hops is labeled explicitly as:
'Offline analytical scalability experiment — outside the operational Phase 10 API bound.'
"""

import time
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from app.db.models.intelligence import (
    InvestigativePriorityModel,
    InvestigativePriorityRunModel,
)
from app.evaluation.ground_truth import GroundTruthLoader
from app.evaluation.metrics import ScientificMetricsCalculator
from app.evaluation.schemas import SensitivityReport, SensitivityResultItem
from app.graph.builder import EvidenceGraphBuilder


class SensitivityAnalyzer:
    """Evaluates operational trade-offs across parameter sweeps without altering production defaults."""

    def __init__(self, session: Session, ground_truth: GroundTruthLoader):
        self.session = session
        self.gt = ground_truth
        self.metrics_calc = ScientificMetricsCalculator(ground_truth)

    def run_full_sensitivity_sweep(
        self,
        priority_run_id: Optional[uuid.UUID] = None,
    ) -> SensitivityReport:
        """Execute complete suite of operational parameter sweeps."""
        sweeps: Dict[str, List[SensitivityResultItem]] = {}

        # 1. Operational Priority Threshold Sweep
        sweeps["priority_threshold"] = self.sweep_priority_threshold(priority_run_id)

        # 2. Top-K Cutoff Sweep
        sweeps["top_k_cutoff"] = self.sweep_top_k(priority_run_id)

        # 3. Operational Graph Hop Sensitivity (Bounded: hops <= 2)
        sweeps["graph_hops_operational"] = self.sweep_graph_hops_operational()

        # 4. Offline Graph Scalability (hops = [3, 4] labeled outside API bound)
        sweeps["graph_hops_offline_scalability"] = self.sweep_graph_hops_offline()

        return SensitivityReport(parameter_sweeps=sweeps)

    def sweep_priority_threshold(
        self, priority_run_id: Optional[uuid.UUID] = None
    ) -> List[SensitivityResultItem]:
        """Sweep decision threshold from 40.0 to 80.0."""
        scores = self._get_priority_scores(priority_run_id)
        results = []
        thresholds = [40.0, 50.0, 60.0, 70.0, 80.0]

        for th in thresholds:
            _, cm, _ = self.metrics_calc.evaluate_ranked_entities(
                scores, operational_threshold=th
            )
            flagged = sum(1 for _, s in scores if s >= th)
            results.append(
                SensitivityResultItem(
                    parameter_name="priority_threshold",
                    parameter_value=th,
                    metrics={
                        "fpr": cm.fpr_at_default_threshold,
                        "fnr": cm.fnr_at_default_threshold,
                        "flagged_entities": float(flagged),
                    },
                    trade_off_observation=(
                        f"At threshold {th}, flagged {flagged} entities with FPR={cm.fpr_at_default_threshold} "
                        f"and FNR={cm.fnr_at_default_threshold}."
                    ),
                )
            )
        return results

    def sweep_top_k(
        self, priority_run_id: Optional[uuid.UUID] = None
    ) -> List[SensitivityResultItem]:
        """Sweep queue size K across [5, 10, 15, 20, 30, 50]."""
        scores = self._get_priority_scores(priority_run_id)
        results = []
        k_values = [5, 10, 15, 20, 30, 50]

        rm, _, _ = self.metrics_calc.evaluate_ranked_entities(
            scores, k_values=k_values
        )

        for k in k_values:
            p = rm.precision_at_k.get(k, 0.0)
            r = rm.recall_at_k.get(k, 0.0)
            yield_k = rm.top_k_yield.get(k, 0)
            results.append(
                SensitivityResultItem(
                    parameter_name="top_k_cutoff",
                    parameter_value=k,
                    metrics={
                        "precision_at_k": p,
                        "recall_at_k": r,
                        "top_k_yield": float(yield_k),
                    },
                    trade_off_observation=(
                        f"Queue capacity K={k} surfaces {yield_k} verified leads (Precision={p}, Recall={r})."
                    ),
                )
            )
        return results

    def sweep_graph_hops_operational(self) -> List[SensitivityResultItem]:
        """Evaluate operational graph expansion strictly within hops in [1, 2]."""
        results = []
        builder = EvidenceGraphBuilder()
        proj = builder.build_projection(self.session)
        graph = proj.graph

        nodes = list(graph.nodes())
        sample_node = nodes[0] if nodes else None

        for hops in [1, 2]:
            t0 = time.perf_counter()
            subgraph_nodes = 0
            subgraph_edges = 0

            if sample_node is not None:
                # Bounded BFS
                visited = {sample_node}
                current_layer = {sample_node}
                for _ in range(hops):
                    next_layer = set()
                    for n in current_layer:
                        for nbr in graph.neighbors(n):
                            if nbr not in visited:
                                visited.add(nbr)
                                next_layer.add(nbr)
                    current_layer = next_layer

                subg = graph.subgraph(visited)
                subgraph_nodes = subg.number_of_nodes()
                subgraph_edges = subg.number_of_edges()

            elapsed_ms = (time.perf_counter() - t0) * 1000.0

            results.append(
                SensitivityResultItem(
                    parameter_name="graph_hops_operational",
                    parameter_value=hops,
                    metrics={
                        "expansion_ms": round(elapsed_ms, 2),
                        "subgraph_nodes": float(subgraph_nodes),
                        "subgraph_edges": float(subgraph_edges),
                    },
                    trade_off_observation=(
                        f"Operational {hops}-hop expansion completed in {round(elapsed_ms, 2)}ms "
                        f"yielding {subgraph_nodes} nodes and {subgraph_edges} edges."
                    ),
                )
            )
        return results

    def sweep_graph_hops_offline(self) -> List[SensitivityResultItem]:
        """Evaluate offline scalability at hops in [3, 4] (outside operational API)."""
        results = []
        builder = EvidenceGraphBuilder()
        proj = builder.build_projection(self.session)
        graph = proj.graph

        nodes = list(graph.nodes())
        sample_node = nodes[0] if nodes else None

        for hops in [3, 4]:
            t0 = time.perf_counter()
            subgraph_nodes = 0
            subgraph_edges = 0

            if sample_node is not None:
                visited = {sample_node}
                current_layer = {sample_node}
                for _ in range(hops):
                    next_layer = set()
                    for n in current_layer:
                        for nbr in graph.neighbors(n):
                            if nbr not in visited:
                                visited.add(nbr)
                                next_layer.add(nbr)
                    current_layer = next_layer

                subg = graph.subgraph(visited)
                subgraph_nodes = subg.number_of_nodes()
                subgraph_edges = subg.number_of_edges()

            elapsed_ms = (time.perf_counter() - t0) * 1000.0

            results.append(
                SensitivityResultItem(
                    parameter_name="graph_hops_offline_scalability",
                    parameter_value=hops,
                    metrics={
                        "expansion_ms": round(elapsed_ms, 2),
                        "subgraph_nodes": float(subgraph_nodes),
                        "subgraph_edges": float(subgraph_edges),
                    },
                    trade_off_observation=(
                        f"Offline analytical scalability experiment — outside the operational Phase 10 API bound: "
                        f"{hops}-hop expansion reached {subgraph_nodes} nodes in {round(elapsed_ms, 2)}ms."
                    ),
                )
            )
        return results

    def _get_priority_scores(
        self, priority_run_id: Optional[uuid.UUID] = None
    ) -> List[Tuple[str, float]]:
        """Fetch entity priority scores for target run."""
        q = self.session.query(InvestigativePriorityModel)
        if priority_run_id:
            q = q.filter_by(priority_run_id=priority_run_id)
        priorities = q.all()
        return [(p.entity_id, float(p.priority_score)) for p in priorities]
