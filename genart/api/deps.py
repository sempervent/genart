"""FastAPI dependencies."""

from pathlib import Path
from fastapi import Header, HTTPException, Depends
from typing import Optional
from genart.api.settings import APISettings
from genart.api.db.repo import Repository
from genart.api.db.schema import get_db_connection


def get_settings() -> APISettings:
    """Get API settings."""
    return APISettings()


def get_repository(settings: APISettings = Depends(get_settings)) -> Repository:
    """Get database repository."""
    return Repository(settings.db_path)


def verify_api_key(
    x_api_key: Optional[str] = Header(None),
    settings: APISettings = Depends(get_settings),
) -> None:
    """Verify API key if enabled.
    
    Args:
        x_api_key: API key from header
        settings: API settings
        
    Raises:
        HTTPException: If API key is required but missing/invalid
    """
    if not settings.enable_api_key:
        return
    
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key required")
    
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")

