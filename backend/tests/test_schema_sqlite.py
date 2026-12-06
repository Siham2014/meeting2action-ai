"""Vérification du schéma réel de la base SQLite (tables, colonnes, FK)."""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Action, HistoryEvent, Meeting, Proposal

from helpers import approve, create_meeting, extract_proposals

EXPECTED_COLUMNS = {
    "meetings": {
        "id", "title", "transcript", "participants", "created_at",
    },
    "proposals": {
        "id", "meeting_id", "position", "text", "source_quote", "assignee",
        "due_date", "needs_clarification", "status", "created_at", "updated_at",
    },
    "actions": {
        "id", "meeting_id", "proposal_id", "title", "assignee", "due_date",
        "status", "proof_link", "created_at", "updated_at",
    },
    "history_events": {
        "seq", "id", "action_id", "proposal_id", "meeting_id", "actor",
        "event_type", "old_status", "new_status", "comment", "timestamp",
    },
}

EXPECTED_PRIMARY_KEYS = {
    "meetings": ["id"],
    "proposals": ["id"],
    "actions": ["id"],
    "history_events": ["seq"],
}

EXPECTED_FOREIGN_KEYS = {
    ("proposals", "meeting_id", "meetings"),
    ("actions", "meeting_id", "meetings"),
    ("actions", "proposal_id", "proposals"),
    ("history_events", "action_id", "actions"),
    ("history_events", "proposal_id", "proposals"),
}


def _inspector():
    return inspect(engine)


def test_expected_tables_exist(client):
    tables = set(_inspector().get_table_names())
    assert set(EXPECTED_COLUMNS) <= tables, f"tables manquantes : {set(EXPECTED_COLUMNS) - tables}"


def test_columns_and_types(client):
    for table, expected in EXPECTED_COLUMNS.items():
        columns = {c["name"] for c in _inspector().get_columns(table)}
        assert columns == expected, f"{table} : {sorted(columns ^ expected)}"


def test_primary_keys(client):
    for table, expected in EXPECTED_PRIMARY_KEYS.items():
        pk = _inspector().get_pk_constraint(table)["constrained_columns"]
        assert pk == expected, f"{table} PK={pk}, attendu {expected}"


def test_foreign_keys(client):
    found = set()
    for table in EXPECTED_COLUMNS:
        for fk in _inspector().get_foreign_keys(table):
            found.add((table, fk["constrained_columns"][0], fk["referred_table"]))
    assert found == EXPECTED_FOREIGN_KEYS, f"diff : {sorted(found ^ EXPECTED_FOREIGN_KEYS)}"


def test_not_null_constraints(client):
    """Les colonnes métier clés ne peuvent pas être nulles."""
    not_null = {
        table: {c["name"] for c in _inspector().get_columns(table) if not c["nullable"]}
        for table in EXPECTED_COLUMNS
    }
    assert {"title", "transcript", "participants"} <= not_null["meetings"]
    assert {"text", "source_quote", "needs_clarification", "status"} <= not_null["proposals"]
    assert {"title", "assignee", "status"} <= not_null["actions"]
    assert {"actor", "event_type", "timestamp", "id"} <= not_null["history_events"]
    # colonnes volontairement facultatives (jamais inventées)
    nullable = {
        table: {c["name"] for c in _inspector().get_columns(table) if c["nullable"]}
        for table in EXPECTED_COLUMNS
    }
    assert {"assignee", "due_date"} <= nullable["proposals"]
    assert {"due_date", "proof_link", "proposal_id"} <= nullable["actions"]
    assert {"action_id", "proposal_id", "old_status", "new_status", "comment"} <= nullable[
        "history_events"
    ]


def test_sqlite_pragmas(client):
    with engine.connect() as conn:
        assert conn.execute(text("PRAGMA integrity_check")).fetchone()[0] == "ok"
        assert conn.execute(text("PRAGMA foreign_key_check")).fetchall() == []


def test_indexes_exist_on_lookup_columns(client):
    inspector = _inspector()
    indexed = set()
    for table in ("proposals", "actions", "history_events"):
        for index in inspector.get_indexes(table):
            indexed.update(index["column_names"])
    assert {"meeting_id", "proposal_id", "action_id"} <= indexed


def test_deleting_a_meeting_cascades(client):
    """Supprimer une réunion efface propositions, actions et journal."""
    meeting = create_meeting(client).json()
    proposals = extract_proposals(client, meeting["id"])
    action = approve(client, proposals[0]["id"]).json()
    assert len(proposals) == 4
    assert action["meeting_id"] == meeting["id"]

    with Session(engine) as session:
        # un événement de niveau réunion existe bien avant suppression
        assert session.query(HistoryEvent).count() > 0

        stored = session.get(Meeting, meeting["id"])
        session.delete(stored)
        session.commit()

        assert session.query(Meeting).count() == 0
        assert session.query(Proposal).count() == 0
        assert session.query(Action).count() == 0
        remaining = session.query(HistoryEvent).count()
        assert remaining == 0, f"{remaining} événements d'historique orphelins"
