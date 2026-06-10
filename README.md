# Luxury Watch Extractor API

A Flask app that searches the web with Tavily, extracts luxury watch data with Gemini, and upserts into PostgreSQL or SQLite.

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```
pip install -r requirements.txt
```

3. Copy env template and set values:

```
copy .env.example .env
```

Example SQLite value:

```
DATABASE_URL=sqlite:///luxury_watches.db
```

4. Initialize the database:

```
python -m flask --app app.main init-db
```

5. Run the server:

```
python -m flask --app app.main run --debug
```

## Monthly Job

The extraction/upsert logic is shared by the API and Celery tasks.

The Celery beat schedule is stored in the app database and can be edited from the frontend using cron-style fields.

Run one extraction job manually:

```
python -m app.worker
```

Run the Celery worker process:

```
celery -A app.celery_app.celery_app worker -l info -P solo
```

Run the Celery beat scheduler process:

```
celery -A app.celery_app.celery_app beat -l info
```

Optional environment variables:

```
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
CELERY_TIMEZONE=UTC
MONTHLY_EXTRACT_QUERY=
MONTHLY_EXTRACT_MAX_RESULTS=3
```

No-Docker Windows option:

```
CELERY_BROKER_URL=filesystem://
CELERY_LOCAL_BROKER_DIR=.celery-broker
CELERY_RESULT_BACKEND=db+sqlite:///celery_results.sqlite
```

When using the filesystem broker, start the worker and beat from the project root with:

```
python -m celery -A app.celery_app.celery_app worker -l info -P solo
python -m celery -A app.celery_app.celery_app beat -l info
```

This avoids Redis and Docker, but both terminals must use the same project folder so they share the broker directory.

## Schedule API

- `GET /schedule`
- `PUT /schedule`

The schedule fields are `minute`, `hour`, `day_of_month`, `month_of_year`, and `day_of_week`.

## API

- `GET /health`
- `GET /watches?limit=50&offset=0`
- `POST /extract`

Example extract request:

```
{
  "query": "new luxury watch releases 2026 specifications reference number",
  "max_results": 3
}
```
