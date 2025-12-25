"""Test determinism guarantees."""

import hashlib
import numpy as np
from genart.core.rng import RNG
from genart.core.ctx import RenderContext
from genart.core.config import Quality
from genart.core.registry import get_registry


def test_seed_determinism():
    """Test that same seed produces identical output."""
    registry = get_registry()
    registry.discover_builtin()
    
    sketch_info = registry.get("noodles")
    if not sketch_info:
        return  # Skip if noodles not available
    
    config = sketch_info.config_class(seed=42, width=100, height=100, num_particles=10, max_steps=50)
    
    # Render twice with same seed
    rng1 = RNG(42)
    ctx1 = RenderContext(rng1, 100, 100, quality=Quality(mode="preview"))
    result1 = sketch_info.render_func(config, ctx1)
    
    rng2 = RNG(42)
    ctx2 = RenderContext(rng2, 100, 100, quality=Quality(mode="preview"))
    result2 = sketch_info.render_func(config, ctx2)
    
    # Compare image hashes
    hash1 = hashlib.md5(result1.image.tobytes()).hexdigest()
    hash2 = hashlib.md5(result2.image.tobytes()).hexdigest()
    
    assert hash1 == hash2, "Same seed should produce identical output"


def test_different_seeds_different_output():
    """Test that different seeds produce different output."""
    registry = get_registry()
    registry.discover_builtin()
    
    sketch_info = registry.get("noodles")
    if not sketch_info:
        return
    
    config1 = sketch_info.config_class(seed=42, width=100, height=100, num_particles=10, max_steps=50)
    config2 = sketch_info.config_class(seed=43, width=100, height=100, num_particles=10, max_steps=50)
    
    rng1 = RNG(42)
    ctx1 = RenderContext(rng1, 100, 100, quality=Quality(mode="preview"))
    result1 = sketch_info.render_func(config1, ctx1)
    
    rng2 = RNG(43)
    ctx2 = RenderContext(rng2, 100, 100, quality=Quality(mode="preview"))
    result2 = sketch_info.render_func(config2, ctx2)
    
    hash1 = hashlib.md5(result1.image.tobytes()).hexdigest()
    hash2 = hashlib.md5(result2.image.tobytes()).hexdigest()
    
    assert hash1 != hash2, "Different seeds should produce different output"

