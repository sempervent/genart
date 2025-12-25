"""Tests for meta-control system."""

import pytest
import numpy as np
from genart.meta.control import (
    MetaControl, MetaMapping, MappingRule, MappingCurve,
    get_meta_controls, create_meta_controls,
)
from genart.meta.resolver import MetaResolver, resolve_meta_controls
from genart.params.schema import ParamSchema
from genart.params.types import FloatParam, IntParam


def test_meta_control_creation():
    """Test meta-control creation."""
    controls = create_meta_controls()
    
    assert "violence" in controls
    assert "entropy" in controls
    assert "symmetry" in controls
    assert "biologicalness" in controls
    assert "rigidity" in controls
    assert "cosmicness" in controls
    assert "weirdness" in controls
    
    # Check each has mappings
    for name, control in controls.items():
        assert control.mapping is not None
        assert len(control.mapping.rules) >= 5  # At least 5 mappings per control


def test_mapping_rule_application():
    """Test mapping rule application."""
    rule = MappingRule(
        param_path="field.scale",
        curve=MappingCurve.LINEAR,
        scale=1.0,
    )
    
    # Test linear mapping
    value = rule.apply(0.5, 0.0, 1.0)
    assert 0.0 <= value <= 1.0
    
    # Test inverse
    rule_inv = MappingRule(
        param_path="field.scale",
        curve=MappingCurve.INVERSE,
        scale=1.0,
    )
    value_inv = rule_inv.apply(0.5, 0.0, 1.0)
    assert value_inv == 0.5  # Inverse of 0.5 is 0.5


def test_meta_resolution_determinism():
    """Test that meta-resolution is deterministic."""
    schema = ParamSchema(
        name="test",
        params=[
            FloatParam("field.scale", 0.0, 1.0, 0.5),
            FloatParam("field.strength", 0.0, 1.0, 0.5),
        ],
    )
    
    base_config = {"field": {"scale": 0.5, "strength": 0.5}}
    meta_controls = {"violence": 0.7, "entropy": 0.5}
    
    resolver = MetaResolver()
    
    # Resolve twice
    resolved1, _ = resolver.resolve(base_config, meta_controls, schema)
    resolved2, _ = resolver.resolve(base_config, meta_controls, schema)
    
    # Should be identical
    assert resolved1 == resolved2


def test_meta_resolution_bounds():
    """Test that meta-resolution respects parameter bounds."""
    schema = ParamSchema(
        name="test",
        params=[
            FloatParam("field.scale", 0.0, 1.0, 0.5),
        ],
    )
    
    base_config = {}
    meta_controls = {"violence": 1.0}  # Maximum violence
    
    resolver = MetaResolver()
    resolved, provenance = resolver.resolve(base_config, meta_controls, schema)
    
    # Check bounds
    if "field" in resolved and "scale" in resolved["field"]:
        value = resolved["field"]["scale"]
        assert 0.0 <= value <= 1.0


def test_meta_control_get():
    """Test getting meta-controls."""
    controls = get_meta_controls()
    
    violence = controls.get("violence")
    assert violence is not None
    assert violence.name == "violence"
    assert violence.description


def test_resolution_provenance():
    """Test that resolution produces provenance."""
    schema = ParamSchema(
        name="test",
        params=[
            FloatParam("field.scale", 0.0, 1.0, 0.5),
        ],
    )
    
    base_config = {}
    meta_controls = {"violence": 0.7}
    
    resolver = MetaResolver()
    resolved, provenance = resolver.resolve(base_config, meta_controls, schema)
    
    assert provenance.base_config == base_config
    assert provenance.meta_controls == meta_controls
    assert provenance.resolved_config == resolved
    assert provenance.param_hash  # Should have a hash

