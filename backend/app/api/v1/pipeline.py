"""Read-only API endpoints for inspecting Phase 12 Pipeline Run Manifests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException, status

from app.pipeline.contracts import PipelineRunManifest

router = APIRouter(prefix="/pipeline", tags=["Pipeline Orchestration"])

MANIFEST_DIR = Path("data/evaluation/manifests")


@router.get(
    "/runs",
    response_model=List[Dict[str, Any]],
    summary="List available pipeline run manifests",
)
def list_pipeline_runs() -> List[Dict[str, Any]]:
    """List summary metadata for all completed pipeline runs."""
    if not MANIFEST_DIR.exists():
        return []

    summaries = []
    for f in sorted(MANIFEST_DIR.glob("*.json"), reverse=True):
        try:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                summaries.append(
                    {
                        "pipeline_run_id": data.get("pipeline_run_id"),
                        "dataset_name": data.get("dataset_name"),
                        "overall_status": data.get("overall_status"),
                        "total_duration_seconds": data.get("total_duration_seconds"),
                        "start_time": data.get("start_time"),
                        "end_time": data.get("end_time"),
                    }
                )
        except Exception:
            continue
    return summaries


@router.get(
    "/runs/{pipeline_run_id}",
    response_model=PipelineRunManifest,
    summary="Retrieve full audit manifest for a pipeline run",
)
def get_pipeline_run(pipeline_run_id: str) -> PipelineRunManifest:
    """Get the full machine-readable execution manifest for a pipeline run."""
    target = MANIFEST_DIR / f"{pipeline_run_id}.json"
    if not target.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Pipeline run manifest {pipeline_run_id} not found.",
        )
    try:
        with open(target, "r", encoding="utf-8") as fp:
            data = json.load(fp)
            return PipelineRunManifest(**data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read pipeline manifest: {str(e)}",
        )
