"""httpx-based HTTP transport for the Perplexity AI API.

:class:`PerplexityGateway` is the sole network boundary in Sonar.  All
API calls funnel through :pymeth:`_dispatch`, which handles retries,
back-off, and error translation so that callers only ever see domain-level
exceptions.
"""

from __future__ import annotations

import logging
import time
from types import TracebackType
from typing import Any, Self

import httpx

from sonar.faults.diagnostics import ServiceRejection, TransportFailure
from sonar.gateway.endpoints import (
    BACKGROUND_JOBS,
    SYNC_COMPLETION,
    background_job_detail,
    build_route,
)
from sonar.schema.request import BackgroundJobPayload, CompletionPayload
from sonar.schema.response import (
    BackgroundJobListing,
    BackgroundJobResult,
    CompletionResult,
)

_MAX_ATTEMPTS: int = 3
"""Number of total attempts (initial + retries) for retriable status codes."""


class PerplexityGateway:
    """Synchronous HTTP client for the Perplexity AI chat API.

    Use as a context manager to ensure the underlying connection pool is
    released on exit::

        with PerplexityGateway(credential="sk-...") as gw:
            result = gw.query(payload)

    Parameters
    ----------
    credential:
        A Perplexity API key (``sk-…``).
    timeout_seconds:
        Total request timeout in seconds.  The *connect* timeout is
        hard-coded to 10 s regardless of this value.
    """

    def __init__(self, credential: str, timeout_seconds: int = 30) -> None:
        self._credential: str = credential
        self._client: httpx.Client = httpx.Client(
            timeout=httpx.Timeout(timeout_seconds, connect=10.0),
            headers={
                "Authorization": f"Bearer {credential}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            follow_redirects=True,
            limits=httpx.Limits(
                max_connections=10,
                max_keepalive_connections=5,
            ),
        )
        self._log: logging.Logger = logging.getLogger("sonar.gateway")

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self._client.close()

    # ------------------------------------------------------------------
    # Internal dispatch
    # ------------------------------------------------------------------

    def _dispatch(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Send an HTTP request through the Perplexity API with retry logic.

        Retries up to :data:`_MAX_ATTEMPTS` times on ``429`` and ``5xx``
        responses using exponential back-off (2 ** attempt seconds).

        Parameters
        ----------
        method:
            HTTP verb (``GET``, ``POST``, etc.).
        path:
            Relative API path — will be expanded via :func:`build_route`.
        body:
            Optional JSON request body.
        params:
            Optional query-string parameters.

        Returns
        -------
        dict
            The parsed JSON response body.

        Raises
        ------
        TransportFailure
            On network-level errors (timeouts, DNS, TLS, etc.).
        ServiceRejection
            When the API returns a non-2xx status that is not retriable
            (or retries are exhausted).
        """
        url: str = build_route(path)
        self._log.debug("Dispatching %s %s", method, url)

        last_response: httpx.Response | None = None

        for attempt in range(_MAX_ATTEMPTS):
            try:
                response: httpx.Response = self._client.request(
                    method,
                    url,
                    json=body,
                    params=params,
                )
            except httpx.TimeoutException as exc:
                raise TransportFailure(
                    "Request timed out. Consider increasing --timeout or "
                    "check your network connection.",
                ) from exc
            except httpx.HTTPError as exc:
                raise TransportFailure(str(exc)) from exc

            last_response = response

            # Successful response — short-circuit immediately.
            if response.is_success:
                return response.json()  # type: ignore[no-any-return]

            # Retriable status codes: 429 (rate limit) and 5xx (server).
            if response.status_code == 429 or response.status_code >= 500:
                if attempt < _MAX_ATTEMPTS - 1:
                    wait: float = 2.0 ** attempt
                    self._log.warning(
                        "Received %d from %s — retrying in %.0f s "
                        "(attempt %d/%d)",
                        response.status_code,
                        url,
                        wait,
                        attempt + 1,
                        _MAX_ATTEMPTS,
                    )
                    time.sleep(wait)
                    continue

            # Non-retriable status or retries exhausted — bail out.
            break

        # If we get here, the last response was not successful.
        assert last_response is not None  # noqa: S101
        error_text: str = last_response.text
        raise ServiceRejection.from_status(last_response.status_code, error_text)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def query(self, payload: CompletionPayload) -> CompletionResult:
        """Execute a synchronous chat completion request.

        Parameters
        ----------
        payload:
            The fully-constructed request payload.

        Returns
        -------
        CompletionResult
            The parsed API response.
        """
        body: dict[str, Any] = payload.model_dump(
            by_alias=True,
            exclude_none=True,
        )
        data: dict[str, Any] = self._dispatch("POST", SYNC_COMPLETION, body=body)
        return CompletionResult.model_validate(data)

    def submit_background(self, payload: CompletionPayload) -> BackgroundJobResult:
        """Submit a chat completion to run asynchronously.

        Parameters
        ----------
        payload:
            The completion request to queue.

        Returns
        -------
        BackgroundJobResult
            Initial job metadata (phase will typically be ``QUEUED``).
        """
        wrapped: BackgroundJobPayload = BackgroundJobPayload(payload=payload)
        body: dict[str, Any] = wrapped.model_dump(
            by_alias=True,
            exclude_none=True,
        )
        data: dict[str, Any] = self._dispatch("POST", BACKGROUND_JOBS, body=body)
        return BackgroundJobResult.model_validate(data)

    def poll_background(self, job_id: str) -> BackgroundJobResult:
        """Retrieve the current status of a background job.

        Parameters
        ----------
        job_id:
            The opaque identifier returned by :pymeth:`submit_background`.

        Returns
        -------
        BackgroundJobResult
            The latest job status and, if complete, the result payload.
        """
        path: str = background_job_detail(job_id)
        data: dict[str, Any] = self._dispatch("GET", path)
        return BackgroundJobResult.model_validate(data)

    def enumerate_background(
        self,
        count: int = 20,
        cursor: str | None = None,
    ) -> BackgroundJobListing:
        """List background jobs with optional pagination.

        Parameters
        ----------
        count:
            Maximum number of entries to return.  Pass ``0`` or a negative
            value to omit the limit parameter.
        cursor:
            An opaque continuation token from a previous listing response.

        Returns
        -------
        BackgroundJobListing
            A page of background job summaries.
        """
        params: dict[str, str] = {}
        if count > 0:
            params["limit"] = str(count)
        if cursor:
            params["next_token"] = cursor
        data: dict[str, Any] = self._dispatch(
            "GET",
            BACKGROUND_JOBS,
            params=params,
        )
        return BackgroundJobListing.model_validate(data)
