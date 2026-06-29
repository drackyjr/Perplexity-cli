"""Output formatters for Sonar CLI results.

Every public function follows the same contract: accept a
:class:`rich.console.Console` and a response model, then write
human-readable (or JSON) output to that console.  No function returns a
value — side-effects only.
"""

from __future__ import annotations

from datetime import datetime, timezone

from rich.console import Console
from rich.table import Table

from sonar.schema.response import (
    BackgroundJobListing,
    BackgroundJobPhase,
    BackgroundJobResult,
    CompletionResult,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_PHASE_STYLES: dict[BackgroundJobPhase, str] = {
    BackgroundJobPhase.DONE: "success",
    BackgroundJobPhase.ERRORED: "danger",
    BackgroundJobPhase.RUNNING: "warning",
    BackgroundJobPhase.QUEUED: "muted",
}


def format_epoch(ts: int) -> str:
    """Convert a Unix timestamp to a human-readable UTC string.

    Parameters
    ----------
    ts:
        Seconds since the Unix epoch.

    Returns
    -------
    str
        Formatted as ``YYYY-MM-DD HH:MM:SS UTC``.
    """
    dt: datetime = datetime.fromtimestamp(ts, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M:%S UTC")


def _phase_markup(phase: BackgroundJobPhase) -> str:
    """Wrap a phase value in the appropriate Rich markup tag."""
    style: str = _PHASE_STYLES.get(phase, "value")
    return f"[{style}]{phase.value}[/{style}]"


def _print_label(console: Console, label: str, value: str) -> None:
    """Print a labelled key-value pair."""
    console.print(f"  [label]{label}:[/label] {value}")


# ---------------------------------------------------------------------------
# Completion renderers
# ---------------------------------------------------------------------------


def render_completion_text(
    console: Console,
    result: CompletionResult,
    *,
    show_sources: bool = False,
) -> None:
    """Render a synchronous completion result as readable text.

    Parameters
    ----------
    console:
        The Rich console to write to.
    result:
        Parsed API response.
    show_sources:
        When ``True``, append numbered citations if the response
        includes any.
    """
    if not result.candidates:
        console.print("[danger]No response received from the engine.[/danger]")
        return

    console.print(result.candidates[0].reply.text)

    if show_sources and result.citations:
        console.print()
        console.print("[heading]Sources[/heading]")
        for i, citation in enumerate(result.citations):
            console.print(
                f"  {i + 1}. [link]{citation.heading}[/link] — {citation.link}"
            )


def render_completion_json(console: Console, result: CompletionResult) -> None:
    """Render a synchronous completion result as pretty-printed JSON.

    Parameters
    ----------
    console:
        The Rich console to write to.
    result:
        Parsed API response.
    """
    console.print_json(result.model_dump_json(by_alias=True, indent=2))


# ---------------------------------------------------------------------------
# Background-job renderers
# ---------------------------------------------------------------------------


def render_job_text(console: Console, job: BackgroundJobResult) -> None:
    """Render a single background job as labelled text.

    If the job has completed successfully and an outcome is attached, the
    first candidate's reply text is printed below the metadata.

    Parameters
    ----------
    console:
        The Rich console to write to.
    job:
        Parsed background-job response.
    """
    _print_label(console, "Job ID", job.job_id)
    _print_label(console, "Engine", job.engine)
    _print_label(console, "Phase", _phase_markup(job.phase))
    _print_label(console, "Submitted", format_epoch(job.submitted_at))

    if job.began_at is not None:
        _print_label(console, "Started", format_epoch(job.began_at))
    if job.finished_at is not None:
        _print_label(console, "Finished", format_epoch(job.finished_at))
    if job.errored_at is not None:
        _print_label(console, "Failed At", format_epoch(job.errored_at))
    if job.fault_detail is not None:
        _print_label(console, "Error", f"[danger]{job.fault_detail}[/danger]")

    if job.phase is BackgroundJobPhase.DONE and job.outcome is not None:
        console.print()
        if job.outcome.candidates:
            console.print(job.outcome.candidates[0].reply.text)


def render_job_json(console: Console, job: BackgroundJobResult) -> None:
    """Render a single background job as pretty-printed JSON.

    Parameters
    ----------
    console:
        The Rich console to write to.
    job:
        Parsed background-job response.
    """
    console.print_json(job.model_dump_json(by_alias=True, indent=2))


# ---------------------------------------------------------------------------
# Job-listing renderers
# ---------------------------------------------------------------------------


def render_job_listing_text(
    console: Console,
    listing: BackgroundJobListing,
) -> None:
    """Render a page of background jobs as labelled text blocks.

    Parameters
    ----------
    console:
        The Rich console to write to.
    listing:
        Parsed listing response.
    """
    if not listing.entries:
        console.print("[muted]No background jobs found.[/muted]")
        return

    console.print(
        f"[heading]Found {len(listing.entries)} background job(s)[/heading]"
    )
    console.print()

    for entry in listing.entries:
        _print_label(console, "Job ID", entry.job_id)
        _print_label(console, "Engine", entry.engine)
        _print_label(console, "Phase", _phase_markup(entry.phase))
        _print_label(console, "Submitted", format_epoch(entry.submitted_at))

        if entry.finished_at is not None:
            _print_label(console, "Finished", format_epoch(entry.finished_at))
        if entry.errored_at is not None:
            _print_label(console, "Failed At", format_epoch(entry.errored_at))

        console.print()

    if listing.continuation:
        console.print(
            f"[muted]More results available. "
            f"Use --cursor {listing.continuation}[/muted]"
        )


def render_job_listing_table(
    console: Console,
    listing: BackgroundJobListing,
) -> None:
    """Render a page of background jobs as a Rich table.

    Parameters
    ----------
    console:
        The Rich console to write to.
    listing:
        Parsed listing response.
    """
    if not listing.entries:
        console.print("[muted]No background jobs found.[/muted]")
        return

    table: Table = Table(
        title=f"Background Jobs ({len(listing.entries)})",
        show_lines=False,
    )
    table.add_column("Job ID", style="accent", no_wrap=True)
    table.add_column("Engine", style="value")
    table.add_column("Phase")
    table.add_column("Submitted", style="muted")
    table.add_column("Completed", style="muted")

    for entry in listing.entries:
        completed: str = ""
        if entry.finished_at is not None:
            completed = format_epoch(entry.finished_at)
        elif entry.errored_at is not None:
            completed = f"[danger]{format_epoch(entry.errored_at)}[/danger]"

        table.add_row(
            entry.job_id,
            entry.engine,
            _phase_markup(entry.phase),
            format_epoch(entry.submitted_at),
            completed,
        )

    console.print(table)

    if listing.continuation:
        console.print(
            f"[muted]More results available. "
            f"Use --cursor {listing.continuation}[/muted]"
        )


def render_job_listing_json(
    console: Console,
    listing: BackgroundJobListing,
) -> None:
    """Render a page of background jobs as pretty-printed JSON.

    Parameters
    ----------
    console:
        The Rich console to write to.
    listing:
        Parsed listing response.
    """
    console.print_json(listing.model_dump_json(by_alias=True, indent=2))
