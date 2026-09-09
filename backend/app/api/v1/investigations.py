"""FastAPI investigation endpoints for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Prefix: /api/v1/investigations
"""

from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.intelligence.schemas import (
    CreatePriorityRunRequest,
    EntityIntelligenceResponse,
    EntityPriorityDetailResponse,
    EntitySearchResponse,
    GraphNeighborhoodResponse,
    GraphPathResponse,
    InvestigativeExplanationResponse,
    PrioritiesListResponse,
    PriorityRunResponse,
    PriorityRunsListResponse,
    TimelineResponse,
)
from app.intelligence.service import InvestigativeIntelligenceService

router = APIRouter(prefix="/investigations", tags=["Investigative Intelligence"])


# =============================================================================
# Priority Listing & Entity Details
# =============================================================================

@router.get(
    "/priorities",
    response_model=PrioritiesListResponse,
    summary="List prioritized entities",
    description="Retrieve paginated list of prioritized entities sorted deterministically by priority_score DESC, entity_id ASC.",
)
def list_priorities(
    entity_type: Optional[str] = Query(
        None, description="Filter by entity scope: IP, TRANSACTION, ADDRESS"
    ),
    priority_band: Optional[str] = Query(
        None, description="Filter by priority band: LOW, MEDIUM, HIGH, CRITICAL"
    ),
    min_score: Optional[float] = Query(None, ge=0.0, le=100.0),
    max_score: Optional[float] = Query(None, ge=0.0, le=100.0),
    run_id: Optional[uuid.UUID] = Query(
        None, description="Run ID (defaults to latest completed run)"
    ),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> PrioritiesListResponse:
    """List prioritized entities with filters."""
    service = InvestigativeIntelligenceService(db)
    return service.list_priorities(
        run_id=run_id,
        entity_type=entity_type,
        priority_band=priority_band,
        min_score=min_score,
        max_score=max_score,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/priorities/{entity_type}/{entity_id}",
    response_model=EntityPriorityDetailResponse,
    summary="Get consolidated priority details for entity",
)
def get_entity_priority(
    entity_type: str,
    entity_id: str,
    run_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
) -> EntityPriorityDetailResponse:
    """Get priority details for a specific entity."""
    service = InvestigativeIntelligenceService(db)
    result = service.get_entity_priority(entity_type, entity_id, run_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Priority evaluation for {entity_type}:{entity_id} not found",
        )
    return result


@router.get(
    "/entities/{entity_type}/{entity_id}",
    response_model=EntityIntelligenceResponse,
    summary="Get deep consolidated entity intelligence",
)
def get_entity_intelligence(
    entity_type: str,
    entity_id: str,
    run_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
) -> EntityIntelligenceResponse:
    """Get deep consolidated entity intelligence across all upstream phases."""
    service = InvestigativeIntelligenceService(db)
    return service.get_entity_intelligence(entity_type, entity_id, run_id)


@router.get(
    "/entities/{entity_type}/{entity_id}/explanations",
    response_model=InvestigativeExplanationResponse,
    summary="Get math-grounded 7-point explanation for entity",
)
def get_entity_explanation(
    entity_type: str,
    entity_id: str,
    run_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
) -> InvestigativeExplanationResponse:
    """Get forensic 7-point explanation for an entity."""
    service = InvestigativeIntelligenceService(db)
    result = service.get_entity_explanation(entity_type, entity_id, run_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Explanation for {entity_type}:{entity_id} not found",
        )
    return result


@router.get(
    "/entities/{entity_type}/{entity_id}/graph",
    response_model=GraphNeighborhoodResponse,
    summary="Get graph neighborhood dataset for Phase 10 visualization",
)
def get_entity_graph(
    entity_type: str,
    entity_id: str,
    hops: int = Query(1, ge=1, le=2),
    db: Session = Depends(get_db),
) -> GraphNeighborhoodResponse:
    """Get structured graph neighborhood for future Phase 10 Cytoscape consumption."""
    service = InvestigativeIntelligenceService(db)
    return service.get_entity_graph(entity_type, entity_id, hops)


@router.get(
    "/entities/{entity_type}/{entity_id}/timeline",
    response_model=TimelineResponse,
    summary="Get chronological event timeline for entity",
)
def get_entity_timeline(
    entity_type: str,
    entity_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> TimelineResponse:
    """Get chronological event timeline combining observations, transactions, and temporal findings."""
    service = InvestigativeIntelligenceService(db)
    return service.get_entity_timeline(entity_type, entity_id, limit, offset)


@router.get(
    "/paths",
    response_model=GraphPathResponse,
    summary="Investigate bounded relationship path between two entities",
    description="Find deterministic evidence-backed path connecting source and target entities.",
)
def get_investigation_path(
    source_type: str = Query(..., description="Source entity type (IP, TRANSACTION, ADDRESS)"),
    source_id: str = Query(..., description="Source entity ID"),
    target_type: str = Query(..., description="Target entity type (IP, TRANSACTION, ADDRESS)"),
    target_id: str = Query(..., description="Target entity ID"),
    max_hops: int = Query(4, ge=1, le=6, description="Maximum BFS search depth"),
    db: Session = Depends(get_db),
) -> GraphPathResponse:
    """Find bounded evidence relationship path between two graph entities."""
    service = InvestigativeIntelligenceService(db)
    return service.get_graph_path(
        source_type=source_type,
        source_id=source_id,
        target_type=target_type,
        target_id=target_id,
        max_hops=max_hops,
    )


@router.get(
    "/search",
    response_model=EntitySearchResponse,
    summary="Fast search across graph entities",
    description="Search by IP, TXID, or Bitcoin address with deterministic priority enrichment.",
)
def search_entities(
    query: str = Query(..., min_length=1, max_length=128, description="Search term (IP, TXID, or address)"),
    limit: int = Query(15, ge=1, le=50),
    db: Session = Depends(get_db),
) -> EntitySearchResponse:
    """Deterministic fast search across graph entities."""
    service = InvestigativeIntelligenceService(db)
    return service.search_entities(query=query, limit=limit)


# =============================================================================
# Run Management
# =============================================================================

@router.get(
    "/runs",
    response_model=PriorityRunsListResponse,
    summary="List historical intelligence runs",
)
def list_priority_runs(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> PriorityRunsListResponse:
    """List historical intelligence runs with pagination."""
    service = InvestigativeIntelligenceService(db)
    return service.list_runs(limit, offset)


@router.get(
    "/runs/{run_id}",
    response_model=PriorityRunResponse,
    summary="Get intelligence run details",
)
def get_priority_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> PriorityRunResponse:
    """Get priority run details by UUID."""
    service = InvestigativeIntelligenceService(db)
    result = service.get_run(run_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found",
        )
    return result


@router.post(
    "/runs",
    response_model=PriorityRunResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute investigative intelligence run",
    description="Trigger a new Evidence Fusion & Investigative Priority evaluation run.",
)
def trigger_priority_run(
    request: CreatePriorityRunRequest,
    db: Session = Depends(get_db),
) -> PriorityRunResponse:
    """Trigger a new evidence fusion and investigative priority run."""
    service = InvestigativeIntelligenceService(db)
    return service.run_intelligence_pipeline(
        feature_run_id=request.feature_run_id,
        inference_run_id=request.inference_run_id,
        temporal_run_id=request.temporal_run_id,
        correlation_run_id=request.correlation_run_id,
        custom_parameters=request.parameters,
    )
