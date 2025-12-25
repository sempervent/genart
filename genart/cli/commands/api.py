"""API server commands."""

import typer
from pathlib import Path
from typing import Optional
import json

from genart.api.settings import APISettings
from genart.api.db.schema import init_db
from genart.api.app import create_app
from genart.cli.utils import get_console, print_success, print_error, print_info

api_app = typer.Typer(name="api", help="HTTP API server")


@api_app.command("init-db")
def init_database(
    db: Optional[Path] = typer.Option(None, "--db", help="Database path"),
):
    """Initialize database schema."""
    console = get_console()
    
    settings = APISettings()
    db_path = db if db else settings.db_path
    
    console.print(f"[bold]Initializing database: {db_path}[/bold]")
    
    try:
        init_db(db_path)
        print_success(f"Database initialized at {db_path}")
    except Exception as e:
        print_error(f"Failed to initialize database: {e}")
        raise typer.Exit(1)


@api_app.command("run")
def run_server(
    host: str = typer.Option("127.0.0.1", "--host", help="Host to bind"),
    port: int = typer.Option(8000, "--port", help="Port to bind"),
    reload: bool = typer.Option(False, "--reload", help="Enable auto-reload"),
    db: Optional[Path] = typer.Option(None, "--db", help="Database path"),
):
    """Run API server."""
    import uvicorn
    
    settings = APISettings()
    if db:
        settings.db_path = db
    settings.host = host
    settings.port = port
    settings.reload = reload
    
    # Ensure database exists
    if not settings.db_path.exists():
        from genart.cli.utils import get_console
        console = get_console()
        console.print(f"[yellow]Database not found, initializing...[/yellow]")
        init_db(settings.db_path)
    
    app = create_app(settings)
    
    print_success(f"Starting API server on http://{host}:{port}")
    print_info(f"Database: {settings.db_path}")
    print_info(f"Artifacts: {settings.artifacts_dir}")
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=reload,
    )


@api_app.command("doctor")
def doctor():
    """Check API setup and dependencies."""
    console = get_console()
    issues = []
    
    # Check dependencies
    console.print("[bold]Checking dependencies...[/bold]")
    try:
        import fastapi
        console.print(f"  [green]✓[/green] fastapi {fastapi.__version__}")
    except ImportError:
        console.print("  [red]✗[/red] fastapi not installed")
        issues.append("fastapi not installed")
    
    try:
        import uvicorn
        console.print(f"  [green]✓[/green] uvicorn {uvicorn.__version__}")
    except ImportError:
        console.print("  [red]✗[/red] uvicorn not installed")
        issues.append("uvicorn not installed")
    
    # Check settings
    console.print("\n[bold]Checking configuration...[/bold]")
    settings = APISettings()
    
    # Database
    db_path = settings.db_path
    console.print(f"  Database: {db_path}")
    if db_path.exists():
        console.print("  [green]✓[/green] Database exists")
    else:
        console.print("  [yellow]⚠[/yellow] Database does not exist (run 'genart api init-db')")
    
    # Check writability
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        test_file = db_path.parent / ".test_write"
        test_file.write_text("test")
        test_file.unlink()
        console.print("  [green]✓[/green] Database directory is writable")
    except Exception as e:
        console.print(f"  [red]✗[/red] Database directory not writable: {e}")
        issues.append(f"Database directory not writable: {e}")
    
    # Artifacts directory
    artifacts_dir = settings.artifacts_dir
    console.print(f"  Artifacts: {artifacts_dir}")
    try:
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        test_file = artifacts_dir / ".test_write"
        test_file.write_text("test")
        test_file.unlink()
        console.print("  [green]✓[/green] Artifacts directory is writable")
    except Exception as e:
        console.print(f"  [red]✗[/red] Artifacts directory not writable: {e}")
        issues.append(f"Artifacts directory not writable: {e}")
    
    # Check sketches
    console.print("\n[bold]Checking sketches...[/bold]")
    from genart.core.registry import get_registry
    registry = get_registry()
    registry.discover_builtin()
    sketch_count = len(registry.list())
    console.print(f"  [green]✓[/green] Found {sketch_count} sketches")
    
    # Summary
    console.print("\n[bold]Summary:[/bold]")
    if issues:
        print_error(f"Found {len(issues)} issues:")
        for issue in issues:
            console.print(f"  • {issue}")
        raise typer.Exit(1)
    else:
        print_success("All checks passed!")


@api_app.command("openapi")
def openapi(
    out: Optional[Path] = typer.Option(None, "--out", "-o", help="Output file (default: stdout)"),
):
    """Dump OpenAPI schema."""
    settings = APISettings()
    app = create_app(settings)
    
    schema = app.openapi()
    
    if out:
        with open(out, 'w') as f:
            json.dump(schema, f, indent=2)
        print_success(f"OpenAPI schema written to {out}")
    else:
        print(json.dumps(schema, indent=2))

