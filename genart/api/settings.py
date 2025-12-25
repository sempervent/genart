"""API settings and configuration."""

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings


class APISettings(BaseSettings):
    """API configuration settings."""
    
    # Database
    db_path: Path = Path(".genart_api/genart.sqlite")
    
    # Artifact storage
    artifacts_dir: Path = Path(".genart_api/artifacts")
    
    # Server
    host: str = "127.0.0.1"
    port: int = 8000
    reload: bool = False
    
    # API
    api_key: Optional[str] = None
    enable_api_key: bool = False
    
    # Determinism
    default_seed_policy: str = "explicit"  # "explicit", "derived", or "random"
    
    # Storage limits
    max_artifacts: int = 10000
    max_artifact_size_mb: int = 100
    artifact_cleanup_age_days: int = 30
    
    # Rendering limits
    max_width: int = 4096
    max_height: int = 4096
    
    class Config:
        env_prefix = "GENART_API_"
        case_sensitive = False

