import os
import re
import statistics

from celery import Celery

broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
result_backend = os.getenv("CELERY_RESULT_BACKEND", broker_url)
app = Celery("tasks", broker=broker_url, backend=result_backend)
app.conf.update(task_track_started=True, result_expires=3600)


@app.task(name="tasks.process_data")
def process_data(data: str) -> str:
    """Normalize whitespace and uppercase a string."""
    if not isinstance(data, str):
        raise TypeError("data must be a string")
    return re.sub(r"\s+", " ", data).strip().upper()


@app.task(name="tasks.summarize_numbers")
def summarize_numbers(numbers: list[float]) -> dict:
    """Return basic descriptive statistics for a list of finite numbers."""
    if not isinstance(numbers, list):
        raise TypeError("numbers must be a list")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in numbers):
        raise TypeError("every value in numbers must be an int or float")
    if any(not float("-inf") < value < float("inf") for value in numbers):
        raise ValueError("numbers must be finite")
    if not numbers:
        return {"count": 0, "mean": None, "median": None, "min": None, "max": None}
    return {
        "count": len(numbers),
        "mean": statistics.mean(numbers),
        "median": statistics.median(numbers),
        "min": min(numbers),
        "max": max(numbers),
    }


@app.task(name="tasks.filter_records")
def filter_records(records: list[dict], field: str, value) -> list[dict]:
    """Select mapping records whose field exactly matches a value."""
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        raise TypeError("records must be a list of objects")
    if not isinstance(field, str) or not field:
        raise ValueError("field must be a non-empty string")
    return [row for row in records if row.get(field) == value]


@app.task(name="tasks.fetch_open_data")
def fetch_open_data(latitude: float, longitude: float) -> dict:
    """Fetch weather, cricket, and recent vulnerability data concurrently."""
    import asyncio
    from open_data import collect_open_data

    return asyncio.run(collect_open_data(latitude, longitude))