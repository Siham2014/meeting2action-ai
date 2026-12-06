"""Création, consultation et listing des réunions."""

from __future__ import annotations

from uuid import UUID

from helpers import VIEWER, create_meeting, extract_proposals


def test_create_meeting_returns_id_and_title(client):
    response = create_meeting(client, title="Comité de pilotage")
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Comité de pilotage"
    UUID(body["id"])  # identifiant UUID valide
    assert body["proposal_count"] == 0
    assert body["action_count"] == 0


def test_create_meeting_normalizes_participants(client):
    response = create_meeting(client, participants=[" Sara ", "Sara", "Youssef", "  "])
    assert response.status_code == 200
    assert response.json()["participants"] == ["Sara", "Youssef"]


def test_create_meeting_rejects_blank_title(client):
    response = create_meeting(client, title="   ")
    assert response.status_code == 422
    assert response.json()["detail"]


def test_list_and_get_meeting(client):
    created = create_meeting(client).json()

    listed = client.get("/api/meetings")
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert [meeting["id"] for meeting in items] == [created["id"]]

    detail = client.get(f"/api/meetings/{created['id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["id"] == created["id"]
    assert "transcript" in body
    assert body["proposals"] == []
    assert body["actions"] == []


def test_meeting_detail_includes_proposals_and_actions(client):
    created = create_meeting(client).json()
    proposals = extract_proposals(client, created["id"])

    response = client.get(f"/api/meetings/{created['id']}")
    body = response.json()
    assert body["proposal_count"] == len(proposals) == 4
    assert [proposal["text"] for proposal in body["proposals"]] == [
        proposal["text"] for proposal in proposals
    ]


def test_get_unknown_meeting_returns_404(client):
    response = client.get("/api/meetings/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
    assert "meeting not found" in response.json()["detail"]


def test_viewer_can_read_but_not_create(client):
    create_meeting(client)  # organisateur par défaut
    assert client.get("/api/meetings", headers=VIEWER).status_code == 200
    assert create_meeting(client, headers=VIEWER).status_code == 403
