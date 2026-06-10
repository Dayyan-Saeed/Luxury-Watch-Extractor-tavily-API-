from __future__ import annotations

import re
from typing import Any

from ..db import SessionLocal
from ..models import ScheduleSetting

WATCH_SYNC_SCHEDULE_NAME = "monthly-watch-sync"
DEFAULT_WATCH_SYNC_SCHEDULE = {
    "minute": "0",
    "hour": "0",
    "day_of_month": "1",
    "month_of_year": "*",
    "day_of_week": "*",
}
WATCH_SYNC_SCHEDULE_FIELDS = tuple(DEFAULT_WATCH_SYNC_SCHEDULE.keys())
_CRON_FIELD_PATTERN = re.compile(r"^[A-Za-z0-9_*/,-]+$")


def _normalize_field(value: Any, default: str) -> str:
    text = str(value).strip() if value is not None else ""
    return text or default


def normalize_watch_sync_schedule(values: dict[str, Any]) -> dict[str, str]:
    return {
        field: _normalize_field(values.get(field), default)
        for field, default in DEFAULT_WATCH_SYNC_SCHEDULE.items()
    }


def _validate_watch_sync_schedule(values: dict[str, Any]) -> dict[str, str]:
    normalized = normalize_watch_sync_schedule(values)

    for field, value in normalized.items():
        if not _CRON_FIELD_PATTERN.fullmatch(value):
            raise ValueError(f"{field} contains unsupported characters")

    return normalized


def _get_or_create_setting(session) -> ScheduleSetting:
    setting = session.get(ScheduleSetting, WATCH_SYNC_SCHEDULE_NAME)
    if setting is None:
        setting = ScheduleSetting(name=WATCH_SYNC_SCHEDULE_NAME, **DEFAULT_WATCH_SYNC_SCHEDULE)
        session.add(setting)
        session.commit()
        session.refresh(setting)
    return setting


def get_watch_sync_schedule() -> dict[str, Any]:
    with SessionLocal() as session:
        setting = _get_or_create_setting(session)
        data = setting.to_dict()
        data["expression"] = f"{setting.minute} {setting.hour} {setting.day_of_month} {setting.month_of_year} {setting.day_of_week}"
        return data


def update_watch_sync_schedule(payload: dict[str, Any]) -> dict[str, Any]:
    with SessionLocal() as session:
        setting = _get_or_create_setting(session)
        merged = {
            "minute": payload.get("minute", setting.minute),
            "hour": payload.get("hour", setting.hour),
            "day_of_month": payload.get("day_of_month", setting.day_of_month),
            "month_of_year": payload.get("month_of_year", setting.month_of_year),
            "day_of_week": payload.get("day_of_week", setting.day_of_week),
        }
        normalized = _validate_watch_sync_schedule(merged)

        for field, value in normalized.items():
            setattr(setting, field, value)

        session.commit()
        session.refresh(setting)

        data = setting.to_dict()
        data["expression"] = f"{setting.minute} {setting.hour} {setting.day_of_month} {setting.month_of_year} {setting.day_of_week}"
        return data


class DatabaseCrontabSchedule:
    def __init__(self, schedule_name: str = WATCH_SYNC_SCHEDULE_NAME):
        self.schedule_name = schedule_name

    def now(self):
        return self._current_crontab().now()

    def _current_crontab(self):
        from celery.schedules import crontab

        with SessionLocal() as session:
            setting = _get_or_create_setting(session)
            return crontab(
                minute=setting.minute,
                hour=setting.hour,
                day_of_month=setting.day_of_month,
                month_of_year=setting.month_of_year,
                day_of_week=setting.day_of_week,
            )

    def is_due(self, last_run_at):
        return self._current_crontab().is_due(last_run_at)

    def remaining_estimate(self, last_run_at):
        return self._current_crontab().remaining_estimate(last_run_at)

    def __repr__(self) -> str:
        return f"DatabaseCrontabSchedule(name={self.schedule_name!r})"