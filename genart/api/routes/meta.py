"""Meta-control endpoints."""

from fastapi import APIRouter, HTTPException
from genart.api.models import MetaResolveRequest, MetaResolveResponse
from genart.core.registry import get_registry
from genart.params.schema import get_registry as get_schema_registry
from genart.core.schema_registry import register_sketch_schemas
from genart.meta.resolver import MetaResolver
from genart.meta.control import get_meta_controls

router = APIRouter()


@router.get("/meta/controls")
def list_meta_controls():
    """List available meta-controls."""
    controls = get_meta_controls()
    return {
        name: {
            "description": control.description,
            "affected_paths": list(control.mapping.paths.keys()) if hasattr(control.mapping, 'paths') else [],
        }
        for name, control in controls.items()
    }


@router.get("/meta/controls/{name}")
def get_meta_control(name: str):
    """Get detailed meta-control information."""
    controls = get_meta_controls()
    
    if name not in controls:
        raise HTTPException(status_code=404, detail=f"Meta-control '{name}' not found")
    
    control = controls[name]
    return {
        "name": name,
        "description": control.description,
        "mapping": {
            "paths": list(control.mapping.paths.keys()) if hasattr(control.mapping, 'paths') else [],
        },
    }


@router.post("/meta/resolve", response_model=MetaResolveResponse, dependencies=[])
def resolve_meta(request: MetaResolveRequest):
    """Resolve meta-controls into concrete parameters."""
    from genart.api.errors import APIError, ErrorCode
    
    registry = get_registry()
    registry.discover_builtin()
    
    sketch_info = registry.get(request.sketch)
    if not sketch_info:
        raise APIError(
            ErrorCode.INVALID_SKETCH,
            f"Sketch '{request.sketch}' not found",
            {"available_sketches": registry.list()},
            status_code=400,
        )
    
    schema_registry = get_schema_registry()
    register_sketch_schemas()
    schema = schema_registry.get(request.sketch)
    
    if not schema:
        raise APIError(
            ErrorCode.SCHEMA_VALIDATION_FAILED,
            f"Schema for '{request.sketch}' not found",
            {},
            status_code=404,
        )
    
    resolver = MetaResolver()
    try:
        resolved, provenance = resolver.resolve(
            base_config=request.base_config,
            meta_controls=request.meta,
            schema=schema,
        )
    except Exception as e:
        raise APIError(
            ErrorCode.META_RESOLUTION_CONFLICT,
            f"Meta-control resolution failed: {str(e)}",
            {"sketch": request.sketch},
            status_code=400,
        )
    
    # Compute diff
    from genart.api.db.hashing import canonicalize_json
    base_canonical = canonicalize_json(request.base_config)
    resolved_canonical = canonicalize_json(resolved)
    diff = {
        "base": request.base_config,
        "resolved": resolved,
        "changed_keys": list(set(resolved.keys()) - set(request.base_config.keys())),
    }
    
    return MetaResolveResponse(
        resolved_config=resolved,
        provenance={
            **provenance.to_dict(),
            "diff": diff,
        },
        conflicts=provenance.conflicts,
        warnings=provenance.warnings,
    )

