"""Tests for parameter space system."""

import pytest
import numpy as np
from genart.params.types import FloatParam, IntParam, ChoiceParam
from genart.params.schema import ParamSchema
from genart.params.normalize import canonicalize_params, param_hash
from genart.params.validate import validate_params
from genart.params.distributions import Uniform, Normal


def test_float_param_validation():
    """Test float parameter validation."""
    param = FloatParam("test", 0.0, 1.0, 0.5)
    
    assert param.validate(0.5)
    assert param.validate(0.0)
    assert param.validate(1.0)
    assert not param.validate(-0.1)
    assert not param.validate(1.1)
    assert not param.validate("not a number")


def test_canonicalization_determinism():
    """Test that canonicalization is deterministic."""
    params1 = {
        "a": 1.23456789,
        "b": 2.0,
        "c": {"x": 3.14159, "y": 4.0},
    }
    params2 = {
        "c": {"y": 4.0, "x": 3.14159},
        "b": 2.0,
        "a": 1.23456789,
    }
    
    canonical1 = canonicalize_params(params1, precision=6)
    canonical2 = canonicalize_params(params2, precision=6)
    
    assert canonical1 == canonical2


def test_param_hash_determinism():
    """Test that param hash is deterministic."""
    params = {
        "seed": 42,
        "field.scale": 0.5,
        "sim.steps": 1000,
    }
    
    hash1 = param_hash(params)
    hash2 = param_hash(params)
    
    assert hash1 == hash2


def test_schema_validation():
    """Test schema validation."""
    schema = ParamSchema(
        name="test",
        params=[
            FloatParam("value", 0.0, 1.0, 0.5),
            IntParam("count", 1, 10, 5),
        ],
    )
    
    # Valid config
    is_valid, violations = validate_params(schema, {"value": 0.7, "count": 3})
    assert is_valid
    assert len(violations) == 0
    
    # Invalid config
    is_valid, violations = validate_params(schema, {"value": 1.5, "count": 3})
    assert not is_valid
    assert len(violations) > 0


def test_sampling_determinism():
    """Test that sampling is deterministic."""
    param = FloatParam("test", 0.0, 1.0, 0.5)
    
    rng1 = np.random.default_rng(42)
    rng2 = np.random.default_rng(42)
    
    samples1 = [param.sample(rng1) for _ in range(10)]
    samples2 = [param.sample(rng2) for _ in range(10)]
    
    assert samples1 == samples2

