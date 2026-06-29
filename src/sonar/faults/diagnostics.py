"""Custom exception hierarchy and Rich-based error reporting for Sonar.

All domain-specific exceptions inherit from :class:`SonarError` and carry
a ``guidance`` string that tells the user how to resolve the problem.
The :func:`handle_fault` helper renders any :class:`SonarError` as a
colour-coded Rich panel without terminating the process.
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.text import Text


# ── Base exception ───────────────────────────────────────────────────


class SonarError(Exception):
    """Base exception for all Sonar-specific errors.

    Attributes:
        guidance: A human-readable hint on how to resolve the problem.
    """

    def __init__(self, message: str, guidance: str = "") -> None:
        super().__init__(message)
        self.guidance: str = guidance

    def __str__(self) -> str:
        return super().__str__()


# ── Credential errors ───────────────────────────────────────────────


class CredentialMissing(SonarError):
    """Raised when no API key can be located.

    The default guidance directs the user to the three supported methods
    of supplying a key: environment variable, CLI flag, or config file.
    """

    _DEFAULT_GUIDANCE: str = (
        "Set the SONAR_API_KEY environment variable, pass --api-key on "
        "the command line, or add api_key to your sonar.toml config file."
    )

    def __init__(
        self,
        message: str = "No API key found",
        guidance: str = "",
    ) -> None:
        super().__init__(
            message,
            guidance=guidance or self._DEFAULT_GUIDANCE,
        )


# ── API rejection errors ────────────────────────────────────────────


class ServiceRejection(SonarError):
    """Raised when the Perplexity API returns an error HTTP status.

    Attributes:
        status_code: The HTTP status code from the API response.
        raw_message: The unprocessed error body returned by the API.
    """

    def __init__(
        self,
        message: str,
        guidance: str,
        *,
        status_code: int,
        raw_message: str,
    ) -> None:
        super().__init__(message, guidance=guidance)
        self.status_code: int = status_code
        self.raw_message: str = raw_message

    @classmethod
    def from_status(cls, status_code: int, message: str) -> ServiceRejection:
        """Create a :class:`ServiceRejection` with status-appropriate guidance.

        Args:
            status_code: The HTTP status code.
            message: The raw error message from the API.

        Returns:
            A fully initialised :class:`ServiceRejection` instance.
        """
        guidance_map: dict[int, str] = {
            401: "Authentication failed — verify your API key is correct and active",
            429: "Rate limit exceeded — pause briefly before retrying",
            400: f"The request was rejected: {message}",
            422: f"Invalid parameters: {message}",
        }

        if status_code in guidance_map:
            guidance = guidance_map[status_code]
        elif status_code >= 500:
            guidance = (
                "The Perplexity service encountered an internal error "
                "— try again later"
            )
        else:
            guidance = f"Unexpected service response ({status_code}): {message}"

        return cls(
            message=f"API error {status_code}: {message}",
            guidance=guidance,
            status_code=status_code,
            raw_message=message,
        )


# ── Network / transport errors ──────────────────────────────────────


class TransportFailure(SonarError):
    """Raised when a network or timeout error prevents communication.

    Attributes:
        cause: The underlying exception that triggered this failure,
            or ``None`` if unavailable.
    """

    def __init__(
        self,
        message: str = "A network error occurred",
        guidance: str = "Check your internet connection and try again.",
        *,
        cause: Exception | None = None,
    ) -> None:
        super().__init__(message, guidance=guidance)
        self.cause: Exception | None = cause


# ── User-input validation errors ────────────────────────────────────


class InvalidInput(SonarError):
    """Raised when user-supplied input fails validation.

    Examples include an empty message body, an unrecognised model name,
    or a temperature value outside the valid range.
    """

    def __init__(
        self,
        message: str,
        guidance: str = "Please review the input and try again.",
    ) -> None:
        super().__init__(message, guidance=guidance)


# ── Rich error display ──────────────────────────────────────────────

_console = Console(stderr=True)


def handle_fault(error: SonarError) -> None:
    """Render a :class:`SonarError` as a colour-coded Rich panel.

    The panel is printed to *stderr* and includes:

    * A red-bordered box titled **Error**.
    * The exception class name and message inside the box.
    * The ``guidance`` text rendered in a dim style beneath the box.

    This function does **not** call :func:`sys.exit`; the caller is
    responsible for deciding how to proceed after the error is displayed.

    Args:
        error: The Sonar exception to display.
    """
    error_type = type(error).__name__
    body = Text.assemble(
        (error_type, "bold red"),
        "\n",
        (str(error), "white"),
    )

    panel = Panel(
        body,
        title="Error",
        border_style="red",
        expand=False,
    )
    _console.print(panel)

    if error.guidance:
        _console.print(Text(error.guidance, style="dim"))
