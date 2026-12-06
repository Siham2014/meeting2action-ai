"""Propositions : édition, approbation explicite, rejet motivé."""

from __future__ import annotations

from helpers import (
    COLLABORATOR,
    approve,
    create_meeting,
    extract_proposals,
    new_action,
    reject,
)


def _proposal(client, index: int = 0) -> tuple[dict, dict]:
    meeting = create_meeting(client).json()
    proposals = extract_proposals(client, meeting["id"])
    return meeting, proposals[index]


def test_approve_creates_todo_action(client):
    _, proposal = _proposal(client)
    response = approve(client, proposal["id"], assignee="Sara", due_date="2026-12-09")
    assert response.status_code == 200
    action = response.json()
    assert action["status"] == "TODO"
    assert action["proposal_id"] == proposal["id"]
    assert action["meeting_id"] == proposal["meeting_id"]
    assert action["title"] == proposal["text"]
    assert action["assignee"] == "Sara"
    assert action["due_date"] == "2026-12-09"
    assert action["proof_link"] is None


def test_approve_marks_proposal_approved(client):
    _, proposal = _proposal(client)
    approve(client, proposal["id"])
    detail = client.get(f"/api/meetings/{proposal['meeting_id']}").json()
    stored = next(p for p in detail["proposals"] if p["id"] == proposal["id"])
    assert stored["status"] == "APPROVED"
    assert len(detail["actions"]) == 1


def test_approve_without_any_assignee_is_rejected(client):
    # La proposition « vérification des accès » n'a aucun responsable nommé.
    _, proposal = _proposal(client, index=2)
    response = approve(client, proposal["id"], assignee=None)
    assert response.status_code == 422
    assert "assignee" in response.json()["detail"]


def test_approve_twice_is_conflict(client):
    _, proposal = _proposal(client)
    assert approve(client, proposal["id"]).status_code == 200
    second = approve(client, proposal["id"])
    assert second.status_code == 409
    assert "already APPROVED" in second.json()["detail"]


def test_reject_sets_rejected_with_reason(client):
    _, proposal = _proposal(client)
    response = reject(client, proposal["id"], reason="Hors périmètre 2026")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "REJECTED"

    detail = client.get(f"/api/meetings/{proposal['meeting_id']}").json()
    assert detail["actions"] == []
    history = client.get(f"/api/history?proposal_id={proposal['id']}").json()["items"]
    rejection = next(e for e in history if e["event_type"] == "proposal.rejected")
    assert rejection["comment"] == "Hors périmètre 2026"
    assert rejection["actor"] == "Amine"


def test_reject_then_approve_is_conflict(client):
    _, proposal = _proposal(client)
    reject(client, proposal["id"])
    response = approve(client, proposal["id"])
    assert response.status_code == 409
    assert "REJECTED" in response.json()["detail"]


def test_approve_then_reject_is_conflict(client):
    _, proposal = _proposal(client)
    approve(client, proposal["id"])
    response = reject(client, proposal["id"])
    assert response.status_code == 409


def test_patch_proposal_edits_allowed_fields(client):
    _, proposal = _proposal(client)
    response = client.patch(
        f"/api/proposals/{proposal['id']}",
        json={
            "text": "Finaliser les maquettes et les relire",
            "assignee": "Amine",
            "due_date": "2026-12-15",
            "source_quote": "Sara finalise les maquettes (relecture Amine)",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["text"] == "Finaliser les maquettes et les relire"
    assert body["assignee"] == "Amine"
    assert body["due_date"] == "2026-12-15"
    assert body["source_quote"] == "Sara finalise les maquettes (relecture Amine)"
    assert body["status"] == "PROPOSED"


def test_patch_blank_values_clear_optional_fields(client):
    _, proposal = _proposal(client)
    response = client.patch(
        f"/api/proposals/{proposal['id']}",
        json={"assignee": "", "due_date": ""},
    )
    assert response.status_code == 200
    assert response.json()["assignee"] is None
    assert response.json()["due_date"] is None


def test_patch_rejects_malformed_date(client):
    _, proposal = _proposal(client)
    response = client.patch(
        f"/api/proposals/{proposal['id']}", json={"due_date": "hier"}
    )
    assert response.status_code == 422
    assert response.json()["detail"]


def test_patch_unknown_proposal_returns_404(client):
    response = client.patch(
        "/api/proposals/00000000-0000-0000-0000-000000000000", json={"text": "x"}
    )
    assert response.status_code == 404


def test_patch_after_decision_is_conflict(client):
    _, proposal = _proposal(client)
    approve(client, proposal["id"])
    response = client.patch(f"/api/proposals/{proposal['id']}", json={"text": "modifié"})
    assert response.status_code == 409
    assert "PROPOSED" in response.json()["detail"]


def test_collaborator_cannot_approve_nor_reject(client):
    _, proposal = _proposal(client)
    assert approve(client, proposal["id"], headers=COLLABORATOR).status_code == 403
    assert reject(client, proposal["id"], headers=COLLABORATOR).status_code == 403
    assert (
        client.patch(
            f"/api/proposals/{proposal['id']}",
            json={"text": "x"},
            headers=COLLABORATOR,
        ).status_code
        == 403
    )


def test_approve_uses_proposal_due_date_when_body_null(client):
    # La proposition « maquettes » porte une échéance explicite.
    _, proposal = _proposal(client)
    action = approve(client, proposal["id"], due_date=None).json()
    assert action["due_date"] == "2026-12-09"


def test_action_created_event_history(client):
    _, proposal = _proposal(client)
    action = approve(client, proposal["id"], assignee="Sara").json()
    events = client.get(f"/api/actions/{action['id']}/history").json()["items"]
    types = [event["event_type"] for event in events]
    assert types == ["action.created"]
    assert events[0]["new_status"] == "TODO"
    assert events[0]["actor"] == "Amine"


def test_new_action_helper_produces_a_live_action(client):
    response = new_action(client, assignee="Youssef", due_date="2026-12-20")
    assert response.json()["assignee"] == "Youssef"
    assert response.json()["due_date"] == "2026-12-20"
