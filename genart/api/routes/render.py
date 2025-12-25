"""Render endpoints."""

from fastapi import APIRouter, Query, BackgroundTasks, Header
from typing import Optional
import json
from genart.api.models import RenderRequest, RenderResponse
from genart.api.deps import get_settings, get_repository
from genart.api.workers.runner import execute_render_job
from genart.api.errors import APIError, ErrorCode
from genart.core.registry import get_registry

router = APIRouter()


@router.post("/render", response_model=RenderResponse, dependencies=[])
def render(
    request: RenderRequest,
    mode: str = Query("sync", regex="^(sync|async)$"),
    background_tasks: BackgroundTasks = None,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    """Render a still image."""
    settings = get_settings()
    repo = get_repository()
    
    # Validate dimensions
    if request.width and request.width > settings.max_width:
        raise APIError(
            ErrorCode.INVALID_REQUEST,
            f"Width {request.width} exceeds maximum {settings.max_width}",
            {"max_width": settings.max_width},
            status_code=400,
        )
    if request.height and request.height > settings.max_height:
        raise APIError(
            ErrorCode.INVALID_REQUEST,
            f"Height {request.height} exceeds maximum {settings.max_height}",
            {"max_height": settings.max_height},
            status_code=400,
        )
    
    # Check idempotency
    idempotency_key = request.idempotency_key
    if idempotency_key:
        # Hash idempotency key to find existing job
        key_hash = hashlib.sha256(idempotency_key.encode()).hexdigest()
        # Simplified: would query jobs by idempotency key
        # For now, skip idempotency check
    
    # Create job
    request_dict = request.model_dump(exclude={"idempotency_key"})
    job_id = repo.create_job("render", request_dict)
    
    if mode == "sync":
        # Execute synchronously
        try:
            result = execute_render_job(job_id, request_dict, repo, settings)
            
            return RenderResponse(
                job_id=job_id,
                status="succeeded",
                param_hash=result["param_hash"],
                artifact_id=result["artifact_id"],
                width=result["width"],
                height=result["height"],
            )
        except Exception as e:
            from genart.api.errors import APIError, ErrorCode
            if isinstance(e, APIError):
                raise
            raise APIError(
                ErrorCode.RENDER_FAILED,
                f"Render failed: {str(e)}",
                {"sketch": request.sketch},
                status_code=500,
            )
    else:
        # Execute asynchronously
        background_tasks.add_task(execute_render_job, job_id, request_dict, repo, settings)
        
        return RenderResponse(
            job_id=job_id,
            status="queued",
        )

