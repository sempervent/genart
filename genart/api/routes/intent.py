"""Intent interpretation API routes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from genart.interpret.parser import IntentParser
from genart.interpret.taste import TasteProfileStore, TasteProfile
from genart.api.settings import APISettings

router = APIRouter(prefix="/interpret", tags=["interpret"])


class IntentRequest(BaseModel):
    """Intent parsing request."""
    intent: str


class IntentResponse(BaseModel):
    """Intent parsing response."""
    meta: Dict[str, float]
    confidence: Dict[str, float]
    explanation: Dict[str, Any]


@router.post("/parse", response_model=IntentResponse)
def parse_intent(request: IntentRequest) -> IntentResponse:
    """Parse intent text into meta-controls."""
    parser = IntentParser()
    result = parser.parse(request.intent)
    
    return IntentResponse(
        meta=result.meta,
        confidence=result.confidence,
        explanation=result.explanation,
    )


@router.get("/taste")
def list_taste_profiles() -> list[str]:
    """List all taste profiles."""
    settings = APISettings()
    store = TasteProfileStore(settings.db_path)
    return store.list()


@router.get("/taste/{name}")
def get_taste_profile(name: str) -> Dict[str, Any]:
    """Get taste profile by name."""
    settings = APISettings()
    store = TasteProfileStore(settings.db_path)
    profile = store.get(name)
    
    if not profile:
        raise HTTPException(status_code=404, detail=f"Taste profile '{name}' not found")
    
    return profile.to_dict()


@router.post("/taste")
def create_taste_profile(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Create a taste profile."""
    settings = APISettings()
    store = TasteProfileStore(settings.db_path)
    
    taste_profile = TasteProfile.from_dict(profile)
    store.create(taste_profile)
    
    return taste_profile.to_dict()


@router.post("/taste/{name}/apply")
def apply_taste_profile(
    name: str,
    base_meta: Dict[str, float],
    explicit_meta: Optional[Dict[str, float]] = None,
) -> Dict[str, float]:
    """Apply taste profile to meta-controls."""
    settings = APISettings()
    store = TasteProfileStore(settings.db_path)
    
    result = store.apply_to_meta(name, base_meta, explicit_meta)
    return result


@router.delete("/taste/{name}")
def delete_taste_profile(name: str) -> Dict[str, str]:
    """Delete a taste profile."""
    settings = APISettings()
    store = TasteProfileStore(settings.db_path)
    
    if store.delete(name):
        return {"status": "deleted", "name": name}
    else:
        raise HTTPException(status_code=404, detail=f"Taste profile '{name}' not found")

