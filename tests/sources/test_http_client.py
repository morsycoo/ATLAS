import unittest
from unittest.mock import patch

import requests

from atlas.sources.http_client import ApiRequestError, USER_AGENT, WikimediaHttpClient, _retry_after_seconds


class FakeResponse:
    def __init__(self, status=200, payload=None, headers=None, content=b'{"ok":true}'):
        self.status_code = status
        self._payload = payload if payload is not None else {"ok": True}
        self.headers = headers or {"Content-Type": "application/json"}
        self.content = content
        self.url = "https://example.test/api"
        self.ok = status < 400

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.headers = {}
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append({"url": url, "params": params, "headers": headers or {}, "timeout": timeout})
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


class HttpClientTests(unittest.TestCase):
    def test_sets_user_agent_and_returns_metrics(self):
        session = FakeSession([FakeResponse(payload={"query": {"ok": 1}}, content=b"{}")])
        client = WikimediaHttpClient(session=session, min_interval_seconds=0)
        result = client.get_json("https://example.test/api", {"action": "query"})
        self.assertEqual(session.headers["User-Agent"], USER_AGENT)
        self.assertEqual(result["data"], {"query": {"ok": 1}})
        self.assertEqual(result["http_status"], 200)
        self.assertFalse(result["cache_hit"])

    def test_etag_is_revalidated_and_304_uses_cached_json(self):
        session = FakeSession([
            FakeResponse(payload={"value": 7}, headers={"ETag": '"v1"'}),
            FakeResponse(status=304, payload=None, headers={"ETag": '"v1"'}, content=b""),
        ])
        client = WikimediaHttpClient(session=session, min_interval_seconds=0)
        first = client.get_json("https://example.test/api", {"q": "x"})
        second = client.get_json("https://example.test/api", {"q": "x"})
        self.assertEqual(first["data"], second["data"])
        self.assertTrue(second["cache_hit"])
        self.assertEqual(session.calls[1]["headers"]["If-None-Match"], '"v1"')

    def test_retries_503_then_succeeds(self):
        session = FakeSession([
            FakeResponse(status=503, payload={}, headers={"Retry-After": "0"}),
            FakeResponse(payload={"ok": True}),
        ])
        client = WikimediaHttpClient(session=session, min_interval_seconds=0, max_attempts=2)
        with patch("atlas.sources.http_client.time.sleep"):
            result = client.get_json("https://example.test/api")
        self.assertEqual(result["http_status"], 200)
        self.assertEqual(len(session.calls), 2)

    def test_retries_transient_commons_api_error(self):
        session = FakeSession([
            FakeResponse(payload={"error": {"code": "cirrussearch-too-busy-error", "info": "busy"}}),
            FakeResponse(payload={"query": {"search": []}}),
        ])
        client = WikimediaHttpClient(session=session, min_interval_seconds=0, max_attempts=2)
        with patch("atlas.sources.http_client.time.sleep"):
            result = client.get_json("https://example.test/api")
        self.assertIn("query", result["data"])
        self.assertEqual(len(session.calls), 2)

    def test_malformed_json_raises_clear_error(self):
        session = FakeSession([FakeResponse(payload=ValueError("bad JSON"))])
        client = WikimediaHttpClient(session=session, min_interval_seconds=0)
        with self.assertRaisesRegex(ApiRequestError, "not valid JSON"):
            client.get_json("https://example.test/api")

    def test_non_success_http_raises(self):
        session = FakeSession([FakeResponse(status=500, payload={})])
        client = WikimediaHttpClient(session=session, min_interval_seconds=0)
        with self.assertRaisesRegex(ApiRequestError, "HTTP 500"):
            client.get_json("https://example.test/api")

    def test_timeout_retries_are_bounded(self):
        session = FakeSession([requests.Timeout("slow"), requests.Timeout("slow")])
        client = WikimediaHttpClient(session=session, min_interval_seconds=0, max_attempts=2)
        with patch("atlas.sources.http_client.time.sleep"):
            with self.assertRaisesRegex(ApiRequestError, "after 2 attempts"):
                client.get_json("https://example.test/api")
        self.assertEqual(len(session.calls), 2)

    def test_retry_after_parses_seconds_and_rejects_invalid(self):
        self.assertEqual(_retry_after_seconds("3"), 3.0)
        self.assertIsNone(_retry_after_seconds("not-a-date"))
        self.assertIsNone(_retry_after_seconds(None))


if __name__ == "__main__":
    unittest.main()
