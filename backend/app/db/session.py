from __future__ import annotations

import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _sqlite_ro_uri(url: str) -> str:
    raw = url.split("?", 1)[0]
    for prefix in ("sqlite:///file:///", "sqlite:///file:/", "sqlite:///file:", "sqlite:///"):
        if raw.startswith(prefix):
            raw = raw[len(prefix) :]
            break
    # Preserve drive letter on Windows (e.g. C:/...) while handling /abs/path on Linux
    if len(raw) >= 2 and raw[1] == ":":
        path_obj = Path(raw)
    elif raw.startswith("/") and len(raw) >= 3 and raw[2] == ":":
        path_obj = Path(raw[1:])
    else:
        path_obj = Path(raw)
    return f"{path_obj.resolve().as_uri()}?mode=ro"


def _make_engine(url: str, read_only: bool = False) -> Engine:
    if read_only and url.startswith("sqlite") and ":memory:" not in url:
        ro_uri = _sqlite_ro_uri(url)
        engine = create_engine(
            "sqlite://",
            pool_pre_ping=True,
            creator=lambda: sqlite3.connect(ro_uri, uri=True, check_same_thread=False),
        )
    else:
        connect_args: dict = {}
        if url.startswith("sqlite"):
            connect_args["check_same_thread"] = False
        engine = create_engine(url, pool_pre_ping=True, connect_args=connect_args)

    if read_only and url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_ro(dbapi_conn, _conn_record):  # type: ignore[no-untyped-def]
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA query_only = ON;")
            cursor.close()

    return engine


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    settings = get_settings()
    return _make_engine(settings.DATABASE_URL, read_only=False)


@lru_cache(maxsize=1)
def get_ro_engine() -> Engine:
    settings = get_settings()
    return _make_engine(settings.DATABASE_RO_URL, read_only=True)


def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine())


def get_ro_session_factory() -> sessionmaker[Session]:
    return sessionmaker(autocommit=False, autoflush=False, bind=get_ro_engine())


def get_db() -> Generator[Session, None, None]:
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def get_ro_db() -> Generator[Session, None, None]:
    db = get_ro_session_factory()()
    try:
        settings = get_settings()
        if settings.DATABASE_RO_URL.startswith("postgresql"):
            db.execute(text(f"SET LOCAL statement_timeout = '{settings.SQL_TIMEOUT_SECONDS * 1000}ms'"))
        yield db
    finally:
        db.close()


def reset_engine_caches() -> None:
    get_engine.cache_clear()
    get_ro_engine.cache_clear()
