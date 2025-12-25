"""Sketch discovery endpoints."""

from fastapi import APIRouter
from typing import List
from genart.api.models import SketchInfo
from genart.core.registry import get_registry
from genart.params.schema import get_registry as get_schema_registry
from genart.core.schema_registry import register_sketch_schemas

router = APIRouter()


@router.get("/sketches", response_model=List[SketchInfo])
def list_sketches():
    """List available sketches."""
    registry = get_registry()
    registry.discover_builtin()
    
    schema_registry = get_schema_registry()
    register_sketch_schemas()
    
    sketches = []
    for sketch_name in registry.list():
        sketch_info = registry.get(sketch_name)
        if not sketch_info:
            continue
        
        has_schema = schema_registry.get(sketch_name) is not None
        has_presets = sketch_info.presets_func is not None
        
        # Determine if it's a mashup (in mashups directory)
        is_mashup = "mashup" in sketch_name or sketch_name in [
            "striped_worms_eating_boxes",
            "cosmic_venation_tiles",
            "attractor_calligraphy",
            "slime_on_sdf",
            "bureaucratic_growth_forms",
            "ritual_diagrams",
        ]
        
        sketch_data = {
            "name": sketch_name,
            "has_schema": has_schema,
            "has_presets": has_presets,
        }
        
        # Add tags for filtering
        if is_mashup:
            sketch_data["tags"] = ["mashup"]
        else:
            sketch_data["tags"] = ["base"]
        
        sketches.append(SketchInfo(**sketch_data))
    
    return sketches


@router.get("/sketches/{name}/schema")
def get_schema(name: str):
    """Get sketch schema."""
    registry = get_registry()
    registry.discover_builtin()
    
    sketch_info = registry.get(name)
    if not sketch_info:
        raise HTTPException(status_code=404, detail=f"Sketch '{name}' not found")
    
    schema_registry = get_schema_registry()
    register_sketch_schemas()
    schema = schema_registry.get(name)
    
    if not schema:
        raise HTTPException(status_code=404, detail=f"Schema for '{name}' not found")
    
    # Export schema as JSON
    from genart.params.export import export_schema_json
    return export_schema_json(schema)


@router.get("/sketches/{name}/presets")
def get_presets(name: str):
    """Get sketch presets."""
    registry = get_registry()
    registry.discover_builtin()
    
    sketch_info = registry.get(name)
    if not sketch_info:
        raise HTTPException(status_code=404, detail=f"Sketch '{name}' not found")
    
    if not sketch_info.presets_func:
        return {}
    
    return sketch_info.presets_func()

