"""
CLI wrapper that applies the patch before delegating to ADK.

This module provides the `adk-patched` command that serves as a
drop-in replacement for `adk web`, with the save bug fix applied.

Usage:
    adk-patched web ./agents --port 8000
    adk-patched --version
    adk-patched --help
"""

from __future__ import annotations

import sys
from typing import Optional

import click


@click.group(invoke_without_command=True)
@click.option("--version", "-V", is_flag=True, help="Show version and exit.")
@click.pass_context
def main(ctx: click.Context, version: bool) -> None:
    """
    ADK with save patch - fixes Visual Builder save bug (Issue #3666).

    This is a drop-in replacement for the `adk` command that automatically
    applies a fix for the Visual Builder save functionality.

    Examples:

        # Start Visual Builder with fix
        adk-patched web ./agents

        # Start on specific port
        adk-patched web ./agents --port 8080

        # Show version
        adk-patched --version
    """
    if version:
        from adk_save_patch import __version__

        click.echo(f"adk-save-patch v{__version__}")
        try:
            import google.adk

            adk_version = getattr(google.adk, "__version__", "unknown")
            click.echo(f"google-adk v{adk_version}")
        except ImportError:
            click.echo("google-adk: not installed")
        ctx.exit(0)

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.command()
@click.argument("agents_dir", type=click.Path(exists=True), default=".")
@click.option("--port", "-p", default=8000, help="Port to run on (default: 8000)")
@click.option(
    "--host", "-h", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)"
)
@click.option(
    "--log-level",
    "-l",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False),
    default="INFO",
    help="Logging level (default: INFO)",
)
@click.option(
    "--session-db-url",
    default=None,
    help="Database URL for session storage",
)
@click.option(
    "--allow-origins",
    default="*",
    help="CORS allowed origins (default: *)",
)
@click.option(
    "--trace-to-cloud/--no-trace-to-cloud",
    default=False,
    help="Enable Cloud Trace integration",
)
@click.option(
    "--reload/--no-reload",
    default=False,
    help="Enable auto-reload on file changes",
)
def web(
    agents_dir: str,
    port: int,
    host: str,
    log_level: str,
    session_db_url: Optional[str],
    allow_origins: str,
    trace_to_cloud: bool,
    reload: bool,
) -> None:
    """
    Start the Visual Builder with save fix applied.

    AGENTS_DIR is the directory containing your agent definitions.
    Each subdirectory should contain either agent.py or root_agent.yaml.

    Examples:

        # Start with default settings
        adk-patched web ./agents

        # Start on a different port
        adk-patched web ./agents --port 8080

        # Enable debug logging
        adk-patched web ./agents --log-level DEBUG

        # Enable auto-reload for development
        adk-patched web ./agents --reload
    """
    import logging

    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    # Import and apply patch
    import adk_save_patch
    from adk_save_patch import is_patched

    if is_patched():
        click.echo(
            click.style(
                f"adk-save-patch v{adk_save_patch.__version__}: Patch applied",
                fg="green",
            )
        )
    else:
        click.echo(
            click.style(
                "adk-save-patch: Warning - patch may not have applied correctly",
                fg="yellow",
            )
        )

    # Import ADK web server
    try:
        from google.adk.cli.cli_tools_click import run_cli
    except ImportError:
        click.echo(
            click.style(
                "Error: google-adk is not installed. Install with: pip install google-adk",
                fg="red",
            )
        )
        sys.exit(1)

    # Build arguments for ADK CLI
    args = ["web", agents_dir, "--port", str(port), "--host", host]

    if session_db_url:
        args.extend(["--session_db_url", session_db_url])

    if allow_origins != "*":
        args.extend(["--allow_origins", allow_origins])

    if trace_to_cloud:
        args.append("--trace_to_cloud")

    if reload:
        args.append("--reload")

    click.echo(f"Starting Visual Builder on http://{host}:{port}/dev-ui")
    click.echo(f"Agents directory: {agents_dir}")
    click.echo("")

    # Run ADK CLI - the patch is already applied via import
    sys.argv = ["adk"] + args[1:]  # Replace argv to simulate calling adk directly

    try:
        run_cli()
    except SystemExit:
        # ADK CLI may call sys.exit - this is normal
        pass
    except Exception as e:
        click.echo(click.style(f"Error starting Visual Builder: {e}", fg="red"))
        sys.exit(1)


if __name__ == "__main__":
    main()
