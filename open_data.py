import asyncio
import os
from datetime import datetime, timezone

import httpx


WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
NVD_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"
REQUEST_TIMEOUT = httpx.Timeout(8.0, connect=3.0)


def _nvd_headers() -> dict[str, str]:
    key = os.getenv("NVD_API_KEY")
    return {"apiKey": key} if key else {}


async def _fetch_weather(client: httpx.AsyncClient, latitude: float, longitude: float) -> dict:
    response = await client.get(
        WEATHER_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
            "timezone": "auto",
        },
    )
    response.raise_for_status()
    return response.json()


async def _fetch_cricket(client: httpx.AsyncClient) -> dict:
    url = os.getenv("CRICKET_API_URL")
    if not url:
        return {
            "status": "not_configured",
            "message": "Set CRICKET_API_URL to the cricket API endpoint you want to use.",
        }

    headers = {}
    api_key = os.getenv("CRICKET_API_KEY")
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    response = await client.get(url, headers=headers)
    response.raise_for_status()
    return response.json()


def _extract_vulnerability(item: dict) -> dict:
    cve = item.get("cve", {})
    descriptions = cve.get("descriptions", [])
    description = next(
        (entry.get("value", "") for entry in descriptions if entry.get("lang") == "en"),
        "",
    )
    severity = None
    metrics = cve.get("metrics", {})
    for metric_name in ("cvssMetricV40", "cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        metric_list = metrics.get(metric_name, [])
        if metric_list:
            cvss_data = metric_list[0].get("cvssData", {})
            severity = cvss_data.get("baseSeverity") or metric_list[0].get("baseSeverity")
            break
    return {
        "id": cve.get("id"),
        "published": cve.get("published"),
        "last_modified": cve.get("lastModified"),
        "severity": severity,
        "description": description,
    }


async def _fetch_vulnerabilities(client: httpx.AsyncClient) -> list[dict]:
    response = await client.get(
        NVD_URL,
        params={
            "resultsPerPage": 10,
            "sortBy": "published",
            "sortOrder": "DESC",
        },
        headers=_nvd_headers(),
    )
    response.raise_for_status()
    return [_extract_vulnerability(item) for item in response.json().get("vulnerabilities", [])]


async def collect_open_data(latitude: float, longitude: float) -> dict:
    """Fetch independent providers concurrently and retain partial results on failure."""
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("latitude must be between -90 and 90 and longitude between -180 and 180")

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        results = await asyncio.gather(
            _fetch_weather(client, latitude, longitude),
            _fetch_cricket(client),
            _fetch_vulnerabilities(client),
            return_exceptions=True,
        )

    names = ("weather", "cricket", "vulnerabilities")
    data = {}
    for name, result in zip(names, results):
        if isinstance(result, Exception):
            data[name] = {"status": "error", "error": str(result)}
        elif (
            name == "cricket"
            and isinstance(result, dict)
            and result.get("status") == "not_configured"
        ):
            data[name] = result
        else:
            data[name] = {"status": "ok", "data": result}

    provider_statuses = [provider["status"] for provider in data.values()]
    status = "ok" if all(value == "ok" for value in provider_statuses) else "partial"
    return {
        "status": status,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "data": data,
    }