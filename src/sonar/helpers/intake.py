"""User input intake utilities.

Provides a single helper — :func:`gather_message` — that resolves the
user's query from either positional CLI arguments or piped standard
input.  This keeps the CLI layer free from low-level I/O logic.

Typical usage::

    from sonar.helpers.intake import gather_message

    query = gather_message(ctx.args)
"""

from __future__ import annotations

import sys

from sonar.faults.diagnostics import InvalidInput


def gather_message(arguments: tuple[str, ...]) -> str:
    """Resolve a user query from CLI arguments or *stdin*.

    Resolution order:

    1. If *arguments* contains non-empty strings they are joined with a
       single space and returned directly.
    2. Otherwise, if *stdin* is **not** a TTY (i.e. input is piped),
       the full contents of *stdin* are read and stripped of leading /
       trailing whitespace.
    3. If neither source yields a non-empty string, an
       :class:`~sonar.faults.diagnostics.InvalidInput` exception is
       raised.

    Parameters
    ----------
    arguments:
        Positional arguments captured by the CLI framework (typically
        ``ctx.args`` or a Click variadic argument tuple).

    Returns
    -------
    str
        The resolved, non-empty query string.

    Raises
    ------
    InvalidInput
        When no query text can be obtained from any source.
    """
    # --- 1. Try CLI arguments ---
    if arguments:
        joined = " ".join(arguments).strip()
        if joined:
            return joined

    # --- 2. Try piped stdin ---
    if not sys.stdin.isatty():
        piped = sys.stdin.read().strip()
        if piped:
            return piped

    # --- 3. Nothing available — raise ---
    raise InvalidInput(
        "No query provided — pass your question as an argument or "
        "pipe it via stdin"
    )
