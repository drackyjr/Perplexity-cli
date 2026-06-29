"""Pydantic v2 models for Perplexity AI API request payloads.

Each model uses human-readable field names internally while serializing
to the exact JSON field names expected by the Perplexity API via
``Field(serialization_alias=...)``.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_serializer,
)


class Dialogue(BaseModel):
    """A single message in a conversation exchange.

    Attributes:
        participant: The role of the message author — one of
            ``'system'``, ``'user'``, or ``'assistant'``.
        text: The textual content of the message.
    """

    model_config = ConfigDict(populate_by_name=True)

    participant: Literal["system", "user", "assistant"] = Field(
        ...,
        serialization_alias="role",
        description="Role of the message author.",
    )
    text: str = Field(
        ...,
        serialization_alias="content",
        description="Textual content of the message.",
    )


class SearchPreferences(BaseModel):
    """Web-search tuning options for a completion request.

    Flat geo-location fields are collapsed into a nested
    ``user_location`` object during serialization to match the API
    contract.

    Attributes:
        context_depth: How much search context to include.
        geo_latitude: User latitude for location-aware results.
        geo_longitude: User longitude for location-aware results.
        geo_country: ISO 3166-1 alpha-2 country code.
        geo_region: Sub-national region string.
        geo_city: City name.
        enhanced_image_relevance: Enable improved image-search ranking.
    """

    model_config = ConfigDict(populate_by_name=True)

    context_depth: Literal["low", "medium", "high"] = Field(
        default="low",
        description="How much search context to include in the response.",
    )
    geo_latitude: float | None = Field(
        default=None,
        description="User latitude for geo-aware results.",
    )
    geo_longitude: float | None = Field(
        default=None,
        description="User longitude for geo-aware results.",
    )
    geo_country: str | None = Field(
        default=None,
        max_length=2,
        min_length=2,
        description="ISO 3166-1 alpha-2 country code.",
    )
    geo_region: str | None = Field(
        default=None,
        description="Sub-national region for geo-aware results.",
    )
    geo_city: str | None = Field(
        default=None,
        description="City name for geo-aware results.",
    )
    enhanced_image_relevance: bool = Field(
        default=False,
        description="Enable improved image-search ranking.",
    )

    @model_serializer
    def _serialize_to_api(self) -> dict[str, Any]:
        """Build the API-shaped dict, nesting geo fields under ``user_location``."""
        payload: dict[str, Any] = {
            "search_context_size": self.context_depth,
        }

        # Construct the nested user_location only when at least one geo
        # field is present.
        location: dict[str, Any] = {}
        if self.geo_latitude is not None:
            location["latitude"] = self.geo_latitude
        if self.geo_longitude is not None:
            location["longitude"] = self.geo_longitude
        if self.geo_country is not None:
            location["country"] = self.geo_country
        if self.geo_region is not None:
            location["region"] = self.geo_region
        if self.geo_city is not None:
            location["city"] = self.geo_city

        if location:
            payload["user_location"] = location

        if self.enhanced_image_relevance:
            payload["image_search_relevance_enhanced"] = True

        return payload


class CompletionPayload(BaseModel):
    """Main chat-completion request body sent to the Perplexity API.

    All optional fields default to ``None`` (or ``False``) and are
    excluded from the serialized payload when unset so only explicitly
    provided parameters are transmitted.

    Attributes:
        engine: Model identifier (e.g. ``'sonar'``, ``'sonar-pro'``).
        conversation: Ordered list of dialogue turns.
        scope: Search mode — ``'web'`` or ``'academic'``.
        token_limit: Maximum number of tokens to generate.
        creativity: Sampling temperature (0 ≤ value < 2).
        nucleus_threshold: Nucleus (top-p) sampling cutoff.
        top_k_filter: Top-k token filtering value.
        stream_response: Whether to stream the response.
        include_images: Return images in the response.
        include_suggestions: Return related follow-up questions.
        allowed_domains: Restrict search to these domains.
        thinking_depth: Reasoning effort level.
        recency_window: Recency filter for search results.
        published_after: Include results published after this date.
        published_before: Include results published before this date.
        updated_after: Include results last updated after this date.
        updated_before: Include results last updated before this date.
        novelty_bias: Presence penalty for token sampling.
        repetition_bias: Frequency penalty for token sampling.
        structured_output: JSON-schema response format specification.
        skip_search: Disable web search entirely.
        auto_search_detection: Let the model decide whether to search.
        web_options: Fine-grained web-search preferences.
    """

    model_config = ConfigDict(populate_by_name=True)

    # ── Required fields ──────────────────────────────────────────────
    engine: str = Field(
        default="sonar",
        serialization_alias="model",
        description="Model identifier.",
    )
    conversation: list[Dialogue] = Field(
        ...,
        serialization_alias="messages",
        description="Ordered conversation turns.",
    )

    # ── Optional scalar fields ───────────────────────────────────────
    scope: str | None = Field(
        default=None,
        serialization_alias="search_mode",
        description="Search mode — 'web' or 'academic'.",
    )
    token_limit: int | None = Field(
        default=None,
        ge=1,
        serialization_alias="max_tokens",
        description="Maximum tokens to generate.",
    )
    creativity: float | None = Field(
        default=None,
        ge=0.0,
        lt=2.0,
        serialization_alias="temperature",
        description="Sampling temperature.",
    )
    nucleus_threshold: float | None = Field(
        default=None,
        serialization_alias="top_p",
        description="Nucleus (top-p) sampling cutoff.",
    )
    top_k_filter: int | None = Field(
        default=None,
        serialization_alias="top_k",
        description="Top-k token filtering value.",
    )
    stream_response: bool = Field(
        default=False,
        serialization_alias="stream",
        description="Stream the response incrementally.",
    )
    include_images: bool = Field(
        default=False,
        serialization_alias="return_images",
        description="Include images in the response.",
    )
    include_suggestions: bool = Field(
        default=False,
        serialization_alias="return_related_questions",
        description="Return related follow-up questions.",
    )
    allowed_domains: list[str] | None = Field(
        default=None,
        serialization_alias="search_domain_filter",
        description="Restrict search to these domains.",
    )
    thinking_depth: Literal["low", "medium", "high"] | None = Field(
        default=None,
        serialization_alias="reasoning_effort",
        description="Reasoning effort level.",
    )
    recency_window: str | None = Field(
        default=None,
        serialization_alias="search_recency_filter",
        description="Recency filter for search results.",
    )
    published_after: str | None = Field(
        default=None,
        serialization_alias="search_after_date_filter",
        description="Include results published after this date.",
    )
    published_before: str | None = Field(
        default=None,
        serialization_alias="search_before_date_filter",
        description="Include results published before this date.",
    )
    updated_after: str | None = Field(
        default=None,
        serialization_alias="last_updated_after_filter",
        description="Include results last updated after this date.",
    )
    updated_before: str | None = Field(
        default=None,
        serialization_alias="last_updated_before_filter",
        description="Include results last updated before this date.",
    )
    novelty_bias: float | None = Field(
        default=None,
        serialization_alias="presence_penalty",
        description="Presence penalty for token sampling.",
    )
    repetition_bias: float | None = Field(
        default=None,
        serialization_alias="frequency_penalty",
        description="Frequency penalty for token sampling.",
    )
    structured_output: dict[str, Any] | None = Field(
        default=None,
        serialization_alias="response_format",
        description="JSON-schema response format specification.",
    )
    skip_search: bool = Field(
        default=False,
        serialization_alias="disable_search",
        description="Disable web search entirely.",
    )
    auto_search_detection: bool = Field(
        default=False,
        serialization_alias="enable_search_classifier",
        description="Let the model decide whether to search.",
    )
    web_options: SearchPreferences | None = Field(
        default=None,
        serialization_alias="web_search_options",
        description="Fine-grained web-search preferences.",
    )

    def to_api_dict(self) -> dict[str, Any]:
        """Serialize to a dict suitable for the Perplexity API.

        Uses serialization aliases as keys and excludes ``None`` values
        and ``False`` boolean flags so only explicitly set parameters
        are included in the payload.

        Returns:
            A JSON-compatible dictionary ready to send as a request body.
        """
        return self.model_dump(
            mode="json",
            by_alias=True,
            exclude_none=True,
            exclude_defaults=False,
        )


class BackgroundJobPayload(BaseModel):
    """Wrapper for submitting an asynchronous (background) completion request.

    Attributes:
        payload: The completion request to execute asynchronously.
    """

    model_config = ConfigDict(populate_by_name=True)

    payload: CompletionPayload = Field(
        ...,
        serialization_alias="request",
        description="The completion request to run asynchronously.",
    )

    def to_api_dict(self) -> dict[str, Any]:
        """Serialize to a dict suitable for the Perplexity API.

        Returns:
            A JSON-compatible dictionary with the ``request`` key.
        """
        return self.model_dump(
            mode="json",
            by_alias=True,
            exclude_none=True,
        )
