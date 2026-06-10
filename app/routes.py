from flask import Blueprint, current_app, jsonify, render_template, request

from .db import SessionLocal
from .models import ScheduledExtractionRun, Watch
from .services.beat_schedule import get_watch_sync_schedule, update_watch_sync_schedule
from .services.watch_sync import extract_and_upsert_watches

api_bp = Blueprint("api", __name__)


@api_bp.get("/")
def index() -> str:
    return render_template("index.html")


@api_bp.get("/inventory")
def inventory() -> str:
    return render_template("watches.html")


@api_bp.get("/health")
def health() -> tuple[dict, int]:
    return {"status": "ok"}, 200


@api_bp.get("/watches")
def list_watches() -> tuple[dict, int]:
    limit = min(int(request.args.get("limit", 50)), 200)
    offset = max(int(request.args.get("offset", 0)), 0)

    with SessionLocal() as session:
        rows = (
            session.query(Watch)
            .filter(Watch.reference_number.isnot(None))
            .order_by(Watch.id.desc())
            .limit(limit)
            .offset(offset)
            .all()
        )
        return {"items": [row.to_dict() for row in rows]}, 200


@api_bp.post("/extract")
def extract_and_upsert() -> tuple[dict, int]:
    payload = request.get_json(silent=True) or {}
    query = payload.get("query") or "new luxury watch releases 2026 specifications reference number"
    max_results = int(payload.get("max_results", 3))
    model = payload.get("model") or current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash")

    tavily_key = current_app.config.get("TAVILY_API_KEY", "")
    gemini_key = current_app.config.get("GEMINI_API_KEY", "")

    if not tavily_key or not gemini_key:
        return {"error": "Missing TAVILY_API_KEY or GEMINI_API_KEY"}, 400

    try:
        # allow per-request override for excluded domains (comma-separated list)
        payload_excludes = payload.get("exclude_domains")
        if payload_excludes:
            if isinstance(payload_excludes, str):
                excludes = [p.strip() for p in payload_excludes.split(",") if p.strip()]
            elif isinstance(payload_excludes, list):
                excludes = [str(p).strip() for p in payload_excludes if str(p).strip()]
            else:
                excludes = []
        else:
            excludes = current_app.config.get("EXCLUDE_DOMAINS", [])

        result = extract_and_upsert_watches(
            query=query,
            tavily_key=tavily_key,
            gemini_key=gemini_key,
            max_results=max_results,
            model=model,
            exclude_domains=excludes,
        )
    except Exception as exc:  # pragma: no cover - surfaced to UI for debugging
        current_app.logger.exception("Extraction failed")
        return {"error": f"Extraction failed: {exc}"}, 500

    return result, 200


@api_bp.get("/schedule")
def get_schedule() -> tuple[dict, int]:
    return {"schedule": get_watch_sync_schedule()}, 200


@api_bp.put("/schedule")
def set_schedule() -> tuple[dict, int]:
    payload = request.get_json(silent=True) or {}

    try:
        schedule = update_watch_sync_schedule(payload)
    except Exception as exc:
        return {"error": f"Invalid schedule: {exc}"}, 400

    return {"schedule": schedule}, 200


@api_bp.get("/schedule/latest")
def latest_scheduled_run() -> tuple[dict, int]:
    with SessionLocal() as session:
        run = session.query(ScheduledExtractionRun).order_by(ScheduledExtractionRun.id.desc()).first()
        if run is None:
            return {"run": None}, 200
        return {"run": run.to_dict()}, 200
