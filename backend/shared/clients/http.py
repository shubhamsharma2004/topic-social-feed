"""Thin wrapper that turns transport failures into application errors."""

import logging
from collections.abc import Callable
from typing import Any

import httpx

from backend.core.exceptions import (
    UpstreamRateLimitedError,
    UpstreamTimeoutError,
    UpstreamUnavailableError,
)

logger = logging.getLogger(__name__)


def _error_reason(response: httpx.Response) -> str:
    """Google-style reason codes, such as API_KEY_INVALID. Free text is never logged."""
    try:
        error = response.json()["error"]
        entries = [*error.get("details", []), *error.get("errors", [])]
        reasons = [str(entry["reason"]) for entry in entries if entry.get("reason")]
    except (ValueError, KeyError, TypeError, AttributeError):
        return "no reason given"
    return ", ".join(r for r in reasons if r.isidentifier() and len(r) <= 60) or "no reason given"


def _is_429(response: httpx.Response) -> bool:
    return response.status_code == 429


async def request_json(
    client: httpx.AsyncClient,
    url: str,
    *,
    service: str,
    is_rate_limited: Callable[[httpx.Response], bool] = _is_429,
    **kwargs: Any,
) -> Any:
    """GET an external API and return its JSON.

    Only the service name and status are logged: URLs contain users' search terms.
    """
    try:
        response = await client.get(url, **kwargs)
    except httpx.TimeoutException as exc:
        logger.warning("%s timed out", service)
        raise UpstreamTimeoutError(f"{service} took too long to respond.") from exc
    except httpx.HTTPError as exc:
        logger.warning("%s request failed: %s", service, type(exc).__name__)
        raise UpstreamUnavailableError(f"{service} could not be reached.") from exc

    if is_rate_limited(response):
        logger.warning("%s rate limited the request", service)
        raise UpstreamRateLimitedError(f"{service} is busy. Try again in a moment.")
    if response.is_error:
        logger.warning(
            "%s returned HTTP %s (%s)", service, response.status_code, _error_reason(response)
        )
        raise UpstreamUnavailableError(f"{service} is unavailable right now.")

    try:
        return response.json()
    except ValueError as exc:
        logger.warning("%s returned a non-JSON body", service)
        raise UpstreamUnavailableError(f"{service} returned an unexpected response.") from exc
