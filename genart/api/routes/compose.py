"""Composition endpoints."""

from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from genart.api.models import ComposeCheckRequest, ComposeCheckResponse, ComposeRenderRequest, ComposeRenderResponse
from genart.api.deps import get_settings, get_repository, verify_api_key
from genart.compose.recipe import load_recipe, Recipe
from genart.compose.compat import CompatibilityChecker
from genart.api.workers.runner import execute_compose_render_job
import yaml
import tempfile
from pathlib import Path

router = APIRouter()


@router.post("/compose/check", response_model=ComposeCheckResponse, dependencies=[])
def compose_check(
    request: ComposeCheckRequest,
):
    """Check recipe compatibility."""
    try:
        # Load recipe
        if request.recipe_yaml:
            # Create temp file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
                f.write(request.recipe_yaml)
                temp_path = Path(f.name)
            
            try:
                recipe = load_recipe(str(temp_path))
            finally:
                temp_path.unlink()
        elif request.recipe:
            recipe = Recipe(**request.recipe)
        else:
            raise HTTPException(status_code=400, detail="Either recipe_yaml or recipe must be provided")
        
        # Override policy if specified
        if request.policy:
            recipe.compat.policy = request.policy
        
        # Run compatibility check
        checker = CompatibilityChecker(recipe)
        report = checker.check()
        
        return ComposeCheckResponse(
            has_errors=report.has_errors,
            has_warnings=report.has_warnings,
            issues=[{
                "code": issue.code,
                "severity": issue.severity.value,
                "message": issue.message,
                "affected_sketches": issue.affected_sketches,
                "recommended_fix": issue.recommended_fix,
                "autofix_applied": issue.autofix_applied,
            } for issue in report.issues],
            provenance_deltas=report.provenance_deltas,
        )
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/compose/render", response_model=ComposeRenderResponse, dependencies=[])
def compose_render(
    request: ComposeRenderRequest,
    mode: str = Query("sync", regex="^(sync|async)$"),
    background_tasks: BackgroundTasks = None,
    preset: Optional[str] = Query(None),
):
    """Render a composition recipe."""
    from genart.api.deps import get_settings, get_repository
    from genart.api.errors import APIError, ErrorCode
    settings = get_settings()
    repo = get_repository()
    
    try:
        # Load recipe
        if request.recipe_yaml:
            request_dict = {"recipe_yaml": request.recipe_yaml}
        elif request.recipe:
            request_dict = {"recipe": request.recipe}
        else:
            raise APIError(
                ErrorCode.INVALID_REQUEST,
                "Either recipe_yaml or recipe must be provided",
                {},
                status_code=400,
            )
        
        # Apply preset if specified
        if preset:
            request_dict["preset"] = preset
        
        # Create job
        job_id = repo.create_job("compose_render", request_dict)
        
        if mode == "sync":
            # Execute synchronously
            try:
                result = execute_compose_render_job(job_id, request_dict, repo, settings)
                
                return ComposeRenderResponse(
                    job_id=job_id,
                    status="succeeded",
                    param_hash=result["param_hash"],
                    artifact_id=result["artifact_id"],
                )
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        else:
            # Execute asynchronously
            background_tasks.add_task(execute_compose_render_job, job_id, request_dict, repo, settings)
            
            return ComposeRenderResponse(
                job_id=job_id,
                status="queued",
            )
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

