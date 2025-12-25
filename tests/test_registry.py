"""Test sketch registry and discovery."""

from genart.core.registry import get_registry


def test_registry_discovery():
    """Test that sketches are discovered."""
    registry = get_registry()
    registry.discover_builtin()
    
    sketches = registry.list()
    assert len(sketches) > 0, "Should discover at least one sketch"
    
    # Check that sketches have required components
    for sketch_name in sketches:
        sketch_info = registry.get(sketch_name)
        assert sketch_info is not None
        assert sketch_info.config_class is not None
        assert sketch_info.render_func is not None


def test_sketch_config():
    """Test that sketch configs are valid."""
    registry = get_registry()
    registry.discover_builtin()
    
    for sketch_name in registry.list():
        sketch_info = registry.get(sketch_name)
        if sketch_info:
            # Should be able to instantiate with defaults
            config = sketch_info.config_class()
            assert config is not None
            
            # Should be serializable
            config_dict = config.model_dump()
            assert isinstance(config_dict, dict)

