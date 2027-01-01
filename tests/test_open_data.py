import os
import unittest
from unittest.mock import patch

import httpx

from open_data import collect_open_data


REAL_ASYNC_CLIENT = httpx.AsyncClient


class OpenDataTests(unittest.IsolatedAsyncioTestCase):
    async def test_aggregates_weather_and_vulnerabilities_without_cricket_config(self):
        def respond(request):
            if request.url.host == "api.open-meteo.com":
                return httpx.Response(200, json={"current": {"temperature_2m": 14}})
            if request.url.host == "services.nvd.nist.gov":
                return httpx.Response(
                    200,
                    json={
                        "vulnerabilities": [
                            {
                                "cve": {
                                    "id": "CVE-2026-1234",
                                    "published": "2026-12-30T00:00:00.000",
                                    "descriptions": [{"lang": "en", "value": "Example issue"}],
                                }
                            }
                        ]
                    },
                )
            raise AssertionError(f"Unexpected provider request: {request.url}")

        def client_factory(**kwargs):
            return REAL_ASYNC_CLIENT(transport=httpx.MockTransport(respond), **kwargs)

        with patch.dict(os.environ, {}, clear=True), patch(
            "open_data.httpx.AsyncClient", side_effect=client_factory
        ):
            result = await collect_open_data(51.5, -0.1)

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["data"]["weather"]["data"]["current"]["temperature_2m"], 14)
        self.assertEqual(result["data"]["cricket"]["status"], "not_configured")
        self.assertEqual(
            result["data"]["vulnerabilities"]["data"][0]["id"], "CVE-2026-1234"
        )

    async def test_one_provider_failure_preserves_other_results(self):
        def respond(request):
            if request.url.host == "api.open-meteo.com":
                return httpx.Response(200, json={"current": {"temperature_2m": 9}})
            return httpx.Response(503, json={"message": "temporarily unavailable"})

        def client_factory(**kwargs):
            return REAL_ASYNC_CLIENT(transport=httpx.MockTransport(respond), **kwargs)

        with patch.dict(os.environ, {}, clear=True), patch(
            "open_data.httpx.AsyncClient", side_effect=client_factory
        ):
            result = await collect_open_data(51.5, -0.1)

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["data"]["weather"]["status"], "ok")
        self.assertEqual(result["data"]["vulnerabilities"]["status"], "error")


if __name__ == "__main__":
    unittest.main()