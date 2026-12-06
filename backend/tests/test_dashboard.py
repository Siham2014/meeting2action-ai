"""Tableau de bord : compteurs et retards."""

from __future__ import annotations

from helpers import new_action, review, set_status, submit

FUTURE_DUE = "2999-12-31"
PAST_DUE = "2000-01-01"


def test_dashboard_is_zero_when_empty(client):
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    assert response.json() == {
        "total_actions": 0,
        "in_review": 0,
        "blocked": 0,
        "approved": 0,
        "overdue": 0,
    }


def test_dashboard_counts_statuses_and_overdue(client):
    # 1. À faire, échéance lointaine → pas de retard.
    new_action(client, assignee="Sara", due_date=FUTURE_DUE)

    # 2. Bloquée, échéance dépassée → retard.
    blocked = new_action(client, assignee="Youssef", due_date=PAST_DUE).json()
    set_status(client, blocked["id"], "BLOCKED", comment="En attente")

    # 3. En revue, échéance dépassée → retard + in_review.
    in_review = new_action(client, assignee="Amine", due_date=PAST_DUE).json()
    set_status(client, in_review["id"], "IN_PROGRESS")
    submit(client, in_review["id"])

    # 4. Approuvée, échéance dépassée → plus comptée comme retard.
    approved = new_action(client, assignee="Sara", due_date=PAST_DUE).json()
    set_status(client, approved["id"], "IN_PROGRESS")
    submit(client, approved["id"])
    review(client, approved["id"], "approve", comment="Conforme")

    # 5. Sans échéance → jamais de retard.
    new_action(client, assignee="Youssef", due_date=None, proposal_index=1)

    dashboard = client.get("/api/dashboard").json()
    assert dashboard == {
        "total_actions": 5,
        "in_review": 1,
        "blocked": 1,
        "approved": 1,
        "overdue": 2,
    }


def test_dashboard_ignores_proposals_that_are_not_actions(client):
    from helpers import create_meeting, extract_proposals

    meeting = create_meeting(client).json()
    extract_proposals(client, meeting["id"])  # 4 propositions, 0 action
    dashboard = client.get("/api/dashboard").json()
    assert dashboard["total_actions"] == 0
