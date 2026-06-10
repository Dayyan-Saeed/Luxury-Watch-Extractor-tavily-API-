from __future__ import annotations

import argparse
import json

from .factory import create_app
from .db import SessionLocal
from .models import ScheduledExtractionRun
from .services.watch_sync import extract_and_upsert_watches


def run_once() -> dict:
    app = create_app()

    with app.app_context():
        tavily_key = app.config.get("TAVILY_API_KEY", "")
        gemini_key = app.config.get("GEMINI_API_KEY", "")

        if not tavily_key or not gemini_key:
            raise RuntimeError("Missing TAVILY_API_KEY or GEMINI_API_KEY")

        query = app.config.get(
            "MONTHLY_EXTRACT_QUERY",
            "new luxury watch releases 2026 specifications reference number",
        )
        max_results = int(app.config.get("MONTHLY_EXTRACT_MAX_RESULTS", 3))
        model = app.config.get("GEMINI_MODEL", "gemini-2.5-flash")
        excludes = app.config.get("EXCLUDE_DOMAINS", [])

        result = extract_and_upsert_watches(
            query=query,
            tavily_key=tavily_key,
            gemini_key=gemini_key,
            max_results=max_results,
            model=model,
            exclude_domains=excludes,
        )

        with SessionLocal() as session:
            session.add(
                ScheduledExtractionRun(
                    query=query,
                    max_results=max_results,
                    upserted=int(result.get("upserted", 0)),
                    items_json=json.dumps(result.get("items", [])),
                )
            )
            session.commit()

        app.logger.info("Monthly extraction completed: %s", result)
        return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a single watch extraction and upsert job.")
    parser.parse_args()

    result = run_once()
    print(result)


if __name__ == "__main__":
    main()