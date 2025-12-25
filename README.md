# Generative Art Framework

A flexible, extensible Python framework for creating generative art with deterministic, reproducible outputs. Generate still images and animations in multiple styles including field-driven "fractal noodles", particle advection, reaction-diffusion, L-systems, SDF raymarching, noise-based nebulae, and more.

## Features

- 🎨 **6 Built-in Sketches**: Noodles, reaction-diffusion, L-systems, nebula, SDF raymarch, flow hatching
- 🔧 **Plugin Architecture**: Easy to add new sketches without modifying core code
- 🎲 **Deterministic**: Same seed + config = identical output (bit-for-bit)
- 🚀 **Fast Iteration**: Preview mode for quick exploration, final mode for high quality
- 🎬 **Animation Support**: Generate GIFs and MP4s
- 📊 **Batch Exploration**: Parameter sweeps and seed ranges
- 🖼️ **Gallery Generation**: Automatic HTML gallery from outputs
- 🎨 **Curated Palettes**: 10 beautiful color palettes out of the box

## Parameter Space & Taxonomy

The framework includes a comprehensive parameter-space schema system with a standard taxonomy for generative art parameters.

### Schema System

Sketches can expose parameter schemas using `get_schema()`, `defaults()`, and `presets()`:

```python
def get_schema() -> ParamSchema:
    return ParamSchema(
        name="my_sketch",
        params=[
            FloatParam("field.scale", 0.1, 2.0, 0.5),
            IntParam("sim.steps", 100, 1000, 500),
            ColorParam("color.palette", "void"),
        ],
    )

def defaults() -> dict:
    return MyConfig().model_dump()

def presets() -> dict:
    return {
        "preset1": {"field.scale": 0.8, ...},
    }
```

### Standard Taxonomy

Parameters follow a standard namespace structure:

- `meta.*`: Metadata (name, author, license)
- `seed.*`: Random seed controls
- `output.*`: Output settings (size, format, DPI)
- `composition.*`: Layering, domain warping
- `field.*`: Field parameters (noise, curl, etc.)
- `sim.*`: Simulation parameters
- `geom.*`: Geometry and stroke parameters
- `color.*`: Color and palette settings
- `post.*`: Post-processing effects
- `anim.*`: Animation controls

### CLI Schema Commands

```bash
# List all schemas
uv run genart schema list

# Show schema details
uv run genart schema show noodles --format md

# Generate config template
uv run genart schema template noodles --preset void_tendrils

# Sample parameter configurations
uv run genart schema sample noodles --n 25 --out samples/

# Validate config
uv run genart schema validate config.yaml

# Render with parameter overrides
uv run genart render noodles --set field.scale=0.8 --set sim.steps=2000

# Latin hypercube sweep
uv run genart sweep hyper slime_mold --n 200
```

## Installation

### Using uv (Recommended)

```bash
# Clone the repository
git clone <repo-url>
cd genart

# Install with all extras (recommended for development)
uv sync --all-extras

# Or install specific extras
uv sync --extra cli  # For enhanced CLI with Typer/Rich
uv sync --extra gpu  # For GPU backend support
uv sync --extra video # For MP4 export support
```

### Using pip

```bash
# Install dependencies
pip install -e .

# Or with optional extras
pip install -e ".[cli,gpu,video]"
```

See [UV_USAGE.md](UV_USAGE.md) for detailed uv usage guide.

## Quick Start

```bash
# Using uv (recommended)
uv run genart list
uv run genart render noodles --seed 42
uv run genart doctor  # Health check

# Or if installed globally
genart list
genart render noodles --seed 42
genart doctor
```

### Basic Commands

```bash
# List available sketches
uv run genart list

# Render a single image
uv run genart render noodles --seed 42

# Render with custom config
uv run genart render noodles --seed 42 --config my_config.yaml

# Render animation
uv run genart animate noodles --seed 42 --frames 60 --fps 30

# Batch render multiple seeds
uv run genart sweep noodles --seeds 0:100

# Generate gallery
uv run genart gallery output/ --output gallery.html
```

### New Advanced Commands

```bash
# Health check
uv run genart doctor

# Manage presets
uv run genart preset list
uv run genart preset add my_preset --sketch noodles --config config.yaml
uv run genart render noodles --preset my_preset

# Recipe manifests for reproducibility
uv run genart recipe export output.png
uv run genart recipe replay output.recipe.json

# Parameter space exploration
uv run genart explore noodles --samples 50 --strategy lhs

# Live preview (watch config file)
uv run genart watch noodles config.yaml

# Plugin management
uv run genart plugin list
uv run genart plugin scaffold my_sketch
```

## Example Commands

### 1. Render Noodles (Field-Advection)
```bash
genart render --sketch noodles --seed 42 --out output/noodles/
```
**Expected output**: `output/noodles/noodles_seed42.png` with metadata JSON

### 2. Render Reaction-Diffusion
```bash
genart render --sketch reaction_diffusion --seed 100 --out output/rd/
```
**Expected output**: `output/rd/reaction_diffusion_seed100.png`

### 3. Render L-System
```bash
genart render --sketch lsystem --seed 200 --out output/lsys/
```
**Expected output**: `output/lsys/lsystem_seed200.png`

### 4. Render Nebula
```bash
genart render --sketch nebula --seed 300 --out output/nebula/
```
**Expected output**: `output/nebula/nebula_seed300.png`

### 5. Render SDF Raymarch
```bash
genart render --sketch sdf_raymarch2d --seed 400 --out output/sdf/
```
**Expected output**: `output/sdf/sdf_raymarch2d_seed400.png`

### 6. Render Flow Hatching
```bash
genart render --sketch flow_hatching --seed 500 --out output/hatching/
```
**Expected output**: `output/hatching/flow_hatching_seed500.png`

### 7. Animate Noodles
```bash
genart animate --sketch noodles --seed 42 --frames 120 --fps 30 --out output/anim/
```
**Expected output**: `output/anim/noodles_seed42.gif` or `.mp4`

### 8. Batch Exploration
```bash
genart sweep --sketch noodles --seeds 0:50 --out output/sweep/
```
**Expected output**: 
- `output/sweep/noodles_seed*.png` (50 images)
- `output/sweep/thumbs/` (thumbnails)
- `output/sweep/index.json` (metadata index)
- `output/sweep/index.csv` (CSV index)

## Architecture

### Core Components

- **RNG System**: Deterministic random number generation with seed discipline
- **Field System**: Scalar and vector fields (noise, curl, gradients, composition)
- **Simulation**: Particle systems, integrators, emitters, spatial hashing
- **Rendering**: Canvas layers, drawing primitives, post-processing effects
- **Plugin System**: Sketch discovery and registration

### Sketch Interface

A sketch is a Python module that provides:

1. **Config Class** (Pydantic model): Configuration schema
2. **render(config, ctx)**: Function that returns `RenderResult`
3. **animate(config, ctx)** (optional): Generator that yields `FrameResult`

Example sketch structure:

```python
from pydantic import BaseModel, Field
from genart.core.ctx import RenderContext
from genart.core.render_result import RenderResult

class MySketchConfig(BaseModel):
    seed: int = Field(default=42)
    width: int = Field(default=1920)
    height: int = Field(default=1080)
    # ... your parameters

def render(config: MySketchConfig, ctx: RenderContext) -> RenderResult:
    # Your rendering logic here
    image = ...  # (H, W, 3) uint8 array
    return RenderResult(image, ctx.rng.seed, "my_sketch", config)
```

### Field System

Fields provide reusable primitives for generative art:

```python
from genart.fields.vector import CurlNoiseField
from genart.fields.scalar import NoiseField, DomainWarpScalarField

# Create a curl noise field
field = CurlNoiseField(scale=0.5, strength=1.0, seed=42)

# Sample at positions
vx, vy = field.sample(x, y, t=0.0)

# Compose fields
warped = DomainWarpScalarField(noise_field, curl_field, strength=0.3)
```

### Determinism

The framework enforces determinism:

- All randomness comes from `ctx.rng` (deterministic RNG)
- Same seed + same config = identical output
- Config snapshots saved with each render
- Metadata includes seed, sketch name, git hash, timestamp

## Adding a New Sketch

1. Create a new file in `genart/sketches/` or your custom sketch directory:

```python
# genart/sketches/my_sketch.py
from pydantic import BaseModel, Field
from genart.core.ctx import RenderContext
from genart.core.render_result import RenderResult

class MySketchConfig(BaseModel):
    seed: int = Field(default=42)
    width: int = Field(default=1920)
    height: int = Field(default=1080)
    # Add your parameters

def render(config: MySketchConfig, ctx: RenderContext) -> RenderResult:
    # Your rendering code
    image = ...  # numpy array (H, W, 3) uint8
    return RenderResult(image, ctx.rng.seed, "my_sketch", config)
```

2. The sketch will be auto-discovered. Use it:

```bash
genart render --sketch my_sketch --seed 42 --out output/
```

3. For external sketches, use `--sketch-path`:

```bash
genart render --sketch my_sketch --sketch-path /path/to/sketches --seed 42
```

## Configuration

Sketches can be configured via:

1. **Command-line overrides**: `--width`, `--height`
2. **Config files** (YAML/JSON): `--config my_config.yaml`

Example config file:

```yaml
seed: 42
width: 1920
height: 1080
field_scale: 0.5
num_particles: 200
palette: "void"
```

## Palettes

Built-in palettes:
- `void`: Dark space void
- `sunset`: Warm sunset colors
- `ocean`: Blue ocean tones
- `forest`: Green forest colors
- `fire`: Warm fire colors
- `ice`: Cool ice colors
- `neon`: Neon purple/pink
- `earth`: Earth tones
- `aurora`: Aurora green/blue
- `cosmic`: Cosmic purple/blue

## Post-Processing Effects

Available effects:
- **Bloom**: Brightness bloom for glowing effects
- **Vignette**: Darkening at edges
- **Chromatic Aberration**: Color separation
- **Film Grain**: Analog film texture
- **Emboss**: Fake 3D lighting
- **Palette Mapping**: Color quantization

## Testing

```bash
# Run tests
pytest tests/

# Test determinism
pytest tests/test_determinism.py

# Test registry
pytest tests/test_registry.py
```

## Project Structure

```
genart/
├── genart/
│   ├── __init__.py
│   ├── cli.py                 # CLI interface
│   ├── core/                  # Core infrastructure
│   │   ├── rng.py            # Deterministic RNG
│   │   ├── ctx.py            # Render context
│   │   ├── config.py         # Config system
│   │   ├── registry.py       # Sketch registry
│   │   └── render_result.py  # Render results
│   ├── fields/               # Field system
│   │   ├── scalar.py         # Scalar fields
│   │   ├── vector.py         # Vector fields
│   │   ├── noise.py          # Noise functions
│   │   ├── worley.py         # Worley noise
│   │   └── compose.py        # Field composition
│   ├── sim/                  # Simulation
│   │   ├── particles.py     # Particle system
│   │   ├── integrators.py    # Numerical integrators
│   │   ├── emitters.py       # Particle emitters
│   │   └── spatial_hash.py   # Spatial hashing
│   ├── render/               # Rendering
│   │   ├── canvas.py         # Canvas layers
│   │   ├── draw.py           # Drawing primitives
│   │   ├── postfx.py         # Post-processing
│   │   └── palettes.py       # Color palettes
│   └── sketches/             # Built-in sketches
│       ├── noodles.py
│       ├── reaction_diffusion.py
│       ├── lsystem.py
│       ├── nebula.py
│       ├── sdf_raymarch2d.py
│       └── flow_hatching.py
├── tests/                    # Tests
├── pyproject.toml           # Project config
└── README.md
```

## Requirements

- Python 3.11+
- numpy
- pydantic
- pillow
- imageio
- pyyaml

Optional (for acceleration):
- numba
- cupy
- taichi

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions welcome! Please:

1. Follow the existing code style
2. Add tests for new features
3. Ensure determinism (same seed = same output)
4. Update documentation

## Gallery Instructions

To create a gallery of your renders:

```bash
# Render multiple images
genart sweep --sketch noodles --seeds 0:100 --out gallery/

# Generate HTML gallery
genart gallery --input gallery/ --output gallery.html

# Open in browser
open gallery.html
```

The gallery will show thumbnails and full images in a responsive grid layout.
