from __future__ import annotations

from typing import Optional

from flask import Flask
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker

Base = declarative_base()

_engine = None
SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, future=True))


def init_engine(database_url: str) -> None:
    global _engine
    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    _engine = create_engine(database_url, pool_pre_ping=True, future=True, connect_args=connect_args)
    SessionLocal.configure(bind=_engine)


def init_db() -> None:
    if _engine is None:
        raise RuntimeError("Database engine is not initialized.")
    Base.metadata.create_all(bind=_engine)


def init_db_session(app: Flask) -> None:
    @app.teardown_appcontext
    def shutdown_session(_: Optional[BaseException] = None) -> None:
        SessionLocal.remove()
