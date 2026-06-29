"""Centralised style definitions for Rich console output.

All colours, weights, and decorations used across the CLI live here so
that visual consistency is maintained from a single source of truth.
"""

from __future__ import annotations

import os

from rich.console import Console
from rich.theme import Theme

SONAR_THEME: Theme = Theme(
    {
        "heading": "bold cyan",
        "label": "bold white",
        "value": "white",
        "success": "bold green",
        "warning": "bold yellow",
        "danger": "bold red",
        "muted": "dim white",
        "link": "underline blue",
        "accent": "bold magenta",
    }
)


def build_console(no_color: bool = False) -> Console:
    """Construct a :class:`rich.console.Console` respecting colour preferences.

    Colour output is suppressed when *no_color* is ``True`` **or** when the
    ``NO_COLOR`` environment variable is set to any non-empty value (see
    `<https://no-color.org/>`_).

    Parameters
    ----------
    no_color:
        Explicitly disable colour output regardless of the environment.

    Returns
    -------
    Console
        A ready-to-use Rich console bound to *stdout*.
    """
    force_no_color: bool = no_color or os.environ.get("NO_COLOR", "") != ""
    return Console(
        theme=SONAR_THEME,
        no_color=force_no_color,
        stderr=False,
    )
