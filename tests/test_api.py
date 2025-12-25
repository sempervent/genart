"""Tests for API."""

import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import tempfile
import shutil

from genart.api.app import create_app
from genart.api.settings import APISettings
from genart.api.db.schema import init_db


@pytest.fixture
def temp_dir():
    """Create temporary directory for test."""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def test_settings(temp_dir):
    """Create test settings."""
    db_path = temp_dir / "test.db"
    artifacts_dir = temp_dir / "artifacts"
    
    settings = APISettings(
        db_path=db_path,
        artifacts_dir=artifacts_dir,
    )
    
    # Initialize database
    init_db(db_path)
    
    return settings


@pytest.fixture
def client(test_settings):
    """Create test client."""
    app = create_app(test_settings)
    return TestClient(app)


def test_health(client):
    """Test health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert data["db"] == "ok"


def test_list_sketches(client):
    """Test list sketches endpoint."""
    response = client.get("/sketches")
    assert response.status_code == 200
    sketches = response.json()
    assert isinstance(sketches, list)
    assert len(sketches) > 0
    
    # Check for known sketches
    sketch_names = [s["name"] for s in sketches]
    assert "noodles" in sketch_names or "nebula" in sketch_names


def test_render_sync(client):
    """Test synchronous render."""
    response = client.post(
        "/render?mode=sync",
        json={
            "sketch": "noodles",
            "seed": 42,
            "config": {},
            "width": 800,
            "height": 600,
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "succeeded"
    assert "artifact_id" in data
    assert "param_hash" in data
    
    # Test idempotency - same request should produce same hash
    response2 = client.post(
        "/render?mode=sync",
        json={
            "sketch": "noodles",
            "seed": 42,
            "config": {},
            "width": 800,
            "height": 600,
        },
    )
    
    assert response2.status_code == 200
    data2 = response2.json()
    assert data2["param_hash"] == data["param_hash"]


def test_render_async(client):
    """Test asynchronous render."""
    response = client.post(
        "/render?mode=async",
        json={
            "sketch": "noodles",
            "seed": 42,
            "config": {},
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "queued"
    assert "job_id" in data
    
    # Check job status
    job_id = data["job_id"]
    response = client.get(f"/jobs/{job_id}")
    assert response.status_code == 200


def test_compose_check(client):
    """Test compose check endpoint."""
    recipe_yaml = """
version: "1.0"
name: "Test Recipe"
seed: 42
sketches:
  - id: "s1"
    sketch: "noodles"
    config: {}
  - id: "s2"
    sketch: "nebula"
    config: {}
"""
    
    response = client.post(
        "/compose/check",
        json={"recipe_yaml": recipe_yaml},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "has_errors" in data
    assert "has_warnings" in data
    assert "issues" in data


def test_artifact_bytes(client):
    """Test artifact retrieval."""
    # First render something
    render_response = client.post(
        "/render?mode=sync",
        json={
            "sketch": "noodles",
            "seed": 42,
            "config": {},
            "width": 100,
            "height": 100,
        },
    )
    
    assert render_response.status_code == 200
    artifact_id = render_response.json()["artifact_id"]
    
    # Get artifact bytes
    response = client.get(f"/artifacts/{artifact_id}/bytes")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    
    # Verify it's PNG
    assert response.content[:8] == b'\x89PNG\r\n\x1a\n'


def test_meta_resolve(client):
    """Test meta-control resolution."""
    response = client.post(
        "/meta/resolve",
        json={
            "sketch": "noodles",
            "base_config": {},
            "meta": {"violence": 0.7},
        },
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "resolved_config" in data
    assert "provenance" in data

