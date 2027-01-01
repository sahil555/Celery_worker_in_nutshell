# Celery Worker in a Nutshell

A small Celery + Redis worker, with a FastAPI endpoint that aggregates weather,
cricket, and recent vulnerability data.

## Install and run locally

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker compose up -d redis
```

In separate terminals, start the worker and API:

```sh
celery -A tasks:app worker --loglevel=info
uvicorn api:app --reload
```

The API is available at `http://localhost:8000`. Interactive docs are at
`http://localhost:8000/docs`.

## Open data endpoint

```sh
curl 'http://localhost:8000/open-data?latitude=51.5072&longitude=-0.1276'
```

Weather is provided by Open-Meteo and recent CVEs by the NVD API. Both work
without credentials. The cricket provider is intentionally configurable because
there is no single unauthenticated public Criclytics API contract. Set
`CRICKET_API_URL` to the chosen provider's JSON endpoint and, when required,
`CRICKET_API_KEY`; the key is sent as a Bearer token. Set `NVD_API_KEY` to raise
the NVD rate limit. Provider failures are returned individually, so successful
results remain available with an overall `partial` status.

For Compose, copy `.env.example` to `.env` and fill in any provider settings.

## Run task examples

Run the string, numeric-statistics, and record-filter examples in-process (no
Redis worker needed):

```sh
python run_tasks.py
```

Add live provider fetching with `--include-open-data`. To send the examples
through Redis instead, start the worker and run:

```sh
python run_tasks.py --worker
```

## Run tests

The test suite uses mocked provider responses and does not call external APIs:

```sh
python run_checks.py
```

## Run the full Compose stack

```sh
docker compose up --build
```

This starts Redis, the API on port 8000, the Celery worker, and Redis Commander
on port 8081. Compose uses the internal Redis service hostname; processes run
directly on the host use `localhost` by default. Override either endpoint with
`CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` when needed.
