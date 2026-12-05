"""Journal des transitions : acteur, horodatage, statuts, motif."""

from __future__ import annotations

from helpers import (
    approve,
    create_meeting,
    extract_proposals,
    history,
    new_action,
    parse_timestamp,
    reject,
    review,
    set_status,
    submit,
)


def _trail(client) -> list[dict]:
    action = new_action(client).json()
    set_status(client, action["id"], "IN_PROGRESS", comment="Démarrage")
    submit(client, action["id"], comment="Preuve envoyée")
    review(client, action["id"], "request_changes", comment="Preuve incomplète")
    submit(client, action["id"], comment="Preuve corrigée")
    review(client, action["id"], "approve", comment="Conforme")
    return history(client, action["id"]).json()["items"]


def test_history_records_every_transition(client):
    events = _trail(client)
    assert [event["event_type"] for event in events] == [
        "action.created",
        "action.status_changed",
        "action.submitted",
        "action.changes_requested",
        "action.submitted",
        "action.approved",
    ]


def test_history_records_actors_and_status_changes(client):
    events = _trail(client)
    assert events[0]["actor"] == "Amine"  # créée par l'organisateur
    assert events[1]["actor"] == "Sara"  # faite par le responsable
    assert (events[1]["old_status"], events[1]["new_status"]) == ("TODO", "IN_PROGRESS")
    assert (events[2]["old_status"], events[2]["new_status"]) == ("IN_PROGRESS", "IN_REVIEW")
    assert (events[3]["old_status"], events[3]["new_status"]) == ("IN_REVIEW", "IN_PROGRESS")
    assert (events[5]["old_status"], events[5]["new_status"]) == ("IN_REVIEW", "APPROVED")
    assert events[3]["comment"] == "Preuve incomplète"
    assert events[0]["action_id"] == events[5]["action_id"]


def test_history_timestamps_are_utc_and_ordered(client):
    events = _trail(client)
    timestamps = [parse_timestamp(event["timestamp"]) for event in events]
    assert all(ts.tzinfo is not None for ts in timestamps)
    assert timestamps == sorted(timestamps)


def test_blocked_transition_is_journaled_with_comment(client):
    action = new_action(client).json()
    set_status(client, action["id"], "BLOCKED", comment="Environnement de test absent")
    events = history(client, action["id"]).json()["items"]
    blocked = next(event for event in events if event["event_type"] == "action.blocked")
    assert blocked["old_status"] == "TODO"
    assert blocked["new_status"] == "BLOCKED"
    assert blocked["comment"] == "Environnement de test absent"
    assert blocked["actor"] == "Sara"


def test_global_history_includes_proposal_and_meeting_events(client):
    meeting = create_meeting(client).json()
    proposals = extract_proposals(client, meeting["id"])
    approve(client, proposals[0]["id"])
    reject(client, proposals[3]["id"], reason="Décision reportée")

    events = client.get(f"/api/history?meeting_id={meeting['id']}").json()["items"]
    types = [event["event_type"] for event in events]
    assert "meeting.created" in types
    assert types.count("proposal.created") == 4
    assert "proposal.approved" in types
    assert "proposal.rejected" in types
    assert "action.created" in types

    rejection = next(e for e in events if e["event_type"] == "proposal.rejected")
    assert rejection["comment"] == "Décision reportée"


def test_global_history_can_be_filtered_by_proposal(client):
    meeting = create_meeting(client).json()
    proposals = extract_proposals(client, meeting["id"])
    reject(client, proposals[2]["id"], reason="Ambiguïté non résolue")

    events = client.get(f"/api/history?proposal_id={proposals[2]['id']}").json()["items"]
    # Le journal global est trié du plus récent au plus ancien.
    assert [event["event_type"] for event in events] == [
        "proposal.rejected",
        "proposal.created",
    ]


def test_global_history_returns_most_recent_first(client):
    action = new_action(client).json()
    set_status(client, action["id"], "IN_PROGRESS")
    set_status(client, action["id"], "BLOCKED")
    events = client.get(f"/api/history?action_id={action['id']}").json()["items"]
    assert [event["event_type"] for event in events] == [
        "action.blocked",
        "action.status_changed",
        "action.created",
    ]


def test_history_of_unknown_action_returns_404(client):
    response = client.get("/api/actions/unknown-id/history")
    assert response.status_code == 404
    assert "action not found" in response.json()["detail"]
