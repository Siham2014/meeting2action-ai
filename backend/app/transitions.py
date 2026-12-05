"""Moteur de transitions des actions.

Règles métier (docs/API_CONTRACT.md + prompt backend) :

- ``TODO`` → ``IN_PROGRESS`` / ``BLOCKED``
- ``IN_PROGRESS`` → ``BLOCKED``
- ``BLOCKED`` → ``IN_PROGRESS``
- ``IN_PROGRESS`` → ``IN_REVIEW`` uniquement via ``POST /api/actions/{id}/submit``
- ``IN_REVIEW`` → ``APPROVED`` ou ``IN_PROGRESS`` uniquement via
  ``POST /api/actions/{id}/review``
- ``APPROVED`` est terminal.

Toute transition hors graphe est refusée avec HTTP 409.
"""

from __future__ import annotations

from .enums import ActionStatus, ReviewDecision
from .errors import ConflictError

ALLOWED_TRANSITIONS: dict[ActionStatus, frozenset[ActionStatus]] = {
    ActionStatus.TODO: frozenset({ActionStatus.IN_PROGRESS, ActionStatus.BLOCKED}),
    ActionStatus.IN_PROGRESS: frozenset({ActionStatus.BLOCKED}),
    ActionStatus.BLOCKED: frozenset({ActionStatus.IN_PROGRESS}),
    ActionStatus.IN_REVIEW: frozenset(),
    ActionStatus.APPROVED: frozenset(),
}

# Statuts acceptés par PATCH /api/actions/{id}/status.
STATUS_ENDPOINT_TARGETS = frozenset(
    {ActionStatus.TODO, ActionStatus.IN_PROGRESS, ActionStatus.BLOCKED}
)

# Une réalisation ne peut être soumise que depuis l'état en cours.
SUBMIT_SOURCE = ActionStatus.IN_PROGRESS

# Un revue n'a de sens que sur une réalisation soumise.
REVIEW_SOURCE = ActionStatus.IN_REVIEW

DECISION_RESULTS: dict[ReviewDecision, ActionStatus] = {
    ReviewDecision.APPROVE: ActionStatus.APPROVED,
    ReviewDecision.REQUEST_CHANGES: ActionStatus.IN_PROGRESS,
}


def check_transition(current: ActionStatus, target: ActionStatus) -> None:
    """Lève :class:`ConflictError` si ``current → target`` est interdit."""
    if target == current:
        raise ConflictError(f"no-op transition {current.value} → {target.value} is not allowed")
    allowed = ALLOWED_TRANSITIONS.get(current, frozenset())
    if target not in allowed:
        if current == ActionStatus.APPROVED:
            hint = "APPROVED is terminal: a validated task cannot be reopened"
        elif current == ActionStatus.IN_REVIEW:
            hint = "use submit/review endpoints to move an IN_REVIEW action"
        else:
            hint = "allowed: " + ", ".join(
                sorted(status.value for status in allowed)
            )
        raise ConflictError(
            f"invalid transition {current.value} → {target.value}; {hint}"
        )


def check_status_endpoint_target(target: ActionStatus) -> None:
    if target not in STATUS_ENDPOINT_TARGETS:
        raise ConflictError(
            f"status endpoint accepts only "
            f"{sorted(status.value for status in STATUS_ENDPOINT_TARGETS)}, "
            f"got {target.value}; use submit/review endpoints instead"
        )


def check_submit(current: ActionStatus) -> None:
    if current != SUBMIT_SOURCE:
        raise ConflictError(
            f"cannot submit an action in {current.value}; "
            f"only {SUBMIT_SOURCE.value} actions can be submitted"
        )


def check_review(current: ActionStatus) -> None:
    if current != REVIEW_SOURCE:
        raise ConflictError(
            f"cannot review an action in {current.value}; "
            f"only {REVIEW_SOURCE.value} actions can be reviewed"
        )
