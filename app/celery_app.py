from __future__ import annotations

from celery import Celery

from .factory import create_app
from .services.beat_schedule import DatabaseCrontabSchedule, WATCH_SYNC_SCHEDULE_NAME


def make_celery() -> Celery:
    flask_app = create_app()
    celery = Celery(
        flask_app.import_name,
        include=["app.tasks"],
    )

    celery.conf.update(
        broker_url=flask_app.config["CELERY_BROKER_URL"],
        result_backend=flask_app.config["CELERY_RESULT_BACKEND"],
        timezone=flask_app.config["CELERY_TIMEZONE"],
        enable_utc=True,
        broker_connection_retry_on_startup=True,
        beat_schedule={
            WATCH_SYNC_SCHEDULE_NAME: {
                "task": "app.tasks.sync_monthly_watches",
                "schedule": DatabaseCrontabSchedule(WATCH_SYNC_SCHEDULE_NAME),
            }
        },
    )

    if flask_app.config["CELERY_BROKER_URL"].startswith("filesystem://"):
        base_dir = flask_app.config["CELERY_LOCAL_BROKER_DIR"]
        celery.conf.broker_transport_options = {
            "data_folder_in": f"{base_dir}/in",
            "data_folder_out": f"{base_dir}/out",
            "data_folder_processed": f"{base_dir}/processed",
        }

    class FlaskContextTask(celery.Task):
        abstract = True

        def __call__(self, *args, **kwargs):
            with flask_app.app_context():
                return super().__call__(*args, **kwargs)

    celery.Task = FlaskContextTask
    return celery


celery_app = make_celery()