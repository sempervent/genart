# Composition Recipes

## Overview

Composition recipes allow you to declaratively combine multiple sketches into a single render using YAML or JSON files. Recipes support layered, interleaved, sequential, and field-shared composition modes with full meta-control support.

## Recipe Structure

### Basic Recipe

```yaml
version: "1.0"
name: "My Composition"
seed: 42

output:
  width: 1920
  height: 1080
  format: "png"
  bg: "#000000"

composite:
  mode: "layered"
  blend:
    type: "layered"
    layers:
      - from: "sketch1"
        opacity: 1.0
        composite: "over"
      - from: "sketch2"
        opacity: 0.8
        composite: "screen"

sketches:
  - id: "sketch1"
    sketch: "noodles"
    weight: 1.0
    config:
      num_particles: 200
      max_steps: 2000

  - id: "sketch2"
    sketch: "nebula"
    weight: 1.0
    config:
      field_scale: 0.5
      palette: "void"
```

### Fields

#### Top-Level

- **version**: Recipe format version (e.g., "1.0")
- **name**: Recipe name
- **seed**: Random seed (integer or "random" for auto-generation)
- **output**: Output configuration
- **composite**: Composite mode and blending
- **sketches**: List of sketch entries (minimum 2)
- **meta**: Global meta-controls (optional)
- **presets**: Named preset variants (optional)
- **compat**: Compatibility checking configuration (optional)

#### Output Configuration

```yaml
output:
  width: 1920          # Canvas width
  height: 1080         # Canvas height
  dpi: 300            # DPI for vector output (optional)
  format: "png"       # Output format: png, svg, gif, mp4
  bg: "#000000"       # Background color (hex or palette name)
```

#### Composite Configuration

```yaml
composite:
  mode: "layered"     # sequential, layered, interleaved, field_shared
  blend:
    type: "layered"
    layers:
      - from: "sketch_id"
        opacity: 1.0
        composite: "over"  # over, screen, multiply, add
  time:
    frames: 1         # Number of frames (for animation)
    fps: 30           # Frames per second
    duration: 10.0    # Duration in seconds
```

#### Sketch Entry

```yaml
- id: "unique_id"     # Unique identifier
  sketch: "sketch_name"  # Sketch name from registry
  weight: 1.0        # Blending weight
  enabled: true      # Whether to include this sketch
  config: {}         # Sketch-specific configuration
  meta: {}           # Local meta-control overrides (optional)
  inputs: {}         # Input mappings (optional)
  outputs: {}        # Output mappings (optional)
```

#### Compatibility Configuration

```yaml
compat:
  policy: "warn"     # strict, warn, autofix
  autofix:
    allow_field_adapters: true
    allow_palette_coercion: true
    allow_alpha_add: true
    allow_default_fill: true
    allow_parameter_projection: true
    allow_downsample: false
```

## Composition Modes

### Layered

Layers are composited on top of each other with specified opacity and blend modes.

```yaml
composite:
  mode: "layered"
  blend:
    type: "layered"
    layers:
      - from: "background"
        opacity: 1.0
        composite: "over"
      - from: "foreground"
        opacity: 0.8
        composite: "screen"
```

### Interleaved

Sketches are rendered in sequence, compositing as we go.

```yaml
composite:
  mode: "interleaved"
  blend:
    type: "interleaved"
    schedule:
      - pass: "base"
      - pass: "overlay"
      - pass: "accent"
    composite: "over"
```

### Sequential

Each sketch renders fully, the last one is the result.

```yaml
composite:
  mode: "sequential"
```

### Field-Shared

Sketches share a common vector or scalar field.

```yaml
composite:
  mode: "field_shared"
```

## Meta-Controls

### Global Meta-Controls

Apply to all sketches:

```yaml
meta:
  violence: 0.7
  entropy: 0.5
  symmetry: 0.8
```

### Per-Sketch Meta-Controls

Override global meta for specific sketches:

```yaml
sketches:
  - id: "sketch1"
    sketch: "noodles"
    meta:
      violence: 0.9  # Higher violence for this sketch
      entropy: 0.3   # Lower entropy
```

## Compatibility Checking

### Check Recipe

```bash
uv run genart compose check recipe.yaml
```

Outputs a compatibility report with:
- **INFO**: Informational messages
- **WARN**: Warnings that may affect output
- **ERROR**: Errors that prevent rendering

### Autofix

With `policy: "autofix"`, the checker can automatically:
- Add field adapters (scalar↔vector)
- Coerce palettes
- Add alpha channels
- Fill missing parameters with defaults
- Project taxonomy paths

Autofixes are recorded in provenance.

## Examples

### Ritual Wormbox

Combines ritual diagrams, striped worms, and flow hatching:

```bash
uv run genart compose check recipes/ritual_wormbox.yaml
uv run genart compose render recipes/ritual_wormbox.yaml -o ritual_wormbox.png
```

### Nebula Engraving

Layered composition of nebula, flow hatching, and SDF stars:

```bash
uv run genart compose render recipes/nebula_engraving.yaml -o nebula_engraving.png
```

### Slime Calligraphy

Interleaved composition of SDF base, slime mold, and attractor calligraphy:

```bash
uv run genart compose render recipes/slime_calligraphy_ray.yaml -o slime_calligraphy.png
```

## Animation

Recipes can specify animation:

```yaml
composite:
  time:
    frames: 60
    fps: 30
    duration: 2.0
    meta_trajectories:
      violence: [0.1, 0.3, 0.5, 0.7, 0.9, ...]
      entropy: [0.5, 0.6, 0.7, 0.8, ...]
```

Render animation:

```bash
uv run genart compose animate recipe.yaml -o animation.mp4
```

## Provenance

Every recipe render includes provenance:
- Recipe hash
- Resolved seed
- Resolved meta-controls
- Per-sketch final configs
- Compatibility report summary
- Autofix deltas (if any)

## Best Practices

1. **Start Simple**: Begin with 2 sketches in layered mode
2. **Check First**: Always run `compose check` before rendering
3. **Use Presets**: Create preset variants for different moods
4. **Document**: Add comments in YAML for complex recipes
5. **Version Control**: Track recipe files in git

## Troubleshooting

### "Sketch not found"

Ensure the sketch is registered:
```bash
uv run genart list
```

### "Compatibility errors"

Run with `--policy warn` to see details:
```bash
uv run genart compose check recipe.yaml --policy warn
```

### "Determinism issues"

Ensure seed is fixed (not "random") and all configs are deterministic.

