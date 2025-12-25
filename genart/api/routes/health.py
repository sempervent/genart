"""Health check endpoint."""

from fastapi import APIRouter
from genart.api.models import HealthResponse
from genart.api.deps import get_settings, get_repository
from genart.api import __version__

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check(
    settings = None,
    repo = None,
):
    """Health check endpoint."""
    # Check database
    db_status = "ok"
    try:
        repo = get_repository()
        repo.conn.execute("SELECT 1")
    except Exception:
        db_status = "error"
    
    return HealthResponse(
        status="ok",
        version=__version__,
        db=db_status,
    )

