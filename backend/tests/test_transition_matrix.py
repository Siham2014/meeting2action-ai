"""Matrice **exhaustive** des transitions : 5 statuts × 6 opérations = 30 cas.

Chaque cas construit une action dans un état donné, tente une opération et
vérifie :
- la transition autorisée par le contrat (HTTP 200 + statut attendu), ou
- le refus strict (HTTP 409 + `{ "detail": ... }` + état inchangé).
"""

from __future__ import annotations

import pytest

from helpers import action_state, new_action, review, set_status, submit

STATES = ["TODO", "IN_PROGRESS", "BLOCKED", "IN_REVIEW", "APPROVED"]

OPERATIONS = [("status", target) for target in ("TODO", "IN_PROGRESS", "BLOCKED")] + [
    ("submit", None),
    ("review", "approve"),
    ("review", "request_changes"),
]

# Seules ces combinaisons (état de départ, opération) sont autorisées.
ALLOWED = {
    ("TODO", "status", "IN_PROGRESS"),
    ("TODO", "status", "BLOCKED"),
    ("IN_PROGRESS", "status", "BLOCKED"),
    ("BLOCKED", "status", "IN_PROGRESS"),
    ("IN_PROGRESS", "submit", None),
    ("IN_REVIEW", "review", "approve"),
    ("IN_REVIEW", "review", "request_changes"),
}

# Statut attendu après une opération autorisée.
FINAL_STATUS = {
    ("status", "TODO"): "TODO",
    ("status", "IN_PROGRESS"): "IN_PROGRESS",
    ("status", "BLOCKED"): "BLOCKED",
    ("submit", None): "IN_REVIEW",
    ("review", "approve"): "APPROVED",
    ("review", "request_changes"): "IN_PROGRESS",
}

CASES = [
    pytest.param(state, op, id=f"{state}--{op[0]}--{op[1] or 'noop'}")
    for state in STATES
    for op in OPERATIONS
]


def _action_in_state(client, state: str) -> dict:
    """Construit une action neuve et la fait progresser jusqu'à ``state``."""
    action = new_action(client).json()
    if state == "TODO":
        return action
    if state in {"IN_PROGRESS", "BLOCKED"}:
        response = set_status(client, action["id"], state)
        assert response.status_code == 200, response.text
        return response.json()
    assert set_status(client, action["id"], "IN_PROGRESS").status_code == 200
    assert submit(client, action["id"]).status_code == 200
    if state == "IN_REVIEW":
        return action_state(client, action)
    assert review(client, action["id"], "approve").status_code == 200
    return action_state(client, action)


def _call(client, action_id: str, op: tuple[str, str | None]):
    kind, value = op
    if kind == "status":
        return set_status(client, action_id, value)
    if kind == "submit":
        return submit(client, action_id)
    return review(client, action_id, value, comment="revue de la matrice")


@pytest.mark.parametrize("state,op", CASES)
def test_transition_matrix(client, state, op):
    action = _action_in_state(client, state)
    assert action["status"] == state  # précondition

    response = _call(client, action["id"], op)
    key = (state, op[0], op[1])

    if key in ALLOWED:
        assert response.status_code == 200, response.text
        expected = FINAL_STATUS[op]
        assert response.json()["status"] == expected
        assert action_state(client, action)["status"] == expected
    else:
        assert response.status_code == 409, response.text
        detail = response.json().get("detail", "")
        assert isinstance(detail, str) and detail, "le 409 doit porter un détail"
        # état strictement inchangé après un refus
        assert action_state(client, action)["status"] == state


def test_matrix_covers_the_whole_surface():
    """Garde-fou : 5 états × 6 opérations, 7 transitions autorisées."""
    assert len(CASES) == 30
    assert len(ALLOWED) == 7
    assert ALLOWED <= {
        (state, op[0], op[1]) for state in STATES for op in OPERATIONS
    }
