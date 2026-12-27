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
    """Raised when an HTTP or API-level request fails."""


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
        return max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None


class WikimediaHttpClient:
    """Paced read-only client with bounded retries and ETag revalidation."""

    def __init__(
        self,
        *,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        min_interval_seconds: float = MIN_REQUEST_INTERVAL_SECONDS,
        max_attempts: int = MAX_ATTEMPTS,
        session: requests.Session | None = None,
        cache_enabled: bool = True,
    ) -> None:
        if timeout_seconds <= 0 or min_interval_seconds < 0 or max_attempts < 1:
            raise ValueError("Timeout must be positive; pacing nonnegative; attempts at least one.")
        self.timeout_seconds = timeout_seconds
        self.min_interval_seconds = min_interval_seconds
        self.max_attempts = max_attempts
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.cache_enabled = cache_enabled
        self._etag_cache: dict[str, dict[str, Any]] = {}
        self._last_request_started = 0.0

    def _pace(self) -> None:
        elapsed = time.monotonic() - self._last_request_started
        remaining = self.min_interval_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)

    @staticmethod
    def _cache_key(url: str, params: dict[str, Any] | None) -> str:
        prepared = requests.Request("GET", url, params=params).prepare()
        return prepared.url or url

    def get_json(
        self,
        url: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """GET JSON, revalidating cached ETags and checking API-level errors."""
        key = self._cache_key(url, params)
        cached = self._etag_cache.get(key) if self.cache_enabled else None
        request_headers: dict[str, str] = {}
        if cached and cached.get("etag"):
            request_headers["If-None-Match"] = cached["etag"]

        last_error = "Request failed without a recorded error."
        for attempt in range(1, self.max_attempts + 1):
            self._pace()
            started = time.monotonic()
            self._last_request_started = started
            try:
                response = self.session.get(
                    url,
                    params=params,
                    headers=request_headers or None,
                    timeout=self.timeout_seconds,
                )
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt == self.max_attempts:
                    break
                time.sleep(2 ** (attempt - 1))
                continue

            elapsed = time.monotonic() - started
            retry_after_value = response.headers.get("Retry-After")
            retry_after = _retry_after_seconds(retry_after_value)
            response_headers = {
                "Content-Type": response.headers.get("Content-Type"),
                "Date": response.headers.get("Date"),
                "Cache-Control": response.headers.get("Cache-Control"),
                "Retry-After": retry_after_value,
                "ETag": response.headers.get("ETag"),
            }

            if response.status_code == 304:
                if not cached:
                    raise ApiRequestError("Received HTTP 304 without a cached representation.")
                return {
                    "data": cached["data"],
                    "request_url": response.url,
                    "http_status": response.status_code,
                    "response_time_seconds": round(elapsed, 3),
                    "response_size_bytes": len(response.content),
                    "headers": response_headers,
                    "cache_hit": True,
                }

            if response.status_code in {429, 503}:
                last_error = f"HTTP {response.status_code}; Retry-After={retry_after_value!r}"
                if attempt == self.max_attempts:
                    break
                time.sleep(retry_after if retry_after is not None else 2 ** (attempt - 1))
                continue

            if not response.ok:
                raise ApiRequestError(f"HTTP {response.status_code} for {response.url}")

            try:
                payload = response.json()
            except ValueError as exc:
                raise ApiRequestError(f"Response was not valid JSON for {response.url}") from exc

            if isinstance(payload, dict) and payload.get("error"):
                api_error = payload["error"]
                error_code = api_error.get("code", "unknown-api-error")
                last_error = f"API error {error_code}: {api_error.get('info', '')}"
                if error_code == "cirrussearch-too-busy-error" and attempt < self.max_attempts:
                    time.sleep(retry_after if retry_after is not None else 2 ** (attempt - 1))
                    continue
                raise ApiRequestError(last_error)

            etag = response.headers.get("ETag")
            cache_control = (response.headers.get("Cache-Control") or "").casefold()
            if self.cache_enabled and etag and "no-store" not in cache_control:
                self._etag_cache[key] = {"etag": etag, "data": payload}

            return {
                "data": payload,
                "request_url": response.url,
                "http_status": response.status_code,
                "response_time_seconds": round(elapsed, 3),
                "response_size_bytes": len(response.content),
                "headers": response_headers,
                "cache_hit": False,
            }

        raise ApiRequestError(f"Request failed after {self.max_attempts} attempts: {last_error}")
