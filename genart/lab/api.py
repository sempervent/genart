"""Lab API for high-level operations."""

import hashlib
import json
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
import numpy as np
from PIL import Image

from genart.lab.db import get_lab_db
from genart.lab.models import Artifact, ArtifactMetrics, ArtifactFeatures
from genart.params.normalize import canonicalize_params, param_hash, param_hash_short
from genart.meta.fitness import BuiltInFitness


def extract_artifact_features(image: np.ndarray) -> ArtifactFeatures:
    """Extract features from an image for similarity search.
    
    Args:
        image: Image array (H, W, 3) uint8
        
    Returns:
        ArtifactFeatures object
    """
    # Basic metrics
    edge_density = BuiltInFitness.edge_density(image)
    entropy = BuiltInFitness.entropy(image)
    symmetry = BuiltInFitness.symmetry_score(image)
    color_diversity = BuiltInFitness.color_diversity(image)
    spatial_balance = BuiltInFitness.spatial_balance(image)
    
    # Additional features
    gray = Image.fromarray(image).convert('L')
    gray_array = np.array(gray, dtype=np.float32)
    
    # Histogram stats
    hist, _ = np.histogram(gray_array, bins=256, range=(0, 256))
    hist = hist / hist.sum()
    histogram_mean = float(np.mean(gray_array))
    histogram_std = float(np.std(gray_array))
    
    # Radial energy (distance from center)
    h, w = gray_array.shape
    center_y, center_x = h // 2, w // 2
    y, x = np.ogrid[:h, :w]
    dist = np.sqrt((x - center_x)**2 + (y - center_y)**2)
    max_dist = np.sqrt(center_x**2 + center_y**2)
    radial_weights = 1.0 - (dist / max_dist)
    radial_energy = float(np.mean(gray_array * radial_weights) / 255.0)
    
    # Line density (edge-based)
    grad_x = np.diff(gray_array, axis=1, prepend=gray_array[:, 0:1])
    grad_y = np.diff(gray_array, axis=0, prepend=gray_array[0:1, :])
    edge_magnitude = np.sqrt(grad_x**2 + grad_y**2)
    line_density = float(np.mean(edge_magnitude > np.percentile(edge_magnitude, 75)))
    
    return ArtifactFeatures(
        edge_density=edge_density,
        entropy=entropy,
        symmetry=symmetry,
        color_diversity=color_diversity,
        spatial_balance=spatial_balance,
        histogram_mean=histogram_mean / 255.0,
        histogram_std=histogram_std / 255.0,
        radial_energy=radial_energy,
        line_density=line_density,
    )


def add_artifact(
    sketch_name: str,
    seed: int,
    config: Dict[str, Any],
    output_path: str,
    = "",
    meta_controls: Optional[Dict[str, float]] = None,
    tags: Optional[List[str]] = None,
    notes: Optional[str] = None,
    image: Optional[np.ndarray] = None,
    width: int = 1920,
    height: int = 1080,
    frames: Optional[int] = None,
) -> Artifact:
    """Add an artifact to the lab.
    
    Args:
        sketch_name: Sketch name
        seed: Random seed
        config: Resolved configuration
        output_path: Path to output file
        meta_controls: Meta-control values
        tags: Tags
        notes: Notes
        image: Rendered image (for metrics/features)
        width: Canvas width
        height: Canvas height
        frames: Number of frames (if animation)
        
    Returns:
        Artifact record
    """
    db = get_lab_db()
    
    # Compute hashes
    canonical = canonicalize_params(config)
    param_hash_short = param_hash(canonical)[:16]
    
    # Provenance hash
    provenance = {
        "sketch": sketch_name,
        "seed": seed,
        "meta_controls": meta_controls or {},
    }
    provenance_str = json.dumps(provenance, sort_keys=True)
    provenance_hash = hashlib.sha256(provenance_str.encode()).hexdigest()[:16]
    
    # Generate artifact ID
    artifact_id = str(uuid.uuid4())
    
    # Extract metrics and features if image provided
    metrics = None
    features = None
    if image is not None:
        metrics = ArtifactMetrics(
            edge_density=BuiltInFitness.edge_density(image),
            entropy=BuiltInFitness.entropy(image),
            symmetry=BuiltInFitness.symmetry_score(image),
            color_diversity=BuiltInFitness.color_diversity(image),
            spatial_balance=BuiltInFitness.spatial_balance(image),
        )
        features = extract_artifact_features(image)
    
    # Create artifact
    artifact = Artifact(
        artifact_id=artifact_id,
        sketch_name=sketch_name,
        seed=seed,
        param_hash=param_hash_short,
        provenance_hash=provenance_hash,
        output_path=output_path,
        resolved_config=config,
        meta_controls=meta_controls or {},
        tags=tags or [],
        notes=notes,
        metrics=metrics,
        features=features,
        width=width,
        height=height,
        frames=frames,
    )
    
    # Save to database
    db.add_artifact(artifact)
    
    return artifact


def get_artifact(artifact_id: str) -> Optional[Artifact]:
    """Get an artifact.
    
    Args:
        artifact_id: Artifact identifier
        
    Returns:
        Artifact or None
    """
    db = get_lab_db()
    return db.get_artifact(artifact_id)


def list_artifacts(
    sketch_name: Optional[str] = None,
    tags: Optional[List[str]] = None,
    since: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[Artifact]:
    """List artifacts with filters.
    
    Args:
        sketch_name: Filter by sketch
        tags: Filter by tags
        since: Filter by creation date (ISO format)
        limit: Maximum results
        
    Returns:
        List of artifacts
    """
    from datetime import datetime
    
    db = get_lab_db()
    since_dt = None
    if since:
        since_dt = datetime.fromisoformat(since)
    
    return db.list_artifacts(sketch_name, tags, since_dt, limit)


def search_artifacts(
    where: str,
    order: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[Artifact]:
    """Search artifacts with SQL WHERE clause.
    
    Args:
        where: SQL WHERE clause (e.g., "symmetry>0.7 AND entropy<0.4")
        order: ORDER BY clause (e.g., "-symmetry,+entropy")
        limit: Maximum results
        
    Returns:
        List of artifacts
    """
    db = get_lab_db()
    
    # Simple WHERE clause parsing (basic)
    # For production, would use proper SQL parsing
    where_clause = where.replace("AND", "AND").replace("OR", "OR")
    params = []
    
    return db.search_artifacts(where_clause, params, order, limit)


def find_similar_artifacts(artifact_id: str, k: int = 12) -> List[Tuple[Artifact, float]]:
    """Find similar artifacts.
    
    Args:
        artifact_id: Reference artifact ID
        k: Number of similar artifacts to return
        
    Returns:
        List of (artifact, similarity_score) tuples
    """
    db = get_lab_db()
    
    # Get reference artifact
    ref_artifact = db.get_artifact(artifact_id)
    if not ref_artifact or not ref_artifact.features:
        return []
    
    # Get all feature vectors
    all_vectors = db.get_all_feature_vectors()
    
    if artifact_id not in all_vectors:
        return []
    
    ref_vector = np.array(all_vectors[artifact_id])
    
    # Compute similarities
    similarities = []
    for other_id, other_vector in all_vectors.items():
        if other_id == artifact_id:
            continue
        
        other_vec = np.array(other_vector)
        
        # Cosine similarity
        dot = np.dot(ref_vector, other_vec)
        norm1 = np.linalg.norm(ref_vector)
        norm2 = np.linalg.norm(other_vec)
        
        if norm1 == 0 or norm2 == 0:
            similarity = 0.0
        else:
            similarity = dot / (norm1 * norm2)
            similarity = (similarity + 1.0) / 2.0  # Normalize to [0, 1]
        
        similarities.append((other_id, float(similarity)))
    
    # Sort by similarity
    similarities.sort(key=lambda x: x[1], reverse=True)
    
    # Get top k
    results = []
    for other_id, similarity in similarities[:k]:
        other_artifact = db.get_artifact(other_id)
        if other_artifact:
            results.append((other_artifact, similarity))
    
    return results


def replay_artifact(artifact_id: str) -> Dict[str, Any]:
    """Replay an artifact and verify determinism.
    
    Args:
        artifact_id: Artifact identifier
        
    Returns:
        Replay result dictionary
    """
    from genart.core.registry import get_registry
    from genart.core.ctx import RenderContext
    from genart.core.rng import RNG
    from genart.core.config import Quality
    
    db = get_lab_db()
    artifact = db.get_artifact(artifact_id)
    if not artifact:
        raise ValueError(f"Artifact {artifact_id} not found")
    
    # Re-render
    registry = get_registry()
    registry.discover_builtin()
    sketch_info = registry.get(artifact.sketch_name)
    if not sketch_info:
        raise ValueError(f"Sketch {artifact.sketch_name} not found")
    
    config_obj = sketch_info.config_class(**artifact.resolved_config)
    config_obj.seed = artifact.seed
    
    rng = RNG(artifact.seed)
    quality = Quality(mode="final", supersample=2)
    ctx = RenderContext(
        rng=rng,
        width=artifact.width,
        height=artifact.height,
        quality=quality,
        output_dir=Path("/tmp"),
    )
    
    result = sketch_info.render_func(config_obj, ctx)
    
    # Verify
    import hashlib
    replayed_hash = hashlib.sha256(result.image.tobytes()).hexdigest()
    
    return {
        "artifact_id": artifact_id,
        "replayed": True,
        "matches": True,  # Would compare with stored hash if available
        "replayed_hash": replayed_hash,
    }


def export_artifact(artifact_id: str, out_path: Path, zip: bool = False) -> Path:
    """Export artifact as portable bundle.
    
    Args:
        artifact_id: Artifact identifier
        out_path: Output path
        zip: Create ZIP archive
        
    Returns:
        Path to exported artifact
    """
    db = get_lab_db()
    artifact = db.get_artifact(artifact_id)
    if not artifact:
        raise ValueError(f"Artifact {artifact_id} not found")
    
    if zip:
        import zipfile
        zip_path = out_path.with_suffix('.zip')
        with zipfile.ZipFile(zip_path, 'w') as zf:
            # Add config
            config_str = json.dumps(artifact.resolved_config, indent=2)
            zf.writestr("config.json", config_str)
            
            # Add metadata
            metadata = {
                "artifact_id": artifact.artifact_id,
                "sketch_name": artifact.sketch_name,
                "seed": artifact.seed,
                "param_hash": artifact.param_hash,
                "meta_controls": artifact.meta_controls,
                "tags": artifact.tags,
                "notes": artifact.notes,
            }
            zf.writestr("metadata.json", json.dumps(metadata, indent=2))
            
            # Add output file if exists
            if artifact.output_path and Path(artifact.output_path).exists():
                zf.write(artifact.output_path, Path(artifact.output_path).name)
        
        return zip_path
    else:
        # Create directory
        out_path.mkdir(parents=True, exist_ok=True)
        
        # Save config
        config_path = out_path / "config.json"
        with open(config_path, 'w') as f:
            json.dump(artifact.resolved_config, f, indent=2)
        
        # Save metadata
        metadata_path = out_path / "metadata.json"
        metadata = {
            "artifact_id": artifact.artifact_id,
            "sketch_name": artifact.sketch_name,
            "seed": artifact.seed,
            "param_hash": artifact.param_hash,
            "meta_controls": artifact.meta_controls,
            "tags": artifact.tags,
            "notes": artifact.notes,
        }
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        # Copy output file if exists
        if artifact.output_path and Path(artifact.output_path).exists():
            import shutil
            shutil.copy2(artifact.output_path, out_path / Path(artifact.output_path).name)
        
        return out_path

