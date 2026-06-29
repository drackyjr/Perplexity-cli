"""The ``sonar ask`` command — synchronous query against the Perplexity API.

Merges CLI flags with the resolved ``SonarProfile`` to construct a
``CompletionPayload``, sends it through the ``PerplexityGateway``, and
renders the ``CompletionResult`` in the requested output format.
"""

from __future__ import annotations

import click

from sonar.console.root import sonar_cli
from sonar.faults.diagnostics import SonarError, handle_fault
from sonar.gateway.transport import PerplexityGateway
from sonar.helpers.intake import gather_message
from sonar.journal.recorder import setup_logging
from sonar.rendering.palette import build_console
from sonar.rendering.presenter import render_completion_json, render_completion_text
from sonar.schema.request import CompletionPayload, Dialogue
from sonar.settings.provider import discover_config_path, load_profile


@sonar_cli.command()
@click.argument("question", nargs=-1)
@click.option(
    "--engine",
    default=None,
    help="Inference engine/model (e.g. sonar, sonar-pro).",
)
@click.option(
    "--persona",
    default=None,
    help="System prompt to establish context.",
)
@click.option(
    "--creativity",
    type=float,
    default=None,
    help="Response randomness (0.0–2.0).",
)
@click.option(
    "--limit",
    "token_limit",
    type=int,
    default=None,
    help="Maximum tokens in response.",
)
@click.option(
    "--scope",
    type=click.Choice(["web", "academic"], case_sensitive=False),
    default=None,
    help="Search scope.",
)
@click.option(
    "--sources",
    is_flag=True,
    default=False,
    help="Append source citations to output.",
)
@click.option(
    "--with-images",
    is_flag=True,
    default=False,
    help="Include images in search results.",
)
@click.option(
    "--suggest",
    is_flag=True,
    default=False,
    help="Show related questions.",
)
@click.option(
    "--domain-filter",
    multiple=True,
    help="Restrict search to these domains (repeatable).",
)
@click.option(
    "--recency",
    default=None,
    help="Search recency filter (e.g. day, week, month).",
)
@click.option(
    "--no-search",
    is_flag=True,
    default=False,
    help="Disable web search entirely.",
)
@click.pass_context
def ask(
    ctx: click.Context,
    question: tuple[str, ...],
    engine: str | None,
    persona: str | None,
    creativity: float | None,
    token_limit: int | None,
    scope: str | None,
    sources: bool,
    with_images: bool,
    suggest: bool,
    domain_filter: tuple[str, ...],
    recency: str | None,
    no_search: bool,
) -> None:
    """Send a query to Perplexity AI and display the response.

    The question can be provided as positional arguments on the command line
    or piped from stdin.

    \b
    Examples
    --------
      sonar ask "What is the speed of light?"
      echo "Explain quantum entanglement" | sonar ask
      sonar ask --engine sonar-pro --sources "Latest Python release"
    """
    try:
        # ── 1. Gather the user message ──────────────────────────────────
        message: str = gather_message(question)

        # ── 2. Build profile overrides from CLI flags ───────────────────
        overrides: dict[str, object] = {}
        if ctx.obj["api_key"] is not None:
            overrides["api_key"] = ctx.obj["api_key"]
        if ctx.obj["output_format"] is not None:
            overrides["format"] = ctx.obj["output_format"]
        if ctx.obj["verbose"]:
            overrides["verbose"] = True

        # ── 3. Resolve configuration profile ────────────────────────────
        resolved_config_path = discover_config_path(
            explicit=ctx.obj["config_path"],
        )
        profile = load_profile(
            config_path=resolved_config_path,
            overrides=overrides,
        )

        # ── 4. Configure logging ────────────────────────────────────────
        verbose = profile.verbose or ctx.obj["verbose"]
        setup_logging(verbose=verbose)

        # ── 5. Build conversation list ──────────────────────────────────
        conversation: list[Dialogue] = []
        if persona is not None:
            conversation.append(
                Dialogue(participant="system", text=persona),
            )
        conversation.append(
            Dialogue(participant="user", text=message),
        )

        # ── 6. Construct the completion payload ────────────────────────
        payload = CompletionPayload(
            engine=engine or profile.engine,
            conversation=conversation,
            scope=scope or profile.scope,
            creativity=creativity if creativity is not None else profile.creativity,
            token_limit=token_limit if token_limit is not None else profile.token_limit,
            include_images=with_images or profile.include_images,
            include_suggestions=suggest or profile.include_suggestions,
            allowed_domains=list(domain_filter) if domain_filter else None,
            recency_window=recency,
            skip_search=no_search,
        )

        # ── 7–8. Send the request through the gateway ──────────────────
        with PerplexityGateway(
            credential=profile.api_key,
            timeout_seconds=profile.timeout_seconds,
        ) as gateway:
            result = gateway.query(payload)

        # ── 9. Build the Rich console ───────────────────────────────────
        console = build_console(no_color=ctx.obj["no_color"])

        # ── 10. Render output ───────────────────────────────────────────
        output_format: str = (
            ctx.obj["output_format"] or getattr(profile, "format", "text") or "text"
        )
        if output_format == "json":
            render_completion_json(console, result)
        else:
            render_completion_text(console, result, show_sources=sources)

    except SonarError as exc:
        handle_fault(exc)
        ctx.exit(1)
