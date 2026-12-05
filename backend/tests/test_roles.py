"""Rôles du mode démonstration (organizer / collaborator / viewer).

Ces tests vérifient aussi que le dispositif est **explicite** : en-tête
``X-Demo-Role``, rôle par défaut configurable, erreurs claires.
"""

from __future__ import annotations

from app.config import settings

from helpers import (
    COLLABORATOR,
    VIEWER,
    approve,
    create_meeting,
    new_action,
    review,
    set_status,
    submit,
)


def test_default_role_is_organizer(client):
    """Sans en-tête, la démo reste utilisable (rôle par défaut)."""
    meeting = create_meeting(client)
    assert meeting.status_code == 200
    from helpers import extract_proposals

    proposals = extract_proposals(client, meeting.json()["id"])
    assert approve(client, proposals[0]["id"]).status_code == 200


def test_viewer_can_read_everything(client):
    action = new_action(client).json()
    assert client.get("/api/health", headers=VIEWER).status_code == 200
    assert client.get("/api/meetings", headers=VIEWER).status_code == 200
    assert (
        client.get(f"/api/meetings/{action['meeting_id']}", headers=VIEWER).status_code
        == 200
    )
    assert client.get("/api/dashboard", headers=VIEWER).status_code == 200
    assert client.get("/api/history", headers=VIEWER).status_code == 200


def test_viewer_cannot_write_anything(client):
    action = new_action(client).json()
    assert create_meeting(client, headers=VIEWER).status_code == 403
    assert (
        client.post(
            f"/api/meetings/{action['meeting_id']}/extract", headers=VIEWER
        ).status_code
        == 403
    )
    assert set_status(client, action["id"], "IN_PROGRESS", headers=VIEWER).status_code == 403
    assert submit(client, action["id"], headers=VIEWER).status_code == 403
    assert review(client, action["id"], "approve", headers=VIEWER).status_code == 403


def test_collaborator_cannot_create_nor_review(client):
    action = new_action(client).json()
    from helpers import extract_proposals

    meeting = create_meeting(client, title="Réunion 2").json()
    proposals = extract_proposals(client, meeting["id"])
    assert create_meeting(client, headers=COLLABORATOR).status_code == 403
    assert approve(client, proposals[0]["id"], headers=COLLABORATOR).status_code == 403
    assert review(client, action["id"], "approve", headers=COLLABORATOR).status_code == 403
    assert set_status(client, action["id"], "IN_PROGRESS", headers=COLLABORATOR).status_code == 200
    assert submit(client, action["id"], headers=COLLABORATOR).status_code == 200


def test_unknown_role_is_rejected_with_clear_detail(client):
    response = client.get("/api/meetings", headers={"X-Demo-Role": "root"})
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "unknown demo role" in detail
    assert "organizer" in detail and "collaborator" in detail and "viewer" in detail


def test_role_header_is_case_insensitive(client):
    response = client.get("/api/meetings", headers={"X-Demo-Role": "VIEWER"})
    assert response.status_code == 200


def test_default_role_can_be_downgraded_via_env(client):
    previous = settings.demo_default_role
    settings.demo_default_role = "viewer"
    try:
        assert create_meeting(client).status_code == 403
        assert client.get("/api/meetings").status_code == 200
    finally:
        settings.demo_default_role = previous


def test_openapi_documents_that_demo_roles_are_not_production_auth(client):
    spec = client.get("/openapi.json").json()
    description = spec["info"]["description"]
    assert "X-Demo-Role" in description
    assert "ne remplace PAS une authentification de production" in description
