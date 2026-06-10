from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..models import Watch
from .extractor import extract_watches, unique_watches


def upsert_watches(items: Iterable[dict[str, Any]], session: Session | None = None) -> int:
    own_session = session is None
    db_session = session or SessionLocal()

    upserted = 0
    try:
        for item in items:
            brand = item.get("brand")
            model_name = item.get("model")
            ref = item.get("reference_number")

            if ref:
                existing = (
                    db_session.query(Watch)
                    .filter(
                        Watch.brand == brand,
                        Watch.model == model_name,
                        Watch.reference_number == ref,
                    )
                    .one_or_none()
                )
            else:
                existing = (
                    db_session.query(Watch)
                    .filter(
                        Watch.brand == brand,
                        Watch.model == model_name,
                        Watch.reference_number.is_(None),
                    )
                    .one_or_none()
                )

            if existing:
                existing.source_title = item.get("source_title")
                existing.source_url = item.get("source_url")
                upserted += 1
            else:
                db_session.add(
                    Watch(
                        brand=brand,
                        model=model_name,
                        reference_number=ref,
                        source_title=item.get("source_title"),
                        source_url=item.get("source_url"),
                    )
                )
                upserted += 1

        db_session.commit()
        return upserted
    except Exception:
        db_session.rollback()
        raise
    finally:
        if own_session:
            db_session.close()


def extract_and_upsert_watches(
    *,
    query: str,
    tavily_key: str,
    gemini_key: str,
    max_results: int = 3,
    model: str = "gemini-2.5-flash",
    exclude_domains: Iterable[str] | None = None,
) -> dict[str, Any]:
    items = extract_watches(
        query=query,
        tavily_key=tavily_key,
        gemini_key=gemini_key,
        max_results=max_results,
        model=model,
        exclude_domains=exclude_domains,
    )
    items = unique_watches(items)

    if not items:
        return {"items": [], "upserted": 0}

    upserted = upsert_watches(items)
    return {"items": items, "upserted": upserted}