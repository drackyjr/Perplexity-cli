"""Primary entry point for the Sonar CLI application.

This module wires together the root Click group with every registered
command module and provides a resilient ``main()`` function suitable for
use as a ``console_scripts`` entry-point in ``pyproject.toml``.
"""

from __future__ import annotations

import sys

from sonar.console.root import sonar_cli

# Import command modules so their ``@sonar_cli.command()`` / ``@sonar_cli.group()``
# decorators execute and register with the root group.
import sonar.console.ask  # noqa: F401
import sonar.console.background  # noqa: F401
import sonar.console.shell_setup  # noqa: F401


def main() -> None:
    """Primary entry point for the Sonar CLI application.

    Delegates to Click's ``sonar_cli`` group with ``standalone_mode=False``
    so that we can intercept ``SystemExit`` and uncaught exceptions for
    graceful error reporting.
    """
    try:
        sonar_cli(standalone_mode=False)
    except SystemExit as exc:
        sys.exit(exc.code)
    except KeyboardInterrupt:
        # 128 + SIGINT (2) = 130 — standard POSIX exit code for Ctrl-C.
        sys.exit(130)
    except Exception as exc:  # noqa: BLE001
        from sonar.faults.diagnostics import SonarError, handle_fault
        from sonar.rendering.palette import build_console

        if isinstance(exc, SonarError):
            handle_fault(exc)
        else:
            console = build_console()
            console.print(f"[bold red]Unexpected error:[/bold red] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
