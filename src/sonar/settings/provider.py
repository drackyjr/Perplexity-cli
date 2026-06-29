"""Configuration provider for Sonar CLI.

Loads and validates settings from three layered sources (lowest → highest
priority):

1. TOML configuration file (``sonar.toml``)
2. Environment variables (``SONAR_*`` prefix, handled by *pydantic-settings*)
3. Programmatic *overrides* dictionary

The public entry-point is :func:`load_profile`, which returns a fully
validated :class:`SonarProfile` instance ready for use across the
application.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from sonar.faults.diagnostics import CredentialMissing

# ---------------------------------------------------------------------------
# TOML parser – stdlib on 3.11+, ``tomli`` backport on 3.10
# ---------------------------------------------------------------------------
if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # type: ignore[import-untyped]

# ---------------------------------------------------------------------------
# Allowed values
# ---------------------------------------------------------------------------
_VALID_ENGINES: frozenset[str] = frozenset(
    {
        "sonar",
        "sonar-pro",
        "sonar-deep-research",
        "sonar-reasoning",
        "sonar-reasoning-pro",
    }
)

_VALID_FORMATS: frozenset[str] = frozenset({"text", "json", "table"})
_VALID_SCOPES: frozenset[str] = frozenset({"web", "academic"})


# ---------------------------------------------------------------------------
# Settings model
# ---------------------------------------------------------------------------
class SonarProfile(BaseSettings):
    """Validated configuration profile for the Sonar CLI.

    Field values are resolved from environment variables whose names
    carry the ``SONAR_`` prefix (e.g. ``SONAR_API_KEY``).  A ``.env``
    file in the working directory is also read automatically.
    """

    model_config = SettingsConfigDict(
        env_prefix="SONAR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_key: str = Field(
        default="",
        description="Perplexity API key.",
        alias="SONAR_API_KEY",
    )
    engine: str = Field(
        default="sonar",
        description="Model name to use for completions.",
        alias="SONAR_ENGINE",
    )
    timeout_seconds: int = Field(
        default=30,
        description="HTTP request timeout in seconds.",
        alias="SONAR_TIMEOUT",
    )
    creativity: float = Field(
        default=0.2,
        description="Sampling temperature (0 ≤ creativity < 2.0).",
        alias="SONAR_CREATIVITY",
    )
    token_limit: int = Field(
        default=1000,
        description="Maximum number of tokens in the response.",
        alias="SONAR_TOKEN_LIMIT",
    )
    format: str = Field(
        default="text",
        description="Output format: text, json, or table.",
        alias="SONAR_FORMAT",
    )
    scope: str = Field(
        default="web",
        description="Search mode: web or academic.",
        alias="SONAR_SCOPE",
    )
    nucleus_threshold: float = Field(
        default=0.9,
        description="Nucleus-sampling probability mass (top_p).",
    )
    top_k_filter: int = Field(
        default=0,
        description="Top-k token filtering (0 = disabled).",
    )
    include_images: bool = Field(
        default=False,
        description="Include images in the response.",
    )
    include_suggestions: bool = Field(
        default=False,
        description="Include follow-up query suggestions.",
    )
    verbose: bool = Field(
        default=False,
        description="Enable verbose (debug-level) output.",
        alias="SONAR_VERBOSE",
    )

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------
    @field_validator("creativity")
    @classmethod
    def _check_creativity(cls, value: float) -> float:
        """Ensure creativity (temperature) is in [0, 2.0)."""
        if value < 0 or value >= 2.0:
            raise ValueError(
                f"creativity must be >= 0 and < 2.0, got {value}"
            )
        return value

    @field_validator("token_limit")
    @classmethod
    def _check_token_limit(cls, value: int) -> int:
        """Ensure token_limit is at least 1."""
        if value < 1:
            raise ValueError(f"token_limit must be >= 1, got {value}")
        return value

    @field_validator("format")
    @classmethod
    def _check_format(cls, value: str) -> str:
        """Ensure format is one of the supported output formats."""
        normalised = value.lower()
        if normalised not in _VALID_FORMATS:
            raise ValueError(
                f"format must be one of {sorted(_VALID_FORMATS)}, "
                f"got {value!r}"
            )
        return normalised

    @field_validator("scope")
    @classmethod
    def _check_scope(cls, value: str) -> str:
        """Ensure scope is a recognised search mode."""
        normalised = value.lower()
        if normalised not in _VALID_SCOPES:
            raise ValueError(
                f"scope must be one of {sorted(_VALID_SCOPES)}, "
                f"got {value!r}"
            )
        return normalised

    @field_validator("engine")
    @classmethod
    def _check_engine(cls, value: str) -> str:
        """Ensure engine is a known Perplexity model identifier."""
        normalised = value.lower()
        if normalised not in _VALID_ENGINES:
            raise ValueError(
                f"engine must be one of {sorted(_VALID_ENGINES)}, "
                f"got {value!r}"
            )
        return normalised


# ---------------------------------------------------------------------------
# Configuration file discovery
# ---------------------------------------------------------------------------
_CONFIG_FILENAME: str = "sonar.toml"

_SEARCH_PATHS: tuple[Path, ...] = (
    Path.cwd() / _CONFIG_FILENAME,
    Path.home() / ".config" / "sonar" / _CONFIG_FILENAME,
)


def discover_config_path(explicit: str | None = None) -> Path | None:
    """Locate the TOML configuration file.

    Parameters
    ----------
    explicit:
        An explicitly supplied path.  When given, it is resolved to an
        absolute path and validated for existence.

    Returns
    -------
    Path | None
        Absolute path to the first configuration file found, or
        ``None`` when no configuration file exists.

    Raises
    ------
    FileNotFoundError
        If *explicit* is provided but the file does not exist.
    """
    if explicit is not None:
        resolved = Path(explicit).resolve()
        if not resolved.is_file():
            raise FileNotFoundError(
                f"Specified config file does not exist: {resolved}"
            )
        return resolved

    for candidate in _SEARCH_PATHS:
        if candidate.is_file():
            return candidate.resolve()

    return None


# ---------------------------------------------------------------------------
# Profile loader
# ---------------------------------------------------------------------------
def load_profile(
    config_path: str | None = None,
    overrides: dict[str, Any] | None = None,
) -> SonarProfile:
    """Build a fully-validated :class:`SonarProfile`.

    Resolution order (lowest → highest priority):

    1. Values read from a ``sonar.toml`` file.
    2. Environment variables (``SONAR_*``), handled automatically by
       *pydantic-settings* during model construction.
    3. Explicit *overrides* passed by the caller.

    Parameters
    ----------
    config_path:
        Optional explicit path to a TOML configuration file.
    overrides:
        Optional dictionary of field values that take the highest
        priority.

    Returns
    -------
    SonarProfile
        A validated settings instance ready for use.

    Raises
    ------
    CredentialMissing
        If the resolved ``api_key`` is empty after all sources have
        been merged.
    """
    toml_values: dict[str, Any] = {}

    # --- 1. Read TOML file (lowest priority) ---
    found = discover_config_path(config_path)
    if found is not None:
        with open(found, "rb") as fh:
            toml_values = tomllib.load(fh)

    # --- 2. Merge overrides on top of TOML values ---
    merged: dict[str, Any] = {**toml_values, **(overrides or {})}

    # --- 3. Construct the profile (env vars applied by pydantic-settings) ---
    profile = SonarProfile(**merged)

    # --- 4. Validate that an API key is present ---
    if not profile.api_key:
        raise CredentialMissing(
            "API key is required. Set the SONAR_API_KEY environment "
            "variable, add 'api_key' to your sonar.toml, or pass it "
            "explicitly."
        )

    return profile
