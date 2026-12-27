from __future__ import annotations

import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import requests


USER_AGENT = "ATLAS-Phase1/0.1 (https://github.com/morsycoo/ATLAS)"
DEFAULT_TIMEOUT_SECONDS = 30
MIN_REQUEST_INTERVAL_SECONDS = 1.0
MAX_ATTEMPTS = 3


class ApiRequestError(RuntimeError):
    """Raised when an API request fails or returns an API-level error."""


def _retry_after_seconds(value: str | None) -> float | None:
    """Parse Retry-After as seconds or an HTTP date."""
    if not value:
        return None

    try:
        return max(0.0, float(value))
    except ValueError:
        pass

    try:
        retry_at = parsedate_to_datetime(value)
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        return max(0.0, (retry_at - now).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None


class WikimediaHttpClient:
    """Small paced client for read-only Wikimedia API requests."""

    def __init__(
        self,
        *,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        min_interval_seconds: float = MIN_REQUEST_INTERVAL_SECONDS,
        max_attempts: int = MAX_ATTEMPTS,
        session: requests.Session | None = None,
    ) -> None:
        self.timeout_seconds = timeout_seconds
        self.min_interval_seconds = min_interval_seconds
        self.max_attempts = max_attempts
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self._last_request_started = 0.0

    def _pace(self) -> None:
        elapsed = time.monotonic() - self._last_request_started
        remaining = self.min_interval_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def get_json(
        self,
        url: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """GET JSON, applying pacing, bounded retries, and API error checks."""
        last_error = "Request failed without a recorded error."

        for attempt in range(1, self.max_attempts + 1):
            self._pace()
            started = time.monotonic()
            self._last_request_started = started

            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout_seconds,
                )
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt == self.max_attempts:
                    break
                time.sleep(2 ** (attempt - 1))
                continue

            elapsed = time.monotonic() - started
            retry_after = _retry_after_seconds(response.headers.get("Retry-After"))

            if response.status_code in {429, 503}:
                last_error = (
                    f"HTTP {response.status_code}; "
                    f"Retry-After={response.headers.get('Retry-After')!r}"
                )
                if attempt == self.max_attempts:
                    break
                time.sleep(
                    retry_after if retry_after is not None else 2 ** (attempt - 1)
                )
                continue

            if not response.ok:
                raise ApiRequestError(f"HTTP {response.status_code} for {response.url}")

            try:
                payload = response.json()
            except ValueError as exc:
                raise ApiRequestError(
                    f"Response was not valid JSON for {response.url}"
                ) from exc

            if isinstance(payload, dict) and payload.get("error"):
                api_error = payload["error"]
                error_code = api_error.get("code", "unknown-api-error")
                last_error = f"API error {error_code}: {api_error.get('info', '')}"

                if (
                    error_code == "cirrussearch-too-busy-error"
                    and attempt < self.max_attempts
                ):
                    time.sleep(
                        retry_after if retry_after is not None else 2 ** (attempt - 1)
                    )
                    continue

                raise ApiRequestError(last_error)

            return {
                "data": payload,
                "request_url": response.url,
                "http_status": response.status_code,
                "response_time_seconds": round(elapsed, 3),
                "response_size_bytes": len(response.content),
                "headers": {
                    "Content-Type": response.headers.get("Content-Type"),
                    "Date": response.headers.get("Date"),
                    "Cache-Control": response.headers.get("Cache-Control"),
                    "Retry-After": response.headers.get("Retry-After"),
                },
            }

        raise ApiRequestError(
            f"Request failed after {self.max_attempts} attempts: {last_error}"
        )
