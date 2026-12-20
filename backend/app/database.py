"""Accès à la base SQLite locale (SQLAlchemy 2.0, sessions synchrones)."""

from __future__ import annotations

from pathlib import Path

from fastapi import Request

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    """Base de déclaration commune à tous les modèles."""


def _build_engine(url: str) -> Engine:
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=connect_args, future=True)
    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record):  # pragma: no cover - SQLite
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = _build_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


def get_session(request: Request) -> Session:
    """Dépendance FastAPI : une session par requête, commit explicite."""
    if settings.serverless:
        yield request.state.session
        return
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db(drop: bool = False) -> None:
    """Crée (ou recrée) le schéma et le dossier de données si nécessaire."""
    from . import live_models, models  # noqa: F401  (import pour enregistrer les tables)

    if settings.database_url.startswith("sqlite:///"):
        db_path = Path(settings.database_url.replace("sqlite:///", "", 1))
        if str(db_path) not in {":memory:", ""}:
            db_path.parent.mkdir(parents=True, exist_ok=True)

    if drop:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
