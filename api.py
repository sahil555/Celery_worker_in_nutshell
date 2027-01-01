from typing import Annotated

from fastapi import FastAPI, Query

from open_data import collect_open_data


app = FastAPI(title="Open Data Aggregator", version="1.0.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/open-data")
async def open_data(
    latitude: Annotated[float, Query(ge=-90, le=90)],
    longitude: Annotated[float, Query(ge=-180, le=180)],
) -> dict:
    """Return current weather, configured cricket data, and recent NVD CVEs."""
    return await collect_open_data(latitude, longitude)