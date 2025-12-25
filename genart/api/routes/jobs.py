"""Job endpoints."""

from fastapi import APIRouter, HTTPException
from genart.api.models import JobResponse
from genart.api.deps import get_repository, verify_api_key
import json

router = APIRouter()


@router.get("/jobs/{job_id}", response_model=JobResponse, dependencies=[])
def get_job(
    job_id: str,
):
    """Get job status."""
    from genart.api.deps import get_repository
    from genart.api.errors import APIError, ErrorCode
    repo = get_repository()
    job = repo.get_job(job_id)
    
    if not job:
        raise APIError(
            ErrorCode.JOB_NOT_FOUND,
            f"Job '{job_id}' not found",
            {},
            status_code=404,
        )
    
    result = None
    if job["result_json"]:
        result = json.loads(job["result_json"])
    
    return JobResponse(
        id=job["id"],
        kind=job["kind"],
        status=job["status"],
        created_at=job["created_at"],
        started_at=job.get("started_at"),
        finished_at=job.get("finished_at"),
        result=result,
        error=job.get("error"),
        param_hash=job.get("param_hash"),
        artifact_id=job.get("artifact_id"),
    )

