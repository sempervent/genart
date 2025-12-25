"""Lab data models."""

from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import uuid


@dataclass
class ArtifactMetrics:
    """Computed metrics for an artifact."""
    
    edge_density: float = 0.0
    entropy: float = 0.0
    symmetry: float = 0.0
    color_diversity: float = 0.0
    spatial_balance: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ArtifactMetrics':
        """Create from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})


@dataclass
class ArtifactFeatures:
    """Feature vector for similarity search."""
    
    edge_density: float = 0.0
    entropy: float = 0.0
    symmetry: float = 0.0
    color_diversity: float = 0.0
    spatial_balance: float = 0.0
    histogram_mean: float = 0.0
    histogram_std: float = 0.0
    radial_energy: float = 0.0
    line_density: float = 0.0
    
    def to_vector(self) -> List[float]:
        """Convert to flat feature vector."""
        return [
            self.edge_density,
            self.entropy,
            self.symmetry,
            self.color_diversity,
            self.spatial_balance,
            self.histogram_mean,
            self.histogram_std,
            self.radial_energy,
            self.line_density,
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ArtifactFeatures':
        """Create from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})


@dataclass
class Artifact:
    """Artifact record."""
    
    artifact_id: str
    sketch_name: str
    seed: int
    param_hash: str
    provenance_hash: str
    
    # Paths
    output_path: str = ""
    thumb_path: Optional[str] = None
    
    # Configs
    resolved_config: Dict[str, Any] = field(default_factory=dict)
    meta_controls: Dict[str, float] = field(default_factory=dict)
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    notes: Optional[str] = None
    
    # Metrics and features
    metrics: Optional[ArtifactMetrics] = None
    features: Optional[ArtifactFeatures] = None
    
    # Render settings
    width: int = 1920
    height: int = 1080
    frames: Optional[int] = None
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        if self.metrics:
            data['metrics'] = self.metrics.to_dict()
        if self.features:
            data['features'] = self.features.to_dict()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Artifact':
        """Create from dictionary."""
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        if 'metrics' in data and isinstance(data['metrics'], dict):
            data['metrics'] = ArtifactMetrics.from_dict(data['metrics'])
        if 'features' in data and isinstance(data['features'], dict):
            data['features'] = ArtifactFeatures.from_dict(data['features'])
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__ or k in ['created_at', 'metrics', 'features']})

