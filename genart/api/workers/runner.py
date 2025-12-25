"""Job execution workers."""

import secrets
import hashlib
import json
from pathlib import Path
from typing import Dict, Any, Optional
import numpy as np
from PIL import Image
import io

from genart.core.registry import get_registry
from genart.core.ctx import RenderContext
from genart.core.rng import RNG
from genart.core.config import Quality
from genart.api.db.repo import Repository
from genart.api.db.hashing import compute_param_hash, compute_artifact_hash
from genart.api.db.paths import get_artifact_path, ensure_artifacts_dir, get_provenance_path
from genart.api.settings import APISettings
from genart.meta.resolver import MetaResolver
from genart.params.schema import get_registry as get_schema_registry
from genart.core.schema_registry import register_sketch_schemas
from genart.interpret.parser import IntentParser


def resolve_seed(
    seed: Optional[int],
    seed_policy: str,
    request_hash: str,
) -> tuple[int, bool]:
    """Resolve seed deterministically.
    
    Args:
        seed: Explicit seed (optional)
        seed_policy: "explicit", "derived", or "random"
        request_hash: Hash of request for derived seeds
        
    Returns:
        Tuple of (resolved_seed, was_random)
    """
    if seed_policy == "explicit":
        if seed is None:
            raise ValueError("seed_policy='explicit' requires seed to be provided")
        return int(seed), False
    
    if seed_policy == "derived":
        # Derive seed from request hash (deterministic)
        # Use first 8 hex chars of hash, modulo 2^31
        derived_seed = int(request_hash[:8], 16) % (2**31)
        return derived_seed, False
    
    if seed_policy == "random":
        # Generate cryptographically random seed
        # This will be stored in provenance for replay
        random_seed = secrets.randbelow(2**31)
        return random_seed, True
    
    raise ValueError(f"Invalid seed_policy: {seed_policy}")


def execute_render_job(
    job_id: str,
    request: Dict[str, Any],
    repo: Repository,
    settings: APISettings,
) -> Dict[str, Any]:
    """Execute a render job.
    
    Args:
        job_id: Job ID
        request: Render request data
        repo: Repository
        settings: API settings
        
    Returns:
        Result dictionary with artifact_id, param_hash, etc.
    """
    try:
        repo.update_job(job_id, "running")
        
        # Get sketch
        registry = get_registry()
        registry.discover_builtin()
        
        sketch_name = request["sketch"]
        sketch_info = registry.get(sketch_name)
        if not sketch_info:
            raise ValueError(f"Sketch '{sketch_name}' not found")
        
        # Parse intent if provided
        intent_meta = {}
        intent_text = request.get("intent")
        intent_explanation = None
        if intent_text:
            parser = IntentParser()
            intent_result = parser.parse(intent_text)
            intent_meta = intent_result.meta
            intent_explanation = intent_result.explanation
        
        # Merge meta-controls: explicit > intent > defaults
        explicit_meta = request.get("meta")
        meta = {}
        if intent_meta:
            meta.update(intent_meta)
        if explicit_meta:
            meta.update(explicit_meta)  # Explicit overrides intent
        
        # Canonicalize request for hashing
        request_canonical = {
            "sketch": request["sketch"],
            "config": request.get("config", {}),
            "meta": meta if meta else None,
            "intent": intent_text,  # Include intent in hash
            "width": request.get("width"),
            "height": request.get("height"),
        }
        request_hash = hashlib.sha256(json.dumps(request_canonical, sort_keys=True).encode()).hexdigest()
        
        # Resolve seed
        seed, was_random = resolve_seed(
            request.get("seed"),
            request.get("seed_policy", "explicit"),
            request_hash,
        )
        
        # Get config
        base_config = request.get("config", {}).copy()
        
        # Apply meta-controls if provided
        if meta:
            schema_registry = get_schema_registry()
            register_sketch_schemas()
            schema = schema_registry.get(sketch_name)
            
            if schema:
                resolver = MetaResolver()
                try:
                    base_config, provenance_obj = resolver.resolve(
                        base_config=base_config,
                        meta_controls=meta,
                        schema=schema,
                    )
                    # Store intent in provenance
                    if intent_text:
                        provenance_obj.intent_text = intent_text
                        provenance_obj.intent_explanation = intent_explanation
                    # Store resolved seed in provenance if random
                    if was_random:
                        provenance_obj.warnings.append(f"Random seed generated: {seed}")
                except Exception as e:
                    from genart.api.errors import APIError, ErrorCode
                    raise APIError(
                        ErrorCode.META_RESOLUTION_CONFLICT,
                        f"Meta-control resolution failed: {str(e)}",
                        {"sketch": sketch_name},
                    )
        
        # Validate config
        try:
            config_obj = sketch_info.config_class(**base_config)
        except Exception as e:
            raise APIError(
                ErrorCode.SCHEMA_VALIDATION_FAILED,
                f"Config validation failed: {str(e)}",
                {"sketch": sketch_name, "config": base_config},
            )
        config_obj.seed = seed
        config_obj.width = request.get("width", 1920)
        config_obj.height = request.get("height", 1080)
        
        # Render
        rng = RNG(seed)
        ctx = RenderContext(
            rng=rng,
            width=config_obj.width,
            height=config_obj.height,
            quality=Quality(mode="final", supersample=2),
        )
        
        result = sketch_info.render_func(config_obj, ctx)
        
        # Compute hashes
        param_hash = compute_param_hash(
            sketch=sketch_name,
            config=base_config,
            seed=seed,
            width=config_obj.width,
            height=config_obj.height,
            meta=meta,
        )
        
        # Convert image to PNG bytes
        image = Image.fromarray(result.image)
        png_bytes = io.BytesIO()
        image.save(png_bytes, format="PNG")
        png_data = png_bytes.getvalue()
        
        artifact_hash = compute_artifact_hash(png_data)
        
        # Check if artifact already exists
        existing = repo.find_artifact_by_hash(artifact_hash)
        if existing:
            artifact_id = existing["id"]
        else:
            # Save artifact
            ensure_artifacts_dir(settings.artifacts_dir)
            artifact_path = get_artifact_path(artifact_hash, settings.artifacts_dir)
            artifact_path.write_bytes(png_data)
            
            # Save provenance sidecar
            provenance_path = get_provenance_path(artifact_path)
            provenance_path.write_text(json.dumps(result.metadata, indent=2))
            
            # Create artifact record
            artifact_id = repo.create_artifact(
                sha256=artifact_hash,
                path=artifact_path,
                width=config_obj.width,
                height=config_obj.height,
            )
        
        # Create provenance record
        repo.create_provenance(job_id, result.metadata)
        
        # Update job
        repo.update_job(
            job_id,
            "succeeded",
            result_json={
                "artifact_id": artifact_id,
                "param_hash": param_hash,
                "width": config_obj.width,
                "height": config_obj.height,
            },
            artifact_id=artifact_id,
        )
        
        return {
            "artifact_id": artifact_id,
            "param_hash": param_hash,
            "width": config_obj.width,
            "height": config_obj.height,
        }
    
    except Exception as e:
        repo.update_job(job_id, "failed", error=str(e))
        raise


def execute_compose_render_job(
    job_id: str,
    request: Dict[str, Any],
    repo: Repository,
    settings: APISettings,
) -> Dict[str, Any]:
    """Execute a compose render job.
    
    Args:
        job_id: Job ID
        request: Compose render request data
        repo: Repository
        settings: API settings
        
    Returns:
        Result dictionary with artifact_id, param_hash, etc.
    """
    try:
        repo.update_job(job_id, "running")
        
        # Load recipe
        from genart.compose.recipe import Recipe
        import yaml
        
        if request.get("recipe_yaml"):
            recipe_data = yaml.safe_load(request["recipe_yaml"])
        elif request.get("recipe"):
            recipe_data = request["recipe"]
        else:
            raise ValueError("Either recipe_yaml or recipe must be provided")
        
        recipe = Recipe(**recipe_data)
        
        # Execute recipe
        from genart.compose.runner import RecipeRunner
        runner = RecipeRunner(recipe)
        
        # Create temporary output path
        output_path = settings.artifacts_dir / f"temp_{job_id}.png"
        result = runner.run(output_path=output_path)
        
        # Compute hashes
        recipe_hash = runner._compute_recipe_hash()
        param_hash = recipe_hash  # Use recipe hash as param hash
        
        # Convert image to PNG bytes
        image = Image.fromarray(result.image)
        png_bytes = io.BytesIO()
        image.save(png_bytes, format="PNG")
        png_data = png_bytes.getvalue()
        
        artifact_hash = compute_artifact_hash(png_data)
        
        # Check if artifact already exists
        existing = repo.find_artifact_by_hash(artifact_hash)
        if existing:
            artifact_id = existing["id"]
            # Remove temp file
            output_path.unlink(missing_ok=True)
        else:
            # Save artifact
            ensure_artifacts_dir(settings.artifacts_dir)
            artifact_path = get_artifact_path(artifact_hash, settings.artifacts_dir)
            artifact_path.write_bytes(png_data)
            
            # Save provenance sidecar
            provenance_path = get_provenance_path(artifact_path)
            provenance_path.write_text(json.dumps(result.metadata, indent=2))
            
            # Create artifact record
            artifact_id = repo.create_artifact(
                sha256=artifact_hash,
                path=artifact_path,
                width=recipe.output.width,
                height=recipe.output.height,
            )
            
            # Remove temp file
            output_path.unlink(missing_ok=True)
        
        # Create provenance record
        repo.create_provenance(job_id, result.metadata)
        
        # Update job
        repo.update_job(
            job_id,
            "succeeded",
            result_json={
                "artifact_id": artifact_id,
                "param_hash": param_hash,
                "width": recipe.output.width,
                "height": recipe.output.height,
            },
            artifact_id=artifact_id,
        )
        
        return {
            "artifact_id": artifact_id,
            "param_hash": param_hash,
            "width": recipe.output.width,
            "height": recipe.output.height,
        }
    
    except Exception as e:
        repo.update_job(job_id, "failed", error=str(e))
        raise
