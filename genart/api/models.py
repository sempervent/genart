"""Pydantic models for API requests and responses."""

from typing import Dict, Any, Optional, List, Union
from pydantic import BaseModel, Field
import uuid


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "ok"
    version: str
    db: str = "ok"


class SketchInfo(BaseModel):
    """Sketch information."""
    name: str
    has_schema: bool = False
    has_presets: bool = False


class RenderRequest(BaseModel):
    """Render request."""
    sketch: str
    seed: Optional[Union[int, str]] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    meta: Optional[Dict[str, float]] = None
    intent: Optional[str] = None  # Natural language intent
    width: Optional[int] = None
    height: Optional[int] = None
    format: str = "png"
    idempotency_key: Optional[str] = None
    seed_policy: str = "explicit"  # "explicit", "derived", or "random"


class RenderResponse(BaseModel):
    """Render response."""
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str
    status: str
    param_hash: Optional[str] = None
    artifact_id: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None


class ComposeCheckRequest(BaseModel):
    """Compose check request."""
    recipe_yaml: Optional[str] = None
    recipe: Optional[Dict[str, Any]] = None
    policy: Optional[str] = None


class ComposeCheckResponse(BaseModel):
    """Compose check response."""
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    has_errors: bool
    has_warnings: bool
    issues: List[Dict[str, Any]] = Field(default_factory=list)
    provenance_deltas: List[Dict[str, Any]] = Field(default_factory=list)


class ComposeRenderRequest(BaseModel):
    """Compose render request."""
    recipe_yaml: Optional[str] = None
    recipe: Optional[Dict[str, Any]] = None
    idempotency_key: Optional[str] = None


class ComposeRenderResponse(BaseModel):
    """Compose render response."""
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str
    status: str
    param_hash: Optional[str] = None
    artifact_id: Optional[str] = None


class JobResponse(BaseModel):
    """Job status response."""
    id: str
    kind: str
    status: str
    created_at: str
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    param_hash: Optional[str] = None
    artifact_id: Optional[str] = None


class ArtifactResponse(BaseModel):
    """Artifact metadata response."""
    id: str
    type: str
    path: str
    sha256: str
    width: Optional[int] = None
    height: Optional[int] = None
    created_at: str


class MetaResolveRequest(BaseModel):
    """Meta-control resolution request."""
    sketch: str
    base_config: Dict[str, Any]
    meta: Dict[str, float]
    seed: Optional[int] = None


class MetaResolveResponse(BaseModel):
    """Meta-control resolution response."""
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    resolved_config: Dict[str, Any]
    provenance: Dict[str, Any]
    conflicts: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

