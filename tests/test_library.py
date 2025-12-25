"""Tests for library system."""

import pytest
import numpy as np
from pathlib import Path
import tempfile
import shutil

from genart.library.db import LibraryDB
from genart.library.models import RunRecord, RunMetrics, RunFeatures
from genart.library.features import extract_features, compute_similarity
from genart.library.query import parse_query, compile_query
from genart.library.api import compute_run_id, register_run


@pytest.fixture
def temp_db():
    """Create temporary database."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_library.sqlite"
        db = LibraryDB(db_path)
        yield db


def test_db_init(temp_db):
    """Test database initialization."""
    # Should not raise
    assert temp_db.db_path.exists()


def test_add_and_get_run(temp_db):
    """Test adding and retrieving a run."""
    record = RunRecord(
        run_id="test_run_123",
        sketch_name="test_sketch",
        seed=42,
        param_hash="abc123",
        provenance_hash="def456",
        output_path="/tmp/test.png",
        thumb_path="/tmp/test_thumb.png",
        base_config={},
        meta_controls={},
        resolved_config={},
        provenance={},
    )
    
    temp_db.add_run(record)
    
    retrieved = temp_db.get_run("test_run_123")
    assert retrieved is not None
    assert retrieved.run_id == "test_run_123"
    assert retrieved.sketch_name == "test_sketch"


def test_feature_extraction_determinism():
    """Test that feature extraction is deterministic."""
    # Create test image
    image = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
    
    features1 = extract_features(image)
    features2 = extract_features(image)
    
    # Should be identical
    assert features1.luminance_histogram == features2.luminance_histogram
    assert features1.edge_density == features2.edge_density


def test_similarity_computation():
    """Test similarity computation."""
    features1 = RunFeatures(
        luminance_histogram=[0.1] * 16,
        edge_density=0.5,
        color_diversity=0.6,
        symmetry_h=0.7,
        symmetry_v=0.7,
        fractal_proxy=0.3,
        lineyness=0.4,
    )
    
    features2 = RunFeatures(
        luminance_histogram=[0.1] * 16,
        edge_density=0.5,
        color_diversity=0.6,
        symmetry_h=0.7,
        symmetry_v=0.7,
        fractal_proxy=0.3,
        lineyness=0.4,
    )
    
    similarity = compute_similarity(features1, features2)
    assert 0.0 <= similarity <= 1.0
    assert similarity > 0.9  # Should be very similar


def test_query_parsing():
    """Test query parsing."""
    query = "meta.violence > 0.5 and sketch:noodles"
    ast = parse_query(query)
    
    assert ast.op == 'and'
    assert ast.left.op == 'filter'
    assert ast.right.op == 'filter'


def test_query_compilation(temp_db):
    """Test query compilation to SQL."""
    query = "sketch:noodles"
    ast = parse_query(query)
    where_clause, params = compile_query(ast, temp_db)
    
    assert "sketch_name" in where_clause
    assert "noodles" in params


def test_run_id_computation():
    """Test run ID computation."""
    config = {"field": {"scale": 0.5}, "seed": 42}
    run_id1 = compute_run_id("test_sketch", config, 42)
    run_id2 = compute_run_id("test_sketch", config, 42)
    
    # Should be deterministic
    assert run_id1 == run_id2

