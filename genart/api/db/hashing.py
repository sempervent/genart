"""Deterministic hashing utilities."""

import json
import hashlib
from typing import Dict, Any, Optional, Union


def round_float(value: float, precision: int = 9) -> float:
    """Round float to specified precision for deterministic hashing.
    
    Args:
        value: Float value
        precision: Decimal places (default: 9)
        
    Returns:
        Rounded float
    """
    return round(value, precision)


def canonicalize_value(value: Any) -> Any:
    """Canonicalize a value for deterministic hashing.
    
    Args:
        value: Value to canonicalize
        
    Returns:
        Canonicalized value
    """
    if isinstance(value, float):
        return round_float(value)
    elif isinstance(value, dict):
        return {k: canonicalize_value(v) for k, v in sorted(value.items())}
    elif isinstance(value, list):
        return [canonicalize_value(v) for v in value]
    elif isinstance(value, (int, str, bool, type(None))):
        return value
    else:
        # Convert to string for unknown types
        return str(value)


def canonicalize_json(obj: Dict[str, Any]) -> str:
    """Canonicalize JSON by sorting keys and rounding floats.
    
    Args:
        obj: Dictionary to canonicalize
        
    Returns:
        Canonical JSON string
    """
    canonical = canonicalize_value(obj)
    return json.dumps(canonical, sort_keys=True, separators=(',', ':'))


def compute_param_hash(
    sketch: str,
    config: Dict[str, Any],
    seed: int,
    width: int,
    height: int,
    meta: Optional[Dict[str, float]] = None,
) -> str:
    """Compute deterministic parameter hash.
    
    Args:
        sketch: Sketch name
        config: Resolved configuration
        seed: Random seed
        width: Canvas width
        height: Canvas height
        meta: Meta-controls (optional)
        
    Returns:
        SHA256 hash (hex string)
    """
    param_obj = {
        "sketch": sketch,
        "config": config,
        "seed": seed,
        "width": width,
        "height": height,
    }
    
    if meta:
        param_obj["meta"] = meta
    
    canonical = canonicalize_json(param_obj)
    return hashlib.sha256(canonical.encode()).hexdigest()


def compute_artifact_hash(data: bytes) -> str:
    """Compute SHA256 hash of artifact bytes.
    
    Args:
        data: Artifact bytes
        
    Returns:
        SHA256 hash (hex string)
    """
    return hashlib.sha256(data).hexdigest()

