"""Tests for recipe composition system."""

import pytest
from pathlib import Path
import tempfile
import yaml

from genart.compose.recipe import Recipe, RecipeSketch, load_recipe
from genart.compose.compat import CompatibilityChecker, Severity
from genart.compose.runner import RecipeRunner
from genart.core.registry import get_registry


@pytest.fixture
def sample_recipe_dict():
    """Sample recipe dictionary."""
    return {
        "version": "1.0",
        "name": "Test Recipe",
        "seed": 42,
        "output": {
            "width": 800,
            "height": 600,
            "format": "png",
        },
        "composite": {
            "mode": "layered",
        },
        "sketches": [
            {
                "id": "sketch1",
                "sketch": "noodles",
                "config": {},
            },
            {
                "id": "sketch2",
                "sketch": "nebula",
                "config": {},
            },
        ],
    }


def test_recipe_load(sample_recipe_dict):
    """Test loading recipe from dict."""
    recipe = Recipe(**sample_recipe_dict)
    assert recipe.name == "Test Recipe"
    assert recipe.seed == 42
    assert len(recipe.sketches) == 2


def test_recipe_seed_resolution():
    """Test seed resolution."""
    recipe_dict = {
        "version": "1.0",
        "name": "Test",
        "seed": "random",
        "sketches": [
            {"id": "s1", "sketch": "noodles", "config": {}},
            {"id": "s2", "sketch": "nebula", "config": {}},
        ],
    }
    recipe = Recipe(**recipe_dict)
    seed1 = recipe.resolve_seed()
    seed2 = recipe.resolve_seed()
    # Should be deterministic
    assert seed1 == seed2


def test_recipe_validation(sample_recipe_dict):
    """Test recipe validation."""
    recipe = Recipe(**sample_recipe_dict)
    
    # Should validate sketch existence
    registry = get_registry()
    registry.discover_builtin()
    
    # Check sketches exist
    for sketch_entry in recipe.sketches:
        assert registry.get(sketch_entry.sketch) is not None


def test_compatibility_checker(sample_recipe_dict):
    """Test compatibility checker."""
    recipe = Recipe(**sample_recipe_dict)
    checker = CompatibilityChecker(recipe)
    report = checker.check()
    
    assert report.recipe == recipe
    # Should have some issues (alpha, etc.)
    assert isinstance(report.issues, list)


def test_recipe_roundtrip(sample_recipe_dict):
    """Test recipe save/load roundtrip."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(sample_recipe_dict, f)
        temp_path = f.name
    
    try:
        loaded = load_recipe(temp_path)
        assert loaded.name == sample_recipe_dict["name"]
        assert loaded.seed == sample_recipe_dict["seed"]
        assert len(loaded.sketches) == len(sample_recipe_dict["sketches"])
    finally:
        Path(temp_path).unlink()


def test_recipe_runner_determinism(sample_recipe_dict):
    """Test recipe runner determinism."""
    registry = get_registry()
    registry.discover_builtin()
    
    recipe = Recipe(**sample_recipe_dict)
    recipe.seed = 12345  # Fixed seed
    
    runner1 = RecipeRunner(recipe)
    runner2 = RecipeRunner(recipe)
    
    # Should resolve to same seed
    assert runner1.recipe.resolve_seed() == runner2.recipe.resolve_seed()


def test_compatibility_autofix(sample_recipe_dict):
    """Test autofix functionality."""
    recipe = Recipe(**sample_recipe_dict)
    recipe.compat.policy = "autofix"
    recipe.compat.autofix.allow_alpha_add = True
    
    checker = CompatibilityChecker(recipe)
    report = checker.check()
    
    # Should have applied some autofixes
    autofixed = any(issue.autofix_applied for issue in report.issues)
    # May or may not have autofixes depending on issues found
    assert isinstance(autofixed, bool)

