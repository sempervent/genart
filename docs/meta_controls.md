# Meta-Controls: Aesthetic Intelligence Layer

## Overview

Meta-controls allow you to think in aesthetics, not numbers. Instead of manually adjusting `field.strength=0.7` and `sim.branching.probability=0.05`, you can say "make it more violent" and the system automatically adjusts multiple parameters in harmony.

## Available Meta-Controls

### Violence
**Description:** Aggression, intensity, and chaotic energy

**Affects:**
- `field.strength` (quadratic)
- `sim.branching.probability` (linear)
- `sim.count` (linear)
- `post.bloom.intensity` (quadratic)
- `field.octaves` (logarithmic)
- `geom.stroke.width` (linear)

**Usage:**
```bash
uv run genart render noodles --meta violence=0.8
```

### Entropy
**Description:** Randomness, disorder, and unpredictability

**Affects:**
- `geom.stroke.jitter` (quadratic)
- `field.octaves` (linear)
- `field.warp.strength` (linear)
- `sim.branching.probability` (linear)
- `composition.perturbation` (quadratic)
- `sim.dt` (linear)

**Usage:**
```bash
uv run genart render lsystem --meta entropy=0.7
```

### Symmetry
**Description:** Order, balance, and structural harmony

**Affects:**
- `composition.symmetry.radial` (sigmoid)
- `composition.symmetry.fold_count` (linear)
- `geom.stroke.jitter` (inverse)
- `field.warp.strength` (inverse)
- `composition.perturbation` (inverse)

**Usage:**
```bash
uv run genart render ritual_diagrams --meta symmetry=0.9
```

### Biologicalness
**Description:** Organic, growth-like, and life-like qualities

**Affects:**
- `sim.growth.rate` (linear)
- `geom.stroke.taper` (quadratic)
- `sim.branching.probability` (linear)
- `sim.growth.branch_angle` (linear)
- `color.palette` (prefers earth/forest)

**Usage:**
```bash
uv run genart render differential_growth --meta biologicalness=0.8
```

### Rigidity
**Description:** Geometric, hard-edged, and structural qualities

**Affects:**
- `geom.sdf.smoothness` (inverse)
- `composition.constraints.strictness` (linear)
- `geom.stroke.jitter` (inverse)
- `field.warp.strength` (inverse)
- `geom.stroke.taper` (inverse)

**Usage:**
```bash
uv run genart render sdf_raymarch2d --meta rigidity=0.9
```

### Cosmicness
**Description:** Space-like, deep, and vast qualities

**Affects:**
- `field.scale` (inverse - large scale)
- `post.bloom.intensity` (quadratic)
- `composition.stars.density` (linear)
- `post.bloom.threshold` (inverse)
- `color.palette` (prefers cosmic/void)

**Usage:**
```bash
uv run genart render nebula --meta cosmicness=0.8
```

### Weirdness
**Description:** Unexpected combinations and cross-system couplings

**Affects:**
- `composition.venation.breakthrough_prob` (quadratic)
- `composition.trail_to_lighting` (sigmoid)
- `composition.constraints.rejection_mode` (linear)
- `field.warp.strength` (quadratic)
- `sim.branching.probability` (quadratic)

**Usage:**
```bash
uv run genart render striped_worms_eating_boxes --meta weirdness=0.9
```

## Mapping Curves

Meta-controls use different curves to map values to parameters:

- **Linear:** Direct proportional mapping
- **Quadratic:** Accelerated effect (small changes → big impact)
- **Logarithmic:** Diminishing returns (big changes → small impact)
- **Exponential:** Rapid escalation
- **Sigmoid:** Smooth transition with threshold
- **Inverse:** Opposite effect (high meta → low param)

## Examples

### "Make it more violent"
```bash
uv run genart render noodles --meta violence=0.8
```

### "Reduce entropy without losing biologicalness"
```bash
uv run genart render differential_growth --meta entropy=0.3,biologicalness=0.7
```

### "Turn noodles into scripture"
```bash
uv run genart render noodles --meta symmetry=0.9,rigidity=0.8,entropy=0.2
```

### "Calmer, more ritualistic, less violent"
```bash
uv run genart render striped_worms_eating_boxes \
  --meta violence=0.2,symmetry=0.7,weirdness=0.5
```

## CLI Commands

### List meta-controls
```bash
uv run genart meta list
```

### Show meta-control details
```bash
uv run genart meta show violence
```

### Explain what meta-controls would do
```bash
uv run genart meta explain violence=0.7,entropy=0.5 --sketch noodles
```

### Render with meta-controls
```bash
uv run genart render noodles --meta violence=0.7,entropy=0.5
```

### Dry-run to see changes
```bash
uv run genart render noodles --meta violence=0.7 --dry-run
```

## How It Works

1. **Meta-Control Definition:** Each meta-control defines mapping rules to taxonomy parameters
2. **Resolution:** The resolver applies all meta-controls to a base config
3. **Conflict Resolution:** When multiple meta-controls affect the same parameter, priority rules determine the winner
4. **Validation:** Resolved config is validated against the schema
5. **Provenance:** All changes are tracked for reproducibility

## Advanced Usage

### Combining Multiple Meta-Controls
```bash
uv run genart render noodles \
  --meta violence=0.7,entropy=0.5,biologicalness=0.6
```

### Guided Exploration
```bash
uv run genart explore guided noodles \
  --goal "high biologicalness, low symmetry" \
  --steps 40 \
  --strategy meta_gradient
```

### Composite Sketches
```bash
uv run genart compose noodles nebula \
  --mode layered \
  --weights 0.7,0.3 \
  --meta cosmicness=0.8
```

## Best Practices

1. **Start with defaults:** Use meta-controls to adjust from a known good state
2. **Combine carefully:** Some meta-controls conflict (e.g., high symmetry + high entropy)
3. **Use dry-run:** Check what will change before rendering
4. **Track provenance:** Save param hashes for reproducibility
5. **Experiment:** Meta-controls enable rapid aesthetic exploration

