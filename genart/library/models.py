"""Library data models."""

from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Optional, List
from datetime import datetime
import json


@dataclass
class RunMetrics:
    """Computed metrics for a run."""
    
    edge_density: float = 0.0
    entropy: float = 0.0
    symmetry: float = 0.0
    color_diversity: float = 0.0
    spatial_balance: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RunMetrics':
        """Create from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})


@dataclass
class RunFeatures:
    """Feature vector for similarity search."""
    
    luminance_histogram: List[float] = field(default_factory=lambda: [0.0] * 16)
    edge_density: float = 0.0
    color_diversity: float = 0.0
    symmetry_h: float = 0.0
    symmetry_v: float = 0.0
    fractal_proxy: float = 0.0
    lineyness: float = 0.0
    
    def to_vector(self) -> List[float]:
        """Convert to flat feature vector."""
        return (
            list(self.luminance_histogram) +
            [self.edge_density, self.color_diversity, self.symmetry_h, self.symmetry_v,
             self.fractal_proxy, self.lineyness]
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RunFeatures':
        """Create from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})


@dataclass
class RunRecord:
    """Complete run record."""
    
    run_id: str
    sketch_name: str
    seed: int
    param_hash: str
    provenance_hash: str
    output_hash: Optional[str] = None
    
    # Paths
    output_path: str = ""
    thumb_path: str = ""
    preview_path: Optional[str] = None
    
    # Configs
    base_config: Dict[str, Any] = field(default_factory=dict)
    meta_controls: Dict[str, float] = field(default_factory=dict)
    resolved_config: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    notes: Optional[str] = None
    title: Optional[str] = None
    
    # Metrics and features
    metrics: Optional[RunMetrics] = None
    features: Optional[RunFeatures] = None
    
    # Provenance
    provenance: Dict[str, Any] = field(default_factory=dict)
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Version info
    sketch_version: Optional[str] = None
    genart_version: Optional[str] = None
    git_commit: Optional[str] = None
    platform_info: Dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        data = asdict(self)
        # Convert datetime to ISO string
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        # Convert nested objects
        if self.metrics:
            data['metrics'] = self.metrics.to_dict()
        if self.features:
            data['features'] = self.features.to_dict()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RunRecord':
        """Create from dictionary."""
        # Convert ISO strings to datetime
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        if 'updated_at' in data and isinstance(data['updated_at'], str):
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        # Convert nested objects
        if 'metrics' in data and isinstance(data['metrics'], dict):
            data['metrics'] = RunMetrics.from_dict(data['metrics'])
        if 'features' in data and isinstance(data['features'], dict):
            data['features'] = RunFeatures.from_dict(data['features'])
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__ or k in ['created_at', 'updated_at', 'metrics', 'features']})

