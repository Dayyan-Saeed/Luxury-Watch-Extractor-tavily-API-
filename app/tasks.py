from __future__ import annotations

from .celery_app import celery_app
from .worker import run_once


@celery_app.task(name="app.tasks.sync_monthly_watches")
def sync_monthly_watches() -> dict:
    return run_once()