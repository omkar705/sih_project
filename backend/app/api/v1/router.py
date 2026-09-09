"""V1 API Router registration."""

from fastapi import APIRouter
from app.api.v1.health import router as health_router

api_v1_router = APIRouter()

# Register core health & diagnostic endpoints
api_v1_router.include_router(health_router)

# Future phase routers (ingestion, correlation, graph, ML, leads) will be registered here
