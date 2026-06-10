import os
from pathlib import Path

from flask import Flask
from dotenv import load_dotenv

from .db import init_engine, init_db, init_db_session
from .routes import api_bp


def create_app() -> Flask:
    load_dotenv()

    app = Flask(__name__)
    app.config["DATABASE_URL"] = os.getenv("DATABASE_URL", "").strip()
    app.config["TAVILY_API_KEY"] = os.getenv("TAVILY_API_KEY", "").strip()
    app.config["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY", "").strip()
    app.config["GEMINI_MODEL"] = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    celery_broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0").strip()
    app.config["CELERY_BROKER_URL"] = celery_broker_url
    app.config["CELERY_LOCAL_BROKER_DIR"] = os.getenv(
        "CELERY_LOCAL_BROKER_DIR",
        str(Path.cwd() / ".celery-broker"),
    ).strip()
    if celery_broker_url.startswith("filesystem://"):
        app.config["CELERY_RESULT_BACKEND"] = os.getenv(
            "CELERY_RESULT_BACKEND",
            "db+sqlite:///celery_results.sqlite",
        ).strip()
    else:
        app.config["CELERY_RESULT_BACKEND"] = os.getenv(
            "CELERY_RESULT_BACKEND",
            celery_broker_url,
        ).strip()
    app.config["CELERY_TIMEZONE"] = os.getenv("CELERY_TIMEZONE", "UTC").strip() or "UTC"
    app.config["MONTHLY_EXTRACT_QUERY"] = os.getenv(
        "MONTHLY_EXTRACT_QUERY",
        "new luxury watch releases 2026 specifications reference number",
    ).strip()
    app.config["MONTHLY_EXTRACT_MAX_RESULTS"] = int(os.getenv("MONTHLY_EXTRACT_MAX_RESULTS", "3"))
    # Comma-separated list of domains to exclude from Tavily results (e.g. youtube.com)
    app.config["EXCLUDE_DOMAINS"] = [d.strip() for d in os.getenv("EXCLUDE_DOMAINS", "youtube.com,youtu.be").split(",") if d.strip()]

    if not app.config["DATABASE_URL"]:
        raise RuntimeError("DATABASE_URL is required. Set it in your environment or .env")

    if celery_broker_url.startswith("filesystem://"):
        base_dir = Path(app.config["CELERY_LOCAL_BROKER_DIR"])
        for folder_name in ("in", "out", "processed"):
            (base_dir / folder_name).mkdir(parents=True, exist_ok=True)

    init_engine(app.config["DATABASE_URL"])
    init_db_session(app)
    init_db()

    app.register_blueprint(api_bp)

    @app.cli.command("init-db")
    def init_db_command() -> None:
        from .db import init_db

        init_db()
        print("Database tables created.")

    return app
