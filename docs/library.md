# Run Library and Curation System

## Overview

The run library system transforms genart from a renderer into an art engine by persisting every render, exploration, and composite run with full provenance, metrics, and feature vectors for search and curation.

## Quick Start

```bash
# Initialize library
uv run genart library init

# Render and auto-register
uv run genart render noodles --seed 42 --library

# List runs
uv run genart library list

# Search
uv run genart library search "meta.symmetry > 0.6 and sketch:noodles"

# Find similar
uv run genart library similar <run_id> --k 12

# Replay and verify
uv run genart library replay <run_id>
```

## Library Structure

### Database

SQLite database stores:
- Run metadata (ID, sketch, seed, hashes)
- Configurations (base, meta-controls, resolved)
- Metrics (edge density, entropy, symmetry, etc.)
- Feature vectors (for similarity search)
- Tags and notes
- Full provenance

### File System

Each run has a directory:
```
runs/<run_id>/
├── output.png          # Main output
├── thumb.png           # Thumbnail (256x256)
├── resolved_config.json
├── provenance.json
├── metrics.json
├── features.json
└── notes.md            # Optional notes
```

## Query Language

### Basic Filters

```bash
# Meta-controls
meta.violence > 0.7
meta.entropy < 0.3
meta.symmetry >= 0.6

# Metrics
metric.symmetry > 0.8
metric.edge_density between 0.2..0.5

# Parameters
param:field.scale > 0.5
param:sim.count = 200

# Tags
tag:ritual
tag:favorite

# Sketch
sketch:noodles
sketch:striped_worms_eating_boxes

# Text search
"cosmic void"  # Searches notes and titles
```

### Boolean Operators

```bash
# AND
meta.violence > 0.5 and meta.entropy < 0.3

# OR
sketch:noodles or sketch:nebula

# NOT
not tag:test

# Parentheses
(meta.symmetry > 0.6 or metric.symmetry > 0.8) and sketch:noodles
```

### Examples

```bash
# High symmetry noodles
uv run genart library search "sketch:noodles and meta.symmetry > 0.7"

# Violent but structured
uv run genart library search "meta.violence > 0.8 and meta.symmetry > 0.6"

# Cosmic art
uv run genart library search "meta.cosmicness > 0.7 or tag:cosmic"

# Recent high-quality
uv run genart library search "metric.symmetry > 0.8" --sort metric.symmetry --limit 10
```

## Commands

### Library Management

**`genart library init [--root PATH]`**
- Initialize library database and folders

**`genart library list [--sketch NAME] [--tag TAG] [--limit N]`**
- List runs with optional filters

**`genart library show <run_id>`**
- Show detailed run information

**`genart library open <run_id>`**
- Open output in default viewer

### Search and Discovery

**`genart library search "<query>" [--sort FIELD] [--limit N]`**
- Search with query language

**`genart library similar <run_id> [--k N]`**
- Find similar runs by feature vector

**`genart library curate "<goal>" [--k N] [--out FILE]`**
- Curate by aesthetic goal (e.g., "high cosmicness, low rigidity")

### Annotation

**`genart library tag <run_id> add|remove|set <tag1> [tag2 ...]`**
- Manage tags

**`genart library note <run_id> set|edit [--text TEXT]`**
- Add/edit notes (opens editor if --text not provided)

### Verification

**`genart library replay <run_id> [--verify/--no-verify]`**
- Re-render and verify determinism

**`genart library export <run_id> [--out PATH] [--zip]`**
- Export run as portable artifact

## Integration

### Auto-Registration

By default, all renders are registered:

```bash
# Auto-registers
uv run genart render noodles --seed 42

# Disable
uv run genart render noodles --seed 42 --no-library
```

### Exploration Runs

Exploration runs can store all steps or top-N:

```bash
# Store all steps
uv run genart explore guided noodles --steps 40 --keep all

# Store top 10 by fitness
uv run genart explore guided noodles --steps 40 --keep top10
```

## Feature Extraction

Features extracted for similarity search:
- **Luminance histogram** (16 bins)
- **Edge density** (gradient magnitude)
- **Color diversity** (unique color count)
- **Symmetry** (horizontal and vertical)
- **Fractal proxy** (multi-scale variance)
- **Lineyness** (thin edges vs filled areas)

## Curation

### Goal-Based Curation

```bash
# Find high cosmicness, low rigidity
uv run genart library curate "high cosmicness, low rigidity" --k 24

# Generates HTML gallery
open curated.html
```

### Similarity Search

```bash
# Find 12 most similar to a run
uv run genart library similar abc123def456 --k 12
```

## Replay and Determinism

### Replay

```bash
# Re-render and verify
uv run genart library replay <run_id>
```

Replay:
1. Loads original config and seed
2. Re-renders
3. Compares output hash
4. Reports determinism status

### Provenance

Every run includes:
- Base config
- Meta-controls applied
- Resolved parameters
- Parameter hash
- Provenance hash
- Output hash
- Platform info
- Git commit (if available)

## Best Practices

1. **Tag important runs**: Use tags to mark favorites, experiments, etc.
2. **Add notes**: Document what makes a run interesting
3. **Use queries**: Build a vocabulary of queries for common searches
4. **Curate regularly**: Use curation to discover patterns
5. **Verify determinism**: Replay runs periodically to catch drift

## Examples

### Workflow: Exploration → Curation

```bash
# Explore parameter space
uv run genart explore guided noodles \
  --goal "high biologicalness, low symmetry" \
  --steps 40

# Curate results
uv run genart library curate "high biologicalness" --k 20

# Tag favorites
uv run genart library tag <run_id> add favorite biological
```

### Workflow: Search → Similar → Export

```bash
# Find high symmetry runs
uv run genart library search "metric.symmetry > 0.8"

# Find similar to a favorite
uv run genart library similar <favorite_id> --k 10

# Export for sharing
uv run genart library export <run_id> --zip
```

## Advanced Usage

### Custom Queries

```bash
# Complex query
uv run genart library search \
  "(meta.violence > 0.7 or meta.entropy > 0.8) and \
   metric.symmetry < 0.5 and \
   not tag:test"
```

### Batch Operations

```bash
# Tag all noodles runs
for run_id in $(genart library list --sketch noodles | grep -o '[a-f0-9]\{16\}'); do
  genart library tag $run_id add noodles_collection
done
```

## Storage Location

Default: `~/.cache/genart/library/`

Override with environment variable:
```bash
export GENART_LIBRARY_ROOT=/path/to/library
```

