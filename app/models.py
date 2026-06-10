import json

from sqlalchemy import Column, DateTime, Integer, String, Text, func, UniqueConstraint

from .db import Base


class ScheduleSetting(Base):
    __tablename__ = "schedule_settings"

    name = Column(String(100), primary_key=True)
    minute = Column(String(50), nullable=False)
    hour = Column(String(50), nullable=False)
    day_of_month = Column(String(50), nullable=False)
    month_of_year = Column(String(50), nullable=False)
    day_of_week = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "minute": self.minute,
            "hour": self.hour,
            "day_of_month": self.day_of_month,
            "month_of_year": self.month_of_year,
            "day_of_week": self.day_of_week,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Watch(Base):
    __tablename__ = "watches"
    __table_args__ = (
        UniqueConstraint("brand", "model", "reference_number", name="uq_watch_key"),
    )

    id = Column(Integer, primary_key=True)
    brand = Column(String(200), nullable=False)
    model = Column(String(200), nullable=False)
    reference_number = Column(String(200), nullable=True)
    source_title = Column(String(300), nullable=True)
    source_url = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "brand": self.brand,
            "model": self.model,
            "reference_number": self.reference_number,
            "source_title": self.source_title,
            "source_url": self.source_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ScheduledExtractionRun(Base):
    __tablename__ = "scheduled_extraction_runs"

    id = Column(Integer, primary_key=True)
    query = Column(Text, nullable=False)
    max_results = Column(Integer, nullable=False)
    upserted = Column(Integer, nullable=False)
    items_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def to_dict(self) -> dict:
        try:
            items = json.loads(self.items_json)
        except Exception:
            items = []

        return {
            "id": self.id,
            "query": self.query,
            "max_results": self.max_results,
            "upserted": self.upserted,
            "items": items,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
