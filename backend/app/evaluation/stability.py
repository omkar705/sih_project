"""Multi-seed model stability distribution analysis for Phase 12 validation harness.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

CRITICAL METHODOLOGICAL STANCE:
Does NOT rely on an arbitrary universal pass/fail threshold.
Quantifies and reports the empirical stability distribution across controlled random seeds.
"""

from itertools import combinations
import math
from typing import Dict, List, Optional, Tuple
import uuid

import numpy as np
from sqlalchemy.orm import Session

from app.db.models.feature import BehavioralFeatureRunModel
from app.evaluation.schemas import SeedStabilityReport
from app.ml.models import MLEntityScope
from app.ml.schemas import MLInferenceRequest, MLTrainingRequest
from app.ml.service import MLService


class ModelStabilityEvaluator:
    """Evaluates Isolation Forest ranking and score stability across random seeds."""

    def __init__(self, session: Session):
        self.session = session
        self.ml_service = MLService(session)

    def evaluate_stability(
        self,
        feature_run_id: Optional[uuid.UUID] = None,
        seeds: Optional[List[int]] = None,
        entity_scope: MLEntityScope = MLEntityScope.TRANSACTION,
    ) -> SeedStabilityReport:
        """Execute multi-seed training and compute stability distribution."""
        controlled_seeds = seeds or [42, 101, 2024, 7, 999]

        # Resolve feature run
        if feature_run_id is None:
            feat_run = (
                self.session.query(BehavioralFeatureRunModel)
                .order_by(BehavioralFeatureRunModel.created_at.desc())
                .first()
            )
            if not feat_run:
                raise ValueError("No behavioral feature run found for stability evaluation.")
            feature_run_id = feat_run.id

        # Collect ranked scores per seed: Dict[seed, Dict[entity_id, score]]
        seed_scores: Dict[int, Dict[str, float]] = {}
        seed_ranked_lists: Dict[int, List[str]] = {}

        for seed in controlled_seeds:
            model_id = f"isoforest_stability_{entity_scope.value.lower()}_{seed}"
            train_req = MLTrainingRequest(
                model_id=model_id,
                entity_scope=entity_scope,
                feature_run_id=feature_run_id,
                random_state=seed,
            )
            train_resp = self.ml_service.train_model(train_req)
            self.session.commit()

            inf_req = MLInferenceRequest(
                model_id=train_resp.model_id,
                model_version=train_resp.model_version,
                feature_run_id=feature_run_id,
            )
            inf_resp = self.ml_service.run_inference(inf_req)
            self.session.commit()

            anomalies = self.ml_service.get_ranked_anomalies(
                inf_resp.inference_run_id, limit=1000
            )

            # Map entity_id -> normalized anomaly score
            scores_map = {
                a.entity_id: float(a.normalized_anomaly_score) for a in anomalies
            }
            # Deterministic sorted entity list
            ranked = sorted(
                scores_map.keys(), key=lambda eid: (-scores_map[eid], eid)
            )

            seed_scores[seed] = scores_map
            seed_ranked_lists[seed] = ranked

        # Pairwise statistics
        all_entities = sorted(list(seed_scores[controlled_seeds[0]].keys()))
        spearman_rhos: List[float] = []
        kendall_taus: List[float] = []
        jaccards_5: List[float] = []
        jaccards_10: List[float] = []
        jaccards_20: List[float] = []

        for s1, s2 in combinations(controlled_seeds, 2):
            scores1 = [seed_scores[s1][e] for e in all_entities]
            scores2 = [seed_scores[s2][e] for e in all_entities]

            rho = self._calculate_spearman(scores1, scores2)
            tau = self._calculate_kendall(scores1, scores2)
            spearman_rhos.append(rho)
            kendall_taus.append(tau)

            list1 = seed_ranked_lists[s1]
            list2 = seed_ranked_lists[s2]
            jaccards_5.append(self._jaccard(list1[:5], list2[:5]))
            jaccards_10.append(self._jaccard(list1[:10], list2[:10]))
            jaccards_20.append(self._jaccard(list1[:20], list2[:20]))

        # Entity-level variation across seeds
        entity_stds: List[float] = []
        rank_displacements: List[int] = []

        for e in all_entities:
            e_scores = [seed_scores[s][e] for s in controlled_seeds]
            entity_stds.append(float(np.std(e_scores)))

            e_ranks = [seed_ranked_lists[s].index(e) for s in controlled_seeds]
            rank_displacements.append(max(e_ranks) - min(e_ranks))

        return SeedStabilityReport(
            tested_seeds=controlled_seeds,
            spearman_rho_mean=round(float(np.mean(spearman_rhos)), 4),
            spearman_rho_std=round(float(np.std(spearman_rhos)), 4),
            spearman_rho_min=round(float(np.min(spearman_rhos)), 4),
            spearman_rho_max=round(float(np.max(spearman_rhos)), 4),
            kendall_tau_mean=round(float(np.mean(kendall_taus)), 4),
            kendall_tau_std=round(float(np.std(kendall_taus)), 4),
            top_k_jaccard_similarity={
                5: round(float(np.mean(jaccards_5)), 4),
                10: round(float(np.mean(jaccards_10)), 4),
                20: round(float(np.mean(jaccards_20)), 4),
            },
            mean_score_variation=round(float(np.mean(entity_stds)), 4),
            max_rank_displacement=int(max(rank_displacements) if rank_displacements else 0),
        )

    def _calculate_spearman(self, x: List[float], y: List[float]) -> float:
        """Compute Spearman rank correlation coefficient."""
        if len(x) < 2:
            return 1.0
        rx = self._rank_vector(x)
        ry = self._rank_vector(y)
        return float(np.corrcoef(rx, ry)[0, 1])

    def _calculate_kendall(self, x: List[float], y: List[float]) -> float:
        """Compute Kendall tau rank correlation."""
        n = len(x)
        if n < 2:
            return 1.0
        concordant = 0
        discordant = 0
        for i in range(n):
            for j in range(i + 1, n):
                dx = x[i] - x[j]
                dy = y[i] - y[j]
                if dx * dy > 0:
                    concordant += 1
                elif dx * dy < 0:
                    discordant += 1
        total_pairs = n * (n - 1) / 2
        return (concordant - discordant) / total_pairs if total_pairs > 0 else 0.0

    def _rank_vector(self, arr: List[float]) -> List[float]:
        """Convert float array to rank array."""
        temp = [(val, idx) for idx, val in enumerate(arr)]
        temp.sort(key=lambda t: t[0])
        ranks = [0.0] * len(arr)
        for rank, (_, idx) in enumerate(temp):
            ranks[idx] = float(rank)
        return ranks

    def _jaccard(self, list_a: List[str], list_b: List[str]) -> float:
        """Compute Jaccard similarity between two lists."""
        set_a = set(list_a)
        set_b = set(list_b)
        union = set_a.union(set_b)
        if not union:
            return 1.0
        return len(set_a.intersection(set_b)) / len(union)
