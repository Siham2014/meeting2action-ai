"""Configuration des tests : base SQLite temporaire, client, transport factice."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

# Base de données de test isolée : doit être posée AVANT tout import de l'app.
_TEST_DIR = Path(tempfile.mkdtemp(prefix="m2a-backend-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TEST_DIR / 'test.db').as_posix()}"
os.environ["N8N_WEBHOOK_URL"] = ""  # n8n désactivé par défaut dans les tests
os.environ["DEMO_DEFAULT_ROLE"] = "organizer"
os.environ["CORS_ORIGINS"] = "http://localhost:5173,http://127.0.0.1:5173"

from fastapi.testclient import TestClient  # noqa: E402

from app import events  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    """Client de test avec une base vide pour chaque test."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def fake_transport():
    """Transport n8n factice (aucun appel réseau)."""
    transport = events.FakeTransport()
    events.set_transport(transport)
    yield transport
    events.reset_transport()


@pytest.fixture()
def n8n_enabled(fake_transport):
    """Transport factice + webhook n8n « configuré » pour les tests."""
    previous = settings.n8n_webhook_url
    settings.n8n_webhook_url = "https://n8n.example.test/webhook/meeting2action"
    yield fake_transport
    settings.n8n_webhook_url = previous
