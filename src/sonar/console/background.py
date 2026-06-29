"""The ``sonar background`` command group — asynchronous job management.

Provides three sub-commands:

* ``submit`` — create a new background query job.
* ``jobs``   — list existing background jobs.
* ``fetch``  — retrieve the result of a specific job by ID.
"""

from __future__ import annotations

import click

from sonar.console.root import sonar_cli
from sonar.faults.diagnostics import SonarError, handle_fault
from sonar.gateway.transport import PerplexityGateway
from sonar.helpers.intake import gather_message
from sonar.journal.recorder import setup_logging
from sonar.rendering.palette import build_console
from sonar.rendering.presenter import (
    render_job_json,
    render_job_listing_json,
    render_job_listing_table,
    render_job_listing_text,
    render_job_text,
)
from sonar.schema.request import BackgroundJobPayload, Dialogue
from sonar.settings.provider import discover_config_path, load_profile


# ── Group ───────────────────────────────────────────────────────────────────


@sonar_cli.group()
def background() -> None:
    """Manage background (asynchronous) query jobs."""


# ── submit ──────────────────────────────────────────────────────────────────


@background.command()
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
def submit(
    ctx: click.Context,
    question: tuple[str, ...],
    engine: str | None,
    persona: str | None,
    creativity: float | None,
    token_limit: int | None,
    scope: str | None,
    with_images: bool,
    suggest: bool,
    domain_filter: tuple[str, ...],
    recency: str | None,
    no_search: bool,
) -> None:
    """Submit a background query job to Perplexity AI.

    The question can be provided as positional arguments or piped from stdin.
    Returns the job metadata including its ID for later retrieval.

    \b
    Examples
    --------
      sonar background submit "Summarize recent AI research"
      sonar background submit --engine sonar-pro "Deep dive on RISC-V"
    """
    try:
        # ── Gather the user message ─────────────────────────────────────
        message: str = gather_message(question)

        # ── Build profile overrides from CLI flags ──────────────────────
        overrides: dict[str, object] = {}
        if ctx.obj["api_key"] is not None:
            overrides["api_key"] = ctx.obj["api_key"]
        if ctx.obj["output_format"] is not None:
            overrides["format"] = ctx.obj["output_format"]
        if ctx.obj["verbose"]:
            overrides["verbose"] = True

        # ── Resolve configuration profile ───────────────────────────────
        resolved_config_path = discover_config_path(
            explicit=ctx.obj["config_path"],
        )
        profile = load_profile(
            config_path=resolved_config_path,
            overrides=overrides,
        )

        # ── Configure logging ───────────────────────────────────────────
        verbose = profile.verbose or ctx.obj["verbose"]
        setup_logging(verbose=verbose)

        # ── Build conversation list ─────────────────────────────────────
        conversation: list[Dialogue] = []
        if persona is not None:
            conversation.append(
                Dialogue(participant="system", text=persona),
            )
        conversation.append(
            Dialogue(participant="user", text=message),
        )

        # ── Construct the background job payload ────────────────────────
        payload = BackgroundJobPayload(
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

        # ── Submit the job through the gateway ──────────────────────────
        with PerplexityGateway(
            credential=profile.api_key,
            timeout_seconds=profile.timeout_seconds,
        ) as gateway:
            job = gateway.submit_background(payload)

        # ── Render output ───────────────────────────────────────────────
        console = build_console(no_color=ctx.obj["no_color"])
        output_format: str = (
            ctx.obj["output_format"] or getattr(profile, "format", "text") or "text"
        )
        if output_format == "json":
            render_job_json(console, job)
        else:
            render_job_text(console, job)

    except SonarError as exc:
        handle_fault(exc)
        ctx.exit(1)


# ── jobs (list) ─────────────────────────────────────────────────────────────


@background.command(name="jobs")
@click.option(
    "--count",
    type=int,
    default=20,
    help="Maximum number of jobs to list.",
)
@click.option(
    "--cursor",
    default=None,
    help="Pagination cursor for next page.",
)
@click.pass_context
def list_jobs(
    ctx: click.Context,
    count: int,
    cursor: str | None,
) -> None:
    """List background query jobs and their current status.

    \b
    Examples
    --------
      sonar background jobs
      sonar background jobs --count 50
      sonar background jobs --format table
    """
    try:
        # ── Build profile overrides ─────────────────────────────────────
        overrides: dict[str, object] = {}
        if ctx.obj["api_key"] is not None:
            overrides["api_key"] = ctx.obj["api_key"]
        if ctx.obj["output_format"] is not None:
            overrides["format"] = ctx.obj["output_format"]
        if ctx.obj["verbose"]:
            overrides["verbose"] = True

        # ── Resolve configuration profile ───────────────────────────────
        resolved_config_path = discover_config_path(
            explicit=ctx.obj["config_path"],
        )
        profile = load_profile(
            config_path=resolved_config_path,
            overrides=overrides,
        )

        # ── Configure logging ───────────────────────────────────────────
        verbose = profile.verbose or ctx.obj["verbose"]
        setup_logging(verbose=verbose)

        # ── Enumerate jobs through the gateway ──────────────────────────
        with PerplexityGateway(
            credential=profile.api_key,
            timeout_seconds=profile.timeout_seconds,
        ) as gateway:
            listing = gateway.enumerate_background(count=count, cursor=cursor)

        # ── Render output ───────────────────────────────────────────────
        console = build_console(no_color=ctx.obj["no_color"])
        output_format: str = (
            ctx.obj["output_format"] or getattr(profile, "format", "text") or "text"
        )
        if output_format == "json":
            render_job_listing_json(console, listing)
        elif output_format == "table":
            render_job_listing_table(console, listing)
        else:
            render_job_listing_text(console, listing)

    except SonarError as exc:
        handle_fault(exc)
        ctx.exit(1)


# ── fetch ───────────────────────────────────────────────────────────────────


@background.command()
@click.argument("job_id")
@click.pass_context
def fetch(
    ctx: click.Context,
    job_id: str,
) -> None:
    """Retrieve the result of a specific background job.

    \b
    Examples
    --------
      sonar background fetch abc-123-def
      sonar background fetch abc-123-def --format json
    """
    try:
        # ── Build profile overrides ─────────────────────────────────────
        overrides: dict[str, object] = {}
        if ctx.obj["api_key"] is not None:
            overrides["api_key"] = ctx.obj["api_key"]
        if ctx.obj["output_format"] is not None:
            overrides["format"] = ctx.obj["output_format"]
        if ctx.obj["verbose"]:
            overrides["verbose"] = True

        # ── Resolve configuration profile ───────────────────────────────
        resolved_config_path = discover_config_path(
            explicit=ctx.obj["config_path"],
        )
        profile = load_profile(
            config_path=resolved_config_path,
            overrides=overrides,
        )

        # ── Configure logging ───────────────────────────────────────────
        verbose = profile.verbose or ctx.obj["verbose"]
        setup_logging(verbose=verbose)

        # ── Poll the job through the gateway ────────────────────────────
        with PerplexityGateway(
            credential=profile.api_key,
            timeout_seconds=profile.timeout_seconds,
        ) as gateway:
            job = gateway.poll_background(job_id=job_id)

        # ── Render output ───────────────────────────────────────────────
        console = build_console(no_color=ctx.obj["no_color"])
        output_format: str = (
            ctx.obj["output_format"] or getattr(profile, "format", "text") or "text"
        )
        if output_format == "json":
            render_job_json(console, job)
        else:
            render_job_text(console, job)

    except SonarError as exc:
        handle_fault(exc)
        ctx.exit(1)
