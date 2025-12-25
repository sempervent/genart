# genart HTTP API

## Overview

The genart HTTP API provides a RESTful interface to the generative art framework, allowing programmatic access to rendering, composition, and meta-control features.

## Running the Server

### Initialize Database

```bash
uv run genart api init-db
```

### Start Server

```bash
uv run genart api run --host 127.0.0.1 --port 8000
```

With auto-reload for development:

```bash
uv run genart api run --reload
```

### Check Setup

```bash
uv run genart api doctor
```

### OpenAPI Schema

```bash
uv run genart api openapi --out openapi.json
```

## Endpoints

### Health

**GET /health**

Health check endpoint.

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "ok",
  "version": "0.1.0",
  "db": "ok"
}
```

### Sketch Discovery

**GET /sketches**

List available sketches.

```bash
curl http://localhost:8000/sketches
```

Response:
```json
[
  {
    "name": "noodles",
    "has_schema": true,
    "has_presets": true
  },
  ...
]
```

**GET /sketches/{name}/schema**

Get sketch schema.

```bash
curl http://localhost:8000/sketches/noodles/schema
```

**GET /sketches/{name}/presets**

Get sketch presets.

```bash
curl http://localhost:8000/sketches/noodles/presets
```

### Meta Controls

**GET /meta/controls**

List available meta-controls.

```bash
curl http://localhost:8000/meta/controls
```

**GET /meta/controls/{name}**

Get detailed meta-control information.

```bash
curl http://localhost:8000/meta/controls/violence
```

**POST /meta/resolve**

Resolve meta-controls into concrete parameters.

```bash
curl -X POST http://localhost:8000/meta/resolve \
  -H "Content-Type: application/json" \
  -d '{
    "sketch": "noodles",
    "base_config": {},
    "meta": {"violence": 0.7, "entropy": 0.5}
  }'
```

### Render

**POST /render**

Render a still image.

**Synchronous mode** (default):

```bash
curl -X POST "http://localhost:8000/render?mode=sync" \
  -H "Content-Type: application/json" \
  -d '{
    "sketch": "noodles",
    "seed": 42,
    "config": {},
    "width": 1920,
    "height": 1080
  }'
```

Response:
```json
{
  "request_id": "...",
  "job_id": "...",
  "status": "succeeded",
  "param_hash": "...",
  "artifact_id": "...",
  "width": 1920,
  "height": 1080
}
```

**Asynchronous mode**:

```bash
curl -X POST "http://localhost:8000/render?mode=async" \
  -H "Content-Type: application/json" \
  -d '{
    "sketch": "noodles",
    "seed": 42,
    "config": {}
  }'
```

Response:
```json
{
  "request_id": "...",
  "job_id": "...",
  "status": "queued"
}
```

**With meta-controls**:

```bash
curl -X POST "http://localhost:8000/render?mode=sync" \
  -H "Content-Type: application/json" \
  -d '{
    "sketch": "noodles",
    "seed": 42,
    "config": {},
    "meta": {
      "violence": 0.7,
      "entropy": 0.5
    }
  }'
```

**Seed policies**:

- `"derived"` (default): Seed derived deterministically from request hash
- `"random"`: Generate random seed (still stored for reproducibility)

```bash
curl -X POST "http://localhost:8000/render?mode=sync" \
  -H "Content-Type: application/json" \
  -d '{
    "sketch": "noodles",
    "seed_policy": "derived",
    "config": {}
  }'
```

### Composition

**POST /compose/check**

Check recipe compatibility.

```bash
curl -X POST http://localhost:8000/compose/check \
  -H "Content-Type: application/json" \
  -d '{
    "recipe_yaml": "..."
  }'
```

**POST /compose/render**

Render a composition recipe.

```bash
curl -X POST "http://localhost:8000/compose/render?mode=sync" \
  -H "Content-Type: application/json" \
  -d '{
    "recipe_yaml": "..."
  }'
```

### Jobs

**GET /jobs/{job_id}**

Get job status.

```bash
curl http://localhost:8000/jobs/{job_id}
```

### Artifacts

**GET /artifacts/{artifact_id}**

Get artifact metadata.

```bash
curl http://localhost:8000/artifacts/{artifact_id}
```

**GET /artifacts/{artifact_id}/bytes**

Get artifact file bytes (PNG image).

```bash
curl http://localhost:8000/artifacts/{artifact_id}/bytes -o output.png
```

**GET /artifacts**

List artifacts with filters.

```bash
curl "http://localhost:8000/artifacts?since=2024-01-01T00:00:00&limit=10"
```

## Determinism

The API ensures deterministic outputs:

1. **Parameter Hash**: Computed from sketch name, resolved config, seed, dimensions, and meta-controls
2. **Artifact Hash**: SHA256 of PNG bytes
3. **Same Inputs → Same Outputs**: Identical requests produce identical `param_hash` and `artifact_hash`

### Seed Resolution

- **Explicit seed**: Use provided seed value
- **Derived seed** (default): Deterministically derived from request hash
- **Random seed**: Generated randomly but stored for reproducibility

## Example Workflow

1. **List available sketches**:
```bash
curl http://localhost:8000/sketches
```

2. **Render with meta-controls**:
```bash
curl -X POST "http://localhost:8000/render?mode=sync" \
  -H "Content-Type: application/json" \
  -d '{
    "sketch": "noodles",
    "seed": 42,
    "config": {},
    "meta": {"violence": 0.7}
  }'
```

3. **Download rendered image**:
```bash
ARTIFACT_ID="..."
curl http://localhost:8000/artifacts/${ARTIFACT_ID}/bytes -o output.png
```

4. **Check job status** (for async):
```bash
JOB_ID="..."
curl http://localhost:8000/jobs/${JOB_ID}
```

## Configuration

Environment variables (prefix: `GENART_API_`):

- `DB_PATH`: Database file path (default: `.genart_api/genart.sqlite`)
- `ARTIFACTS_DIR`: Artifacts directory (default: `.genart_api/artifacts`)
- `HOST`: Server host (default: `127.0.0.1`)
- `PORT`: Server port (default: `8000`)
- `API_KEY`: API key (if enabled)
- `ENABLE_API_KEY`: Enable API key authentication (default: `false`)
- `DEFAULT_SEED_POLICY`: Default seed policy (default: `derived`)

## Storage

- **Database**: SQLite database at `.genart_api/genart.sqlite`
- **Artifacts**: Stored at `.genart_api/artifacts/<first2_of_sha>/<sha>.png`
- **Provenance**: Sidecar JSON files at `<sha>.provenance.json`

## Error Handling

All endpoints return standard HTTP status codes:

- `200`: Success
- `400`: Bad request (invalid input)
- `404`: Not found (sketch, job, artifact)
- `500`: Internal server error

Error responses include a `detail` field with error message.

