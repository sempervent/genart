"""Artifact storage path utilities."""

from pathlib import Path
from genart.api.settings import APISettings


def ensure_artifacts_dir(artifacts_dir: Path) -> Path:
    """Ensure artifacts directory exists.
    
    Args:
        artifacts_dir: Base artifacts directory
        
    Returns:
        Path to artifacts directory
    """
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    return artifacts_dir


def get_artifact_path(sha256: str, artifacts_dir: Path, extension: str = ".png") -> Path:
    """Get artifact file path from SHA256 hash.
    
    Uses structure: artifacts/<first2_of_sha>/<sha>.<ext>
    
    Args:
        sha256: SHA256 hash of artifact
        artifacts_dir: Base artifacts directory
        artifacts_dir: Base artifacts directory
        extension: File extension (default: .png)
        
    Returns:
        Path to artifact file
    """
    first2 = sha256[:2]
    subdir = artifacts_dir / first2
    subdir.mkdir(parents=True, exist_ok=True)
    return subdir / f"{sha256}{extension}"


def get_provenance_path(artifact_path: Path) -> Path:
    """Get provenance JSON sidecar path.
    
    Args:
        artifact_path: Path to artifact file
        
    Returns:
        Path to provenance JSON file
    """
    return artifact_path.with_suffix(".provenance.json")

