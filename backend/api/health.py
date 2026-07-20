"""
health.py

Implements GET /health - a simple endpoint to verify the API is running
and to expose basic application metadata (name, version, environment).
Useful for uptime checks, frontend connectivity checks, and deployment
verification.
"""

from fastapi import APIRouter

from config import settings
from models.schemas import HealthResponse
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Return the current application status and metadata."""
    logger.debug("Health check requested")
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )
