"""V1 API Router registration."""

from fastapi import APIRouter
from app.api.v1.cases import router as cases_router
from app.api.v1.health import router as health_router
from app.api.v1.investigations import router as investigations_router
from app.api.v1.pipeline import router as pipeline_router

api_v1_router = APIRouter()

# Register core health & diagnostic endpoints
api_v1_router.include_router(health_router)

# Register Phase 9 & 10 investigative intelligence endpoints
api_v1_router.include_router(investigations_router)

# Register Phase 11 case workspace endpoints
api_v1_router.include_router(cases_router)

# Register Phase 12 pipeline orchestration manifest endpoints
api_v1_router.include_router(pipeline_router)

