"""Root CLI group for Sonar.

Defines the top-level ``sonar`` command group and the global options shared
across every sub-command.  Individual commands register themselves by
importing ``sonar_cli`` and decorating with ``@sonar_cli.command()`` or
``@sonar_cli.group()``.
"""

from __future__ import annotations

import click

from sonar import __version__


@click.group()
@click.version_option(version=__version__, prog_name="sonar")
@click.option(
    "--api-key",
    envvar="SONAR_API_KEY",
    default=None,
    help="Perplexity API key (overrides config and env).",
)
@click.option(
    "--config",
    "config_path",
    default=None,
    type=click.Path(exists=False),
    help="Path to sonar.toml configuration file.",
)
@click.option(
    "--verbose",
    is_flag=True,
    default=False,
    help="Enable detailed debug output.",
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["text", "json", "table"], case_sensitive=False),
    default=None,
    help="Output format (default: text).",
)
@click.option(
    "--no-color",
    is_flag=True,
    default=False,
    help="Disable colored output.",
)
@click.pass_context
def sonar_cli(
    ctx: click.Context,
    api_key: str | None,
    config_path: str | None,
    verbose: bool,
    output_format: str | None,
    no_color: bool,
) -> None:
    """Sonar — Query the Perplexity AI search engine from your terminal."""
    ctx.ensure_object(dict)
    ctx.obj["api_key"] = api_key
    ctx.obj["config_path"] = config_path
    ctx.obj["verbose"] = verbose
    ctx.obj["output_format"] = output_format
    ctx.obj["no_color"] = no_color
