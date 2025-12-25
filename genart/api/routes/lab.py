"""Lab endpoints for artifact exploration."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from genart.interpret.steering import derive_meta_from_artifact, explain_steering
from genart.api.db.repo import Repository
from genart.api.deps import get_repository
from genart.api.settings import APISettings

router = APIRouter(prefix="/lab", tags=["lab"])


class LikeRequest(BaseModel):
    """More like this request."""
    artifact_id: str
    intent: Optional[str] = None


class LikeResponse(BaseModel):
    """More like this response."""
    new_meta: Dict[str, float]
    explanation: Dict[str, Any]


@router.post("/like", response_model=LikeResponse)
def lab_like(request: LikeRequest) -> LikeResponse:
    """Generate new artifacts 'like' an existing one, with optional steering."""
    repo = get_repository()
    
    try:
        # Derive new meta-controls
        new_meta = derive_meta_from_artifact(request.artifact_id, repo, request.intent)
        
        # Get explanation if intent provided
        explanation = {}
        if request.intent:
            explanation = explain_steering(request.artifact_id, request.intent, repo)
        
        return LikeResponse(
            new_meta=new_meta,
            explanation=explanation,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Steering error: {str(e)}")

