"""Pydantic v2 models for Perplexity AI API response payloads.

Each model uses human-readable field names internally while accepting
the original API JSON keys via ``Field(validation_alias=...)``.
``populate_by_name=True`` ensures both the internal name and the API
alias work for deserialization.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from sonar.schema.request import Dialogue


# ── Token usage ──────────────────────────────────────────────────────


class TokenUsage(BaseModel):
    """Token-usage statistics returned alongside a completion.

    Attributes:
        input_tokens: Tokens consumed by the prompt.
        output_tokens: Tokens produced in the completion.
        combined_tokens: Sum of input and output tokens.
        queries_made: Number of search queries the model issued.
        citation_count: Tokens attributed to inline citations.
        reasoning_count: Tokens spent on chain-of-thought reasoning.
        context_size: Label for the search-context size used.
    """

    model_config = ConfigDict(populate_by_name=True)

    input_tokens: int = Field(
        ...,
        validation_alias="prompt_tokens",
        serialization_alias="prompt_tokens",
        description="Tokens consumed by the prompt.",
    )
    output_tokens: int = Field(
        ...,
        validation_alias="completion_tokens",
        serialization_alias="completion_tokens",
        description="Tokens produced in the completion.",
    )
    combined_tokens: int = Field(
        ...,
        validation_alias="total_tokens",
        serialization_alias="total_tokens",
        description="Sum of input and output tokens.",
    )
    queries_made: int | None = Field(
        default=None,
        validation_alias="num_search_queries",
        serialization_alias="num_search_queries",
        description="Number of search queries issued.",
    )
    citation_count: int | None = Field(
        default=None,
        validation_alias="citation_tokens",
        serialization_alias="citation_tokens",
        description="Tokens attributed to inline citations.",
    )
    reasoning_count: int | None = Field(
        default=None,
        validation_alias="reasoning_tokens",
        serialization_alias="reasoning_tokens",
        description="Tokens spent on chain-of-thought reasoning.",
    )
    context_size: str | None = Field(
        default=None,
        validation_alias="search_context_size",
        serialization_alias="search_context_size",
        description="Label for the search-context size used.",
    )


# ── Completion choices ───────────────────────────────────────────────


class Candidate(BaseModel):
    """A single completion candidate (choice) returned by the API.

    Attributes:
        position: Zero-based index of this candidate.
        reply: The generated message.
        stop_reason: Why generation stopped (e.g. ``'stop'``, ``'length'``).
    """

    model_config = ConfigDict(populate_by_name=True)

    position: int = Field(
        ...,
        validation_alias="index",
        serialization_alias="index",
        description="Zero-based index of this candidate.",
    )
    reply: Dialogue = Field(
        ...,
        validation_alias="message",
        serialization_alias="message",
        description="The generated message.",
    )
    stop_reason: str | None = Field(
        default=None,
        validation_alias="finish_reason",
        serialization_alias="finish_reason",
        description="Reason generation stopped.",
    )


# ── Citations ────────────────────────────────────────────────────────


class Citation(BaseModel):
    """A single search-result citation accompanying a completion.

    Attributes:
        heading: Title of the cited resource.
        link: URL of the cited resource.
        published: Publication date string, if available.
    """

    model_config = ConfigDict(populate_by_name=True)

    heading: str = Field(
        ...,
        validation_alias="title",
        serialization_alias="title",
        description="Title of the cited resource.",
    )
    link: str = Field(
        ...,
        validation_alias="url",
        serialization_alias="url",
        description="URL of the cited resource.",
    )
    published: str | None = Field(
        default=None,
        validation_alias="date",
        serialization_alias="date",
        description="Publication date string.",
    )


# ── Completion result ────────────────────────────────────────────────


class CompletionResult(BaseModel):
    """The top-level response from a chat-completion request.

    Attributes:
        identifier: Unique response identifier.
        engine: Model that generated the completion.
        generated_at: Unix timestamp when the response was created.
        token_stats: Token-usage breakdown.
        kind: Object type label (always ``'chat.completion'``).
        candidates: List of generated candidates.
        citations: Search-result citations, if any.
    """

    model_config = ConfigDict(populate_by_name=True)

    identifier: str = Field(
        ...,
        validation_alias="id",
        serialization_alias="id",
        description="Unique response identifier.",
    )
    engine: str = Field(
        ...,
        validation_alias="model",
        serialization_alias="model",
        description="Model that generated the completion.",
    )
    generated_at: int = Field(
        ...,
        validation_alias="created",
        serialization_alias="created",
        description="Unix timestamp of response creation.",
    )
    token_stats: TokenUsage = Field(
        ...,
        validation_alias="usage",
        serialization_alias="usage",
        description="Token-usage breakdown.",
    )
    kind: str = Field(
        default="chat.completion",
        validation_alias="object",
        serialization_alias="object",
        description="Object type label.",
    )
    candidates: list[Candidate] = Field(
        ...,
        validation_alias="choices",
        serialization_alias="choices",
        description="Generated candidates.",
    )
    citations: list[Citation] | None = Field(
        default=None,
        validation_alias="search_results",
        serialization_alias="search_results",
        description="Search-result citations.",
    )


# ── Background-job models ───────────────────────────────────────────


class BackgroundJobPhase(StrEnum):
    """Lifecycle phase of an asynchronous background job.

    Values correspond to the status strings returned by the API.
    """

    QUEUED = "CREATED"
    RUNNING = "IN_PROGRESS"
    DONE = "COMPLETED"
    ERRORED = "FAILED"


class BackgroundJobResult(BaseModel):
    """Full details for a single background job, including its response.

    Attributes:
        job_id: Unique job identifier.
        engine: Model used for the job.
        submitted_at: Unix timestamp when the job was created.
        began_at: Unix timestamp when processing started.
        finished_at: Unix timestamp when the job completed.
        errored_at: Unix timestamp when the job failed.
        phase: Current lifecycle phase.
        outcome: The completion result, once finished.
        fault_detail: Human-readable error message on failure.
    """

    model_config = ConfigDict(populate_by_name=True)

    job_id: str = Field(
        ...,
        validation_alias="id",
        serialization_alias="id",
        description="Unique job identifier.",
    )
    engine: str = Field(
        ...,
        validation_alias="model",
        serialization_alias="model",
        description="Model used for the job.",
    )
    submitted_at: int = Field(
        ...,
        validation_alias="created_at",
        serialization_alias="created_at",
        description="Unix timestamp of job creation.",
    )
    began_at: int | None = Field(
        default=None,
        validation_alias="started_at",
        serialization_alias="started_at",
        description="Unix timestamp when processing started.",
    )
    finished_at: int | None = Field(
        default=None,
        validation_alias="completed_at",
        serialization_alias="completed_at",
        description="Unix timestamp of job completion.",
    )
    errored_at: int | None = Field(
        default=None,
        validation_alias="failed_at",
        serialization_alias="failed_at",
        description="Unix timestamp of job failure.",
    )
    phase: BackgroundJobPhase = Field(
        ...,
        validation_alias="status",
        serialization_alias="status",
        description="Current lifecycle phase.",
    )
    outcome: CompletionResult | None = Field(
        default=None,
        validation_alias="response",
        serialization_alias="response",
        description="The completion result.",
    )
    fault_detail: str = Field(
        default="",
        validation_alias="error_message",
        serialization_alias="error_message",
        description="Human-readable error message on failure.",
    )


class BackgroundJobSummary(BaseModel):
    """Lightweight summary of a background job (no response body).

    Used in listing endpoints where the full response payload is not
    included.

    Attributes:
        job_id: Unique job identifier.
        engine: Model used for the job.
        submitted_at: Unix timestamp when the job was created.
        began_at: Unix timestamp when processing started.
        finished_at: Unix timestamp when the job completed.
        errored_at: Unix timestamp when the job failed.
        phase: Current lifecycle phase.
    """

    model_config = ConfigDict(populate_by_name=True)

    job_id: str = Field(
        ...,
        validation_alias="id",
        serialization_alias="id",
        description="Unique job identifier.",
    )
    engine: str = Field(
        ...,
        validation_alias="model",
        serialization_alias="model",
        description="Model used for the job.",
    )
    submitted_at: int = Field(
        ...,
        validation_alias="created_at",
        serialization_alias="created_at",
        description="Unix timestamp of job creation.",
    )
    began_at: int | None = Field(
        default=None,
        validation_alias="started_at",
        serialization_alias="started_at",
        description="Unix timestamp when processing started.",
    )
    finished_at: int | None = Field(
        default=None,
        validation_alias="completed_at",
        serialization_alias="completed_at",
        description="Unix timestamp of job completion.",
    )
    errored_at: int | None = Field(
        default=None,
        validation_alias="failed_at",
        serialization_alias="failed_at",
        description="Unix timestamp of job failure.",
    )
    phase: BackgroundJobPhase = Field(
        ...,
        validation_alias="status",
        serialization_alias="status",
        description="Current lifecycle phase.",
    )


class BackgroundJobListing(BaseModel):
    """Paginated listing of background jobs.

    Attributes:
        continuation: Opaque token for fetching the next page, or
            ``None`` when there are no more results.
        entries: The background-job summaries on this page.
    """

    model_config = ConfigDict(populate_by_name=True)

    continuation: str | None = Field(
        default=None,
        validation_alias="next_token",
        serialization_alias="next_token",
        description="Opaque pagination token.",
    )
    entries: list[BackgroundJobSummary] = Field(
        ...,
        validation_alias="requests",
        serialization_alias="requests",
        description="Background-job summaries.",
    )
