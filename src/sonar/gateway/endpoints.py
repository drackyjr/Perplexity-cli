"""URL constants and route builder for the Perplexity AI API.

This module centralises every URL the gateway layer needs so that
endpoint changes only require edits in one place.
"""

from __future__ import annotations

PERPLEXITY_ORIGIN: str = "https://api.perplexity.ai"


def build_route(path: str) -> str:
    """Construct a fully-qualified API URL from a relative path.

    Parameters
    ----------
    path:
        A path component that begins with ``/``, e.g. ``/chat/completions``.

    Returns
    -------
    str
        The absolute URL formed by prepending the Perplexity origin.
    """
    return f"{PERPLEXITY_ORIGIN}{path}"


# ---------------------------------------------------------------------------
# Route paths
# ---------------------------------------------------------------------------

SYNC_COMPLETION: str = "/chat/completions"
BACKGROUND_JOBS: str = "/async/chat/completions"


def background_job_detail(job_id: str) -> str:
    """Build URL path for a specific background job.

    Parameters
    ----------
    job_id:
        The opaque identifier returned when a background job is submitted.

    Returns
    -------
    str
        A path like ``/async/chat/completions/<job_id>``.

    Raises
    ------
    ValueError
        If *job_id* is empty or contains path-traversal characters.
    """
    sanitized = job_id.strip().replace("/", "").replace("\\", "").replace("..", "")
    if not sanitized or sanitized != job_id.strip():
        raise ValueError(f"Invalid job identifier: {job_id!r}")
    return f"{BACKGROUND_JOBS}/{sanitized}"
