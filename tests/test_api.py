import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from api import app


class ApiTests(unittest.TestCase):
    def test_health(self):
        response = TestClient(app).get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_open_data_delegates_to_provider_aggregator(self):
        expected = {"status": "partial", "data": {"weather": {"status": "ok"}}}
        with patch("api.collect_open_data", new=AsyncMock(return_value=expected)) as fetch:
            response = TestClient(app).get("/open-data", params={"latitude": 51.5, "longitude": -0.1})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        fetch.assert_awaited_once_with(51.5, -0.1)

    def test_open_data_rejects_invalid_coordinates(self):
        response = TestClient(app).get("/open-data", params={"latitude": 100, "longitude": 0})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()