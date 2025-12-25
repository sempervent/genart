"""Command-line interface for genart."""

import argparse
import json
import csv
from pathlib import Path
from typing import Optional
import imageio
import numpy as np
from genart.core.rng import RNG
from genart.core.ctx import RenderContext
from genart.core.config import Quality, load_config
from genart.core.registry import get_registry
from genart.core.render_result import FrameResult


def cmd_list(args):
    """List all available sketches."""
    registry = get_registry()
    registry.discover_builtin()
    
    if args.sketch_path:
        registry.discover_path(Path(args.sketch_path))
    
    sketches = registry.list()
    
    if not sketches:
        print("No sketches found.")
        return
    
    print(f"Found {len(sketches)} sketch(es):\n")
    for sketch_name in sketches:
        sketch_info = registry.get(sketch_name)
        if sketch_info:
            config = sketch_info.config_class()
            print(f"  {sketch_name}")
            print(f"    Configurable parameters:")
            for field_name, field_info in config.model_fields.items():
                default = field_info.default
                desc = field_info.description or ""
                print(f"      {field_name}: {default} - {desc}")
            print()


def cmd_render(args):
    """Render a single image."""
    registry = get_registry()
    registry.discover_builtin()
    
    if args.sketch_path:
        registry.discover_path(Path(args.sketch_path))
    
    sketch_info = registry.get(args.sketch)
    if not sketch_info:
        print(f"Error: Sketch '{args.sketch}' not found.")
        print(f"Available sketches: {', '.join(registry.list())}")
        return
    
    # Load config
    config = sketch_info.config_class()
    if args.config:
        config_dict = load_config(Path(args.config))
        config = sketch_info.config_class(**config_dict)
    
    # Override seed and dimensions
    config.seed = args.seed
    if args.width:
        config.width = args.width
    if args.height:
        config.height = args.height
    
    # Preview mode
    if args.preview:
        if sketch_info.preview_overrides_func:
            config = sketch_info.preview_overrides_func(config)
        quality = Quality(mode="preview", supersample=1)
    else:
        quality = Quality(mode="final", supersample=2)
    
    # Create context
    rng = RNG(args.seed)
    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    ctx = RenderContext(
        rng=rng,
        width=config.width,
        height=config.height,
        quality=quality,
        output_dir=output_dir,
    )
    
    # Render
    print(f"Rendering {args.sketch} with seed {args.seed}...")
    result = sketch_info.render_func(config, ctx)
    
    # Save
    output_path = output_dir / f"{args.sketch}_seed{args.seed}.png"
    result.save(output_path)
    print(f"Saved to {output_path}")


def cmd_animate(args):
    """Render an animation."""
    registry = get_registry()
    registry.discover_builtin()
    
    if args.sketch_path:
        registry.discover_path(Path(args.sketch_path))
    
    sketch_info = registry.get(args.sketch)
    if not sketch_info:
        print(f"Error: Sketch '{args.sketch}' not found.")
        return
    
    if not sketch_info.animate_func:
        print(f"Error: Sketch '{args.sketch}' does not support animation.")
        return
    
    # Load config
    config = sketch_info.config_class()
    if args.config:
        config_dict = load_config(Path(args.config))
        config = sketch_info.config_class(**config_dict)
    
    config.seed = args.seed
    if args.width:
        config.width = args.width
    if args.height:
        config.height = args.height
    
    # Create context
    rng = RNG(args.seed)
    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    quality = Quality(mode="final", supersample=1)  # Lower for animation
    
    # Render frames
    print(f"Rendering {args.frames} frames of {args.sketch}...")
    frames = []
    
    for frame_idx in range(args.frames):
        time = frame_idx / max(args.frames - 1, 1)
        ctx = RenderContext(
            rng=rng.fork(offset=frame_idx),
            width=config.width,
            height=config.height,
            frame=frame_idx,
            time=time,
            quality=quality,
            output_dir=output_dir,
        )
        
        # Get frame from animate function
        frame_results = list(sketch_info.animate_func(config, ctx))
        if frame_results:
            frame_result = frame_results[frame_idx] if frame_idx < len(frame_results) else frame_results[-1]
            frames.append(frame_result.image)
        
        if (frame_idx + 1) % 10 == 0:
            print(f"  Rendered {frame_idx + 1}/{args.frames} frames...")
    
    # Save animation
    output_path = output_dir / f"{args.sketch}_seed{args.seed}.gif"
    
    try:
        # Try MP4 first
        output_path_mp4 = output_path.with_suffix('.mp4')
        imageio.mimwrite(output_path_mp4, frames, fps=args.fps, codec='libx264')
        print(f"Saved to {output_path_mp4}")
    except Exception:
        # Fall back to GIF
        imageio.mimwrite(output_path, frames, fps=args.fps)
        print(f"Saved to {output_path}")


def cmd_sweep(args):
    """Batch render with parameter sweeps."""
    registry = get_registry()
    registry.discover_builtin()
    
    if args.sketch_path:
        registry.discover_path(Path(args.sketch_path))
    
    sketch_info = registry.get(args.sketch)
    if not sketch_info:
        print(f"Error: Sketch '{args.sketch}' not found.")
        return
    
    # Parse seed range
    seed_start, seed_end = map(int, args.seeds.split(':'))
    seeds = list(range(seed_start, seed_end + 1))
    
    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Results index
    results = []
    
    print(f"Rendering {len(seeds)} variations...")
    for i, seed in enumerate(seeds):
        print(f"  [{i+1}/{len(seeds)}] Seed {seed}...")
        
        # Load config
        config = sketch_info.config_class()
        if args.config:
            config_dict = load_config(Path(args.config))
            config = sketch_info.config_class(**config_dict)
        
        config.seed = seed
        if args.width:
            config.width = args.width
        if args.height:
            config.height = args.height
        
        # Render
        rng = RNG(seed)
        quality = Quality(mode="preview" if args.preview else "final", supersample=1 if args.preview else 2)
        
        ctx = RenderContext(
            rng=rng,
            width=config.width,
            height=config.height,
            quality=quality,
            output_dir=output_dir,
        )
        
        result = sketch_info.render_func(config, ctx)
        
        # Save
        output_path = output_dir / f"{args.sketch}_seed{seed}.png"
        result.save(output_path)
        
        # Create thumbnail
        thumb_path = output_dir / "thumbs" / f"{args.sketch}_seed{seed}.png"
        thumb_path.parent.mkdir(exist_ok=True)
        thumb = result.image[::4, ::4]  # Downsample
        from PIL import Image
        Image.fromarray(thumb).save(thumb_path)
        
        results.append({
            "seed": seed,
            "path": str(output_path),
            "thumb": str(thumb_path),
            "config": config.model_dump() if hasattr(config, 'model_dump') else str(config),
        })
    
    # Save index
    index_path = output_dir / "index.json"
    with open(index_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    # Save CSV
    csv_path = output_dir / "index.csv"
    if results:
        with open(csv_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=["seed", "path", "thumb"])
            writer.writeheader()
            for r in results:
                writer.writerow({"seed": r["seed"], "path": r["path"], "thumb": r["thumb"]})
    
    print(f"\nCompleted. Results saved to {output_dir}")
    print(f"Index: {index_path}")


def cmd_gallery(args):
    """Generate HTML gallery from rendered images."""
    input_dir = Path(args.input)
    if not input_dir.exists():
        print(f"Error: Directory {input_dir} does not exist.")
        return
    
    # Find all images
    images = []
    for ext in ['*.png', '*.jpg', '*.jpeg']:
        images.extend(input_dir.glob(ext))
        images.extend((input_dir / "thumbs").glob(ext))
    
    images = sorted(set(images))
    
    # Generate HTML
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Generative Art Gallery</title>
    <style>
        body {{
            font-family: sans-serif;
            background: #1a1a1a;
            color: #fff;
            padding: 20px;
        }}
        .gallery {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 20px;
        }}
        .item {{
            background: #2a2a2a;
            padding: 10px;
            border-radius: 8px;
        }}
        .item img {{
            width: 100%;
            height: auto;
            border-radius: 4px;
        }}
        .item .name {{
            margin-top: 10px;
            font-size: 12px;
            color: #aaa;
        }}
    </style>
</head>
<body>
    <h1>Generative Art Gallery</h1>
    <p>Found {len(images)} images</p>
    <div class="gallery">
"""
    
    for img_path in images:
        rel_path = img_path.relative_to(input_dir)
        html += f"""        <div class="item">
            <img src="{rel_path}" alt="{img_path.name}">
            <div class="name">{img_path.name}</div>
        </div>
"""
    
    html += """    </div>
</body>
</html>
"""
    
    output_path = Path(args.output)
    with open(output_path, 'w') as f:
        f.write(html)
    
    print(f"Gallery saved to {output_path}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description="Generative Art Framework")
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List available sketches')
    list_parser.add_argument('--sketch-path', type=str, help='Additional sketch directory')
    
    # Render command
    render_parser = subparsers.add_parser('render', help='Render a single image')
    render_parser.add_argument('--sketch', required=True, help='Sketch name')
    render_parser.add_argument('--seed', type=int, default=42, help='Random seed')
    render_parser.add_argument('--out', type=str, default='output', help='Output directory')
    render_parser.add_argument('--config', type=str, help='Config file (YAML/JSON)')
    render_parser.add_argument('--width', type=int, help='Canvas width')
    render_parser.add_argument('--height', type=int, help='Canvas height')
    render_parser.add_argument('--preview', action='store_true', help='Fast preview mode')
    render_parser.add_argument('--sketch-path', type=str, help='Additional sketch directory')
    
    # Animate command
    animate_parser = subparsers.add_parser('animate', help='Render an animation')
    animate_parser.add_argument('--sketch', required=True, help='Sketch name')
    animate_parser.add_argument('--seed', type=int, default=42, help='Random seed')
    animate_parser.add_argument('--frames', type=int, default=60, help='Number of frames')
    animate_parser.add_argument('--fps', type=int, default=30, help='Frames per second')
    animate_parser.add_argument('--out', type=str, default='output', help='Output directory')
    animate_parser.add_argument('--config', type=str, help='Config file')
    animate_parser.add_argument('--width', type=int, help='Canvas width')
    animate_parser.add_argument('--height', type=int, help='Canvas height')
    animate_parser.add_argument('--sketch-path', type=str, help='Additional sketch directory')
    
    # Sweep command
    sweep_parser = subparsers.add_parser('sweep', help='Batch render with parameter sweeps')
    sweep_parser.add_argument('--sketch', required=True, help='Sketch name')
    sweep_parser.add_argument('--seeds', type=str, default='0:10', help='Seed range (start:end)')
    sweep_parser.add_argument('--out', type=str, default='output', help='Output directory')
    sweep_parser.add_argument('--config', type=str, help='Config file')
    sweep_parser.add_argument('--width', type=int, help='Canvas width')
    sweep_parser.add_argument('--height', type=int, help='Canvas height')
    sweep_parser.add_argument('--preview', action='store_true', help='Fast preview mode')
    sweep_parser.add_argument('--sketch-path', type=str, help='Additional sketch directory')
    
    # Gallery command
    gallery_parser = subparsers.add_parser('gallery', help='Generate HTML gallery')
    gallery_parser.add_argument('--input', type=str, required=True, help='Input directory')
    gallery_parser.add_argument('--output', type=str, default='gallery.html', help='Output HTML file')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    if args.command == 'list':
        cmd_list(args)
    elif args.command == 'render':
        cmd_render(args)
    elif args.command == 'animate':
        cmd_animate(args)
    elif args.command == 'sweep':
        cmd_sweep(args)
    elif args.command == 'gallery':
        cmd_gallery(args)


if __name__ == '__main__':
    main()

