"""Artifact endpoints."""

from fastapi import APIRouter, HTTPException, Response, Query
from typing import Optional, List
from genart.api.models import ArtifactResponse
from genart.api.deps import get_repository, verify_api_key
from pathlib import Path

router = APIRouter()


@router.get("/artifacts/{artifact_id}", response_model=ArtifactResponse, dependencies=[])
def get_artifact(
    artifact_id: str,
):
    """Get artifact metadata."""
    from genart.api.deps import get_repository
    from genart.api.errors import APIError, ErrorCode
    repo = get_repository()
    artifact = repo.get_artifact(artifact_id)
    
    if not artifact:
        raise APIError(
            ErrorCode.ARTIFACT_NOT_FOUND,
            f"Artifact '{artifact_id}' not found",
            {},
            status_code=404,
        )
    
    return ArtifactResponse(**artifact)


@router.get("/artifacts/{artifact_id}/bytes", dependencies=[])
def get_artifact_bytes(
    artifact_id: str,
):
    """Get artifact file bytes."""
    from genart.api.deps import get_repository
    from genart.api.errors import APIError, ErrorCode
    repo = get_repository()
    artifact = repo.get_artifact(artifact_id)
    
    if not artifact:
        raise APIError(
            ErrorCode.ARTIFACT_NOT_FOUND,
            f"Artifact '{artifact_id}' not found",
            {},
            status_code=404,
        )
    
    path = Path(artifact["path"])
    if not path.exists():
        raise APIError(
            ErrorCode.ARTIFACT_NOT_FOUND,
            f"Artifact file not found at {path}",
            {"artifact_id": artifact_id, "path": str(path)},
            status_code=404,
        )
    
    return Response(
        content=path.read_bytes(),
        media_type=artifact["type"],
    )


@router.get("/artifacts", response_model=List[ArtifactResponse], dependencies=[])
def list_artifacts(
    sketch: Optional[str] = Query(None),
    param_hash: Optional[str] = Query(None),
    since: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
):
    """List artifacts with filters."""
    from genart.api.deps import get_repository
    repo = get_repository()
    artifacts = repo.list_artifacts(
        sketch=sketch,
        param_hash=param_hash,
        since=since,
        limit=limit,
    )
    
    return [ArtifactResponse(**art) for art in artifacts]

