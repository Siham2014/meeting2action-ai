"""Cycle de vie des actions : transitions valides et invalides, soumission,
rejet pour correction, approbation finale."""

from __future__ import annotations

from helpers import (
    COLLABORATOR,
    VIEWER,
    action_state,
    new_action,
    review,
    set_status,
    submit,
)


def _submitted_action(client) -> dict:
    action = new_action(client).json()
    assert set_status(client, action["id"], "IN_PROGRESS").status_code == 200
    assert submit(client, action["id"]).status_code == 200
    return action


def test_full_cycle_todo_to_approved(client):
    action = new_action(client).json()
    assert action["status"] == "TODO"

    assert set_status(client, action["id"], "IN_PROGRESS").json()["status"] == "IN_PROGRESS"
    assert submit(client, action["id"]).json()["status"] == "IN_REVIEW"
    reviewed = review(client, action["id"], "approve", comment="Conforme").json()
    assert reviewed["status"] == "APPROVED"
    assert action_state(client, action)["status"] == "APPROVED"


def test_status_can_be_blocked_and_resumed(client):
    action = new_action(client).json()
    blocked = set_status(client, action["id"], "BLOCKED", comment="Dépendance manquante")
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "BLOCKED"

    resumed = set_status(client, action["id"], "IN_PROGRESS", comment="Dépendance réglée")
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "IN_PROGRESS"


def test_noop_transition_is_rejected(client):
    action = new_action(client).json()
    response = set_status(client, action["id"], "TODO")
    assert response.status_code == 409
    assert "no-op" in response.json()["detail"]


def test_status_endpoint_refuses_in_review_target(client):
    action = _submitted_action(client)
    response = set_status(client, action["id"], "IN_REVIEW")
    assert response.status_code == 409
    assert "status endpoint accepts only" in response.json()["detail"]


def test_status_endpoint_refuses_approved_target(client):
    action = new_action(client).json()
    response = set_status(client, action["id"], "APPROVED")
    assert response.status_code == 409
    assert "status endpoint accepts only" in response.json()["detail"]


def test_submit_from_todo_is_rejected(client):
    action = new_action(client).json()
    response = submit(client, action["id"])
    assert response.status_code == 409
    assert "only IN_PROGRESS actions can be submitted" in response.json()["detail"]


def test_submit_from_blocked_is_rejected(client):
    action = new_action(client).json()
    set_status(client, action["id"], "BLOCKED")
    response = submit(client, action["id"])
    assert response.status_code == 409
    assert action_state(client, action)["status"] == "BLOCKED"


def test_review_from_todo_is_rejected(client):
    action = new_action(client).json()
    response = review(client, action["id"], "approve")
    assert response.status_code == 409
    assert "only IN_REVIEW actions can be reviewed" in response.json()["detail"]


def test_submit_stores_proof_link_and_comment(client):
    action = new_action(client).json()
    set_status(client, action["id"], "IN_PROGRESS")
    response = submit(
        client,
        action["id"],
        proof_link="https://preuve.example.test/lot-42",
        comment="Lot 42 en ligne",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "IN_REVIEW"
    assert body["proof_link"] == "https://preuve.example.test/lot-42"


def test_review_request_changes_returns_to_in_progress(client):
    action = _submitted_action(client)
    response = review(
        client, action["id"], "request_changes", comment="Preuve incomplète"
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "IN_PROGRESS"
    assert body["proof_link"] == "https://preuve.example.test/lot-1"

    # Le responsable peut corriger puis resoumettre.
    assert submit(client, action["id"], comment="Preuve corrigée").status_code == 200
    assert review(client, action["id"], "approve", comment="Conforme").status_code == 200
    assert action_state(client, action)["status"] == "APPROVED"


def test_review_request_changes_requires_comment(client):
    action = _submitted_action(client)
    response = review(client, action["id"], "request_changes", comment=None)
    assert response.status_code == 422
    assert "comment" in response.json()["detail"]
    assert action_state(client, action)["status"] == "IN_REVIEW"


def test_approved_action_is_terminal(client):
    action = new_action(client).json()
    set_status(client, action["id"], "IN_PROGRESS")
    submit(client, action["id"])
    review(client, action["id"], "approve")

    assert set_status(client, action["id"], "IN_PROGRESS").status_code == 409
    assert "terminal" in set_status(client, action["id"], "IN_PROGRESS").json()["detail"]
    assert submit(client, action["id"]).status_code == 409
    assert review(client, action["id"], "approve").status_code == 409
    assert review(
        client, action["id"], "request_changes", comment="x"
    ).status_code == 409
    assert action_state(client, action)["status"] == "APPROVED"


def test_unknown_action_returns_404(client):
    unknown = "00000000-0000-0000-0000-000000000000"
    assert set_status(client, unknown, "IN_PROGRESS").status_code == 404
    assert submit(client, unknown).status_code == 404
    assert review(client, unknown, "approve").status_code == 404
    assert client.get(f"/api/actions/{unknown}/history").status_code == 404


def test_viewer_has_read_only_access(client):
    action = new_action(client).json()
    assert set_status(client, action["id"], "IN_PROGRESS", headers=VIEWER).status_code == 403
    assert submit(client, action["id"], headers=VIEWER).status_code == 403
    assert review(client, action["id"], "approve", headers=VIEWER).status_code == 403
    assert client.get(f"/api/actions/{action['id']}/history", headers=VIEWER).status_code == 200


def test_collaborator_drives_but_does_not_review(client):
    action = new_action(client).json()
    assert set_status(
        client, action["id"], "IN_PROGRESS", headers=COLLABORATOR
    ).status_code == 200
    assert submit(client, action["id"], headers=COLLABORATOR).status_code == 200
    assert review(client, action["id"], "approve", headers=COLLABORATOR).status_code == 403
    assert review(
        client, action["id"], "request_changes", comment="x", headers=COLLABORATOR
    ).status_code == 403
