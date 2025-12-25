# Guided Exploration

## Overview

Guided exploration replaces brute-force parameter sweeps with intentional, goal-driven search. Instead of randomly sampling 1000 configs, you can say "find me high biologicalness with low symmetry" and the system will search intelligently.

## Exploration Strategies

### Random (Baseline)
Random sampling from parameter space.

```bash
uv run genart explore guided noodles --strategy random --steps 40
```

### Meta-Gradient
Gradually moves toward meta-control targets.

```bash
uv run genart explore guided noodles \
  --goal "high biologicalness, low symmetry" \
  --strategy meta_gradient \
  --steps 40
```

### Evolutionary
Uses fitness-based selection, mutation, and crossover.

```bash
uv run genart explore guided noodles \
  --strategy evolutionary \
  --steps 100
```

## Fitness Functions

Built-in metrics:
- **Edge Density:** Amount of detail/edges
- **Entropy:** Information content
- **Symmetry:** Structural balance
- **Color Diversity:** Color variety
- **Spatial Balance:** Composition balance

## Examples

### "Find high biologicalness, low symmetry"
```bash
uv run genart explore guided differential_growth \
  --goal "high biologicalness, low symmetry" \
  --steps 40 \
  --seed 42
```

### "Maximize weirdness"
```bash
uv run genart explore guided striped_worms_eating_boxes \
  --goal "high weirdness" \
  --steps 50
```

### Evolutionary search
```bash
uv run genart explore guided noodles \
  --strategy evolutionary \
  --steps 100 \
  --out explore/evolution
```

## Output

Exploration produces:
- Rendered images for each step
- Thumbnails for quick review
- `results.json` with scores and metadata
- Param hashes for reproducibility

## Replay

All exploration runs are deterministic and replayable:
```bash
uv run genart explore guided noodles \
  --goal "high biologicalness" \
  --steps 40 \
  --seed 42  # Same seed = same results
```

