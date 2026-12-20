"""Jeu de démonstration en ligne : seed idempotent d'une base vide."""

from __future__ import annotations

from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models import Action, Meeting
from app.seed import TITLE, seed_demo_if_needed

from helpers import create_meeting


def test_seed_disabled_by_default():
    assert settings.seed_demo_data is False


def test_seed_creates_full_demo_cycle_and_is_idempotent(client):
    with SessionLocal() as session:
        assert session.scalars(select(Meeting)).all() == []
        assert seed_demo_if_needed(session) is True

        meetings = session.scalars(select(Meeting)).all()
        assert [m.title for m in meetings] == [TITLE]
        assert [len(m.proposals) for m in meetings] and meetings[0].proposals

        actions = list(session.scalars(select(Action)).all())
        statuses = sorted(a.status for a in actions)
        assert len(actions) == 2
        assert "APPROVED" in statuses and "BLOCKED" in statuses

        # Idempotence : un second passage ne crée ni ne duplique rien.
        assert seed_demo_if_needed(session) is False
        assert len(list(session.scalars(select(Meeting)).all())) == 1
        assert len(list(session.scalars(select(Action)).all())) == 2

    dashboard = client.get("/api/dashboard").json()
    assert dashboard["total_actions"] == 2
    assert dashboard["approved"] == 1
    assert dashboard["blocked"] == 1


def test_seed_never_runs_when_data_already_exists(client):
    assert create_meeting(client, title="Réunion réelle").status_code == 200
    with SessionLocal() as session:
        assert seed_demo_if_needed(session) is False
    titles = [m["title"] for m in client.get("/api/meetings").json()["items"]]
    assert titles == ["Réunion réelle"]
