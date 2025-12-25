"""Lab command implementation."""

import typer
import json
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from genart.lab.api import (
    add_artifact, get_artifact, list_artifacts, search_artifacts,
    find_similar_artifacts, replay_artifact, export_artifact,
)
from genart.lab.db import get_lab_db
from genart.cli.utils import get_console, print_success, print_error, print_info, print_table
from genart.interpret.steering import derive_meta_from_artifact, explain_steering
from genart.api.db.repo import Repository
from genart.api.settings import APISettings


lab_app = typer.Typer(name="lab", help="Artifact Lab operations")


@lab_app.command("add")
def lab_add(
    output_path: Path = typer.Argument(..., help="Output file path"),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Config file"),
    meta: Optional[str] = typer.Option(None, "--meta", "-m", help="Meta-controls (e.g., 'violence=0.7')"),
    tags: Optional[List[str]] = typer.Option(None, "--tag", "-t", help="Tags"),
    note: Optional[str] = typer.Option(None, "--note", "-n", help="Notes"),
    sketch: Optional[str] = typer.Option(None, "--sketch", "-s", help="Sketch name"),
    seed: Optional[int] = typer.Option(None, "--seed", help="Random seed"),
):
    """Add an artifact to the lab."""
    console = get_console()
    
    # Load config if provided
    config_dict = {}
    if config:
        with open(config, 'r') as f:
            if config.suffix in ['.yaml', '.yml']:
                import yaml
                config_dict = yaml.safe_load(f)
            else:
                config_dict = json.load(f)
    
    # Parse meta-controls
    meta_dict = {}
    if meta:
        for pair in meta.split(','):
            if '=' not in pair:
                print_error(f"Invalid meta format: {pair}")
                raise typer.Exit(1)
            key, value = pair.split('=', 1)
            try:
                meta_dict[key.strip()] = float(value.strip())
            except ValueError:
                print_error(f"Invalid meta value: {value}")
                raise typer.Exit(1)
    
    # Infer sketch/seed from config if not provided
    if not sketch:
        sketch = config_dict.get('_sketch') or config_dict.get('sketch')
    if not seed:
        seed = config_dict.get('_seed') or config_dict.get('seed', 42)
    
    if not sketch:
        print_error("Sketch name required (use --sketch or include in config)")
        raise typer.Exit(1)
    
    # Try to load image for metrics
    image = None
    try:
        from PIL import Image
        img = Image.open(output_path)
        import numpy as np
        image = np.array(img)
    except Exception:
        pass
    
    artifact = add_artifact(
        sketch_name=sketch,
        seed=seed,
        config=config_dict,
        output_path=str(output_path),
        meta_controls=meta_dict if meta_dict else None,
        tags=tags,
        notes=note,
        image=image,
    )
    
    print_success(f"Added artifact {artifact.artifact_id[:8]}")


@lab_app.command("list")
def lab_list(
    sketch: Optional[str] = typer.Option(None, "--sketch", "-s", help="Filter by sketch"),
    tag: Optional[List[str]] = typer.Option(None, "--tag", "-t", help="Filter by tag"),
    since: Optional[str] = typer.Option(None, "--since", help="Filter by date (ISO format)"),
    limit: Optional[int] = typer.Option(None, "--limit", "-n", help="Maximum results"),
    json_output: bool = typer.Option(False, "--json", help="JSON output"),
):
    """List artifacts in lab."""
    artifacts = list_artifacts(sketch, tag, since, limit)
    
    if json_output:
        import json
        data = [a.to_dict() for a in artifacts]
        print(json.dumps(data, indent=2))
        return
    
    if not artifacts:
        print_info("No artifacts found.")
        return
    
    console = get_console()
    console.print(f"\n[bold]Found {len(artifacts)} artifact(s):[/bold]\n")
    
    data = []
    for artifact in artifacts:
        tags_str = ", ".join(artifact.tags) if artifact.tags else ""
        data.append([
            artifact.artifact_id[:8],
            artifact.sketch_name,
            str(artifact.seed),
            tags_str,
            artifact.created_at.strftime("%Y-%m-%d %H:%M"),
        ])
    
    print_table(data, ["ID", "Sketch", "Seed", "Tags", "Created"])


@lab_app.command("show")
def lab_show(
    artifact_id: str = typer.Argument(..., help="Artifact ID"),
    json_output: bool = typer.Option(False, "--json", help="JSON output"),
):
    """Show detailed artifact information."""
    artifact = get_artifact(artifact_id)
    if not artifact:
        print_error(f"Artifact '{artifact_id}' not found.")
        raise typer.Exit(1)
    
    if json_output:
        import json
        print(json.dumps(artifact.to_dict(), indent=2))
        return
    
    console = get_console()
    console.print(f"\n[bold]Artifact: {artifact.artifact_id}[/bold]\n")
    console.print(f"Sketch: {artifact.sketch_name}")
    console.print(f"Seed: {artifact.seed}")
    console.print(f"Created: {artifact.created_at}")
    console.print(f"Param hash: {artifact.param_hash}")
    console.print(f"Output: {artifact.output_path}")
    
    if artifact.tags:
        console.print(f"Tags: {', '.join(artifact.tags)}")
    if artifact.notes:
        console.print(f"\nNotes:\n{artifact.notes}")
    
    if artifact.meta_controls:
        console.print(f"\n[bold]Meta-controls:[/bold]")
        for name, value in artifact.meta_controls.items():
            console.print(f"  {name}: {value:.2f}")
    
    if artifact.metrics:
        console.print(f"\n[bold]Metrics:[/bold]")
        console.print(f"  Edge density: {artifact.metrics.edge_density:.3f}")
        console.print(f"  Entropy: {artifact.metrics.entropy:.3f}")
        console.print(f"  Symmetry: {artifact.metrics.symmetry:.3f}")
        console.print(f"  Color diversity: {artifact.metrics.color_diversity:.3f}")
        console.print(f"  Spatial balance: {artifact.metrics.spatial_balance:.3f}")
    
    # Show replay command
    console.print(f"\n[bold]Replay command:[/bold]")
    console.print(f"  genart lab replay {artifact.artifact_id}")


@lab_app.command("replay")
def lab_replay(
    artifact_id: str = typer.Argument(..., help="Artifact ID"),
):
    """Replay an artifact and verify determinism."""
    try:
        result = replay_artifact(artifact_id)
        
        console = get_console()
        if result["matches"]:
            print_success("Replay successful - deterministic")
        else:
            print_error("Replay hash mismatch - possible nondeterminism")
            console.print(f"Replayed hash: {result['replayed_hash']}")
    except Exception as e:
        print_error(f"Error: {e}")
        raise typer.Exit(1)


@lab_app.command("export")
def lab_export(
    artifact_id: str = typer.Argument(..., help="Artifact ID"),
    out: Path = typer.Option(Path("."), "--out", "-o", help="Output path"),
    zip: bool = typer.Option(False, "--zip", help="Create ZIP archive"),
):
    """Export artifact as portable bundle."""
    try:
        result_path = export_artifact(artifact_id, out, zip=zip)
        print_success(f"Exported to {result_path}")
    except Exception as e:
        print_error(f"Error: {e}")
        raise typer.Exit(1)


@lab_app.command("similar")
def lab_similar(
    artifact_id: str = typer.Argument(..., help="Artifact ID"),
    k: int = typer.Option(12, "--k", "-k", help="Number of similar artifacts"),
):
    """Find similar artifacts."""
    try:
        similar = find_similar_artifacts(artifact_id, k=k)
    except Exception as e:
        print_error(f"Error: {e}")
        raise typer.Exit(1)
    
    if not similar:
        print_info("No similar artifacts found.")
        return
    
    console = get_console()
    console.print(f"\n[bold]Similar to {artifact_id[:8]}:[/bold]\n")
    
    data = []
    for artifact, similarity in similar:
        tags_str = ", ".join(artifact.tags) if artifact.tags else ""
        data.append([
            artifact.artifact_id[:8],
            artifact.sketch_name,
            tags_str,
            f"{similarity:.3f}",
        ])
    
    print_table(data, ["ID", "Sketch", "Tags", "Similarity"])


@lab_app.command("search")
def lab_search(
    where: str = typer.Argument(..., help="WHERE clause (e.g., 'symmetry>0.7 AND entropy<0.4')"),
    order: Optional[str] = typer.Option(None, "--order", help="ORDER BY (e.g., '-symmetry,+entropy')"),
    limit: Optional[int] = typer.Option(None, "--limit", "-n", help="Maximum results"),
):
    """Search artifacts with SQL WHERE clause."""
    try:
        artifacts = search_artifacts(where, order, limit)
    except Exception as e:
        print_error(f"Query error: {e}")
        raise typer.Exit(1)
    
    if not artifacts:
        print_info("No artifacts found.")
        return
    
    console = get_console()
    console.print(f"\n[bold]Found {len(artifacts)} artifact(s):[/bold]\n")
    
    data = []
    for artifact in artifacts:
        symmetry = artifact.metrics.symmetry if artifact.metrics else 0.0
        data.append([
            artifact.artifact_id[:8],
            artifact.sketch_name,
            f"{symmetry:.2f}",
            artifact.created_at.strftime("%Y-%m-%d"),
        ])
    
    print_table(data, ["ID", "Sketch", "Symmetry", "Created"])


@lab_app.command("like")
def lab_like(
    artifact_id: str = typer.Argument(..., help="Artifact ID"),
    intent: Optional[str] = typer.Option(None, "--intent", help="Intent text (e.g., 'less biological, more rigid')"),
    render: Optional[str] = typer.Option(None, "--render", help="Sketch to render with steered meta"),
    explain: bool = typer.Option(False, "--explain", help="Show explanation"),
):
    """Steer from an artifact with intent."""
    settings = APISettings()
    repo = Repository(settings.db_path)
    
    try:
        # Derive meta from artifact
        derived_meta = derive_meta_from_artifact(artifact_id, repo, intent)
        
        if explain:
            explanation = explain_steering(artifact_id, intent, repo)
            console = get_console()
            console.print(f"\n[bold]Steering Explanation:[/bold]")
            console.print(f"Base meta: {explanation['base_meta']}")
            if explanation.get('delta'):
                console.print(f"Delta: {explanation['delta']}")
            console.print(f"Final meta: {explanation['final_meta']}")
        
        console = get_console()
        console.print(f"\n[bold]Derived Meta-Controls:[/bold]")
        for control, value in sorted(derived_meta.items()):
            console.print(f"  {control}: {value:.3f}")
        
        if render:
            # TODO: Trigger render with derived meta
            console.print(f"\n[dim]Render with: genart render {render} --meta {','.join(f'{k}={v:.3f}' for k, v in derived_meta.items())}[/dim]")
    except Exception as e:
        print_error(f"Error: {e}")
        raise typer.Exit(1)


@lab_app.command("prune")
def lab_prune(
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be pruned"),
):
    """Remove artifacts with missing files."""
    db = get_lab_db()
    
    if dry_run:
        # Just count
        artifacts = db.list_artifacts()
        missing = [a for a in artifacts if not Path(a.output_path).exists()]
        console = get_console()
        console.print(f"Would prune {len(missing)} artifacts with missing files")
        return
    
    pruned = db.prune()
    print_success(f"Pruned {pruned} artifacts with missing files")

