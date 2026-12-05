"""Domaines métier partagés (statuts et rôles)."""

from __future__ import annotations

from enum import Enum


class ProposalStatus(str, Enum):
    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ActionStatus(str, Enum):
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    BLOCKED = "BLOCKED"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"


class ReviewDecision(str, Enum):
    APPROVE = "approve"
    REQUEST_CHANGES = "request_changes"


class Role(str, Enum):
    """Rôles du mode démonstration (voir ``app/roles.py``)."""

    ORGANIZER = "organizer"
    COLLABORATOR = "collaborator"
    VIEWER = "viewer"


class EventType(str, Enum):
    """Types d'événements journalisés dans l'historique."""

    MEETING_CREATED = "meeting.created"
    PROPOSAL_CREATED = "proposal.created"
    PROPOSAL_UPDATED = "proposal.updated"
    PROPOSAL_APPROVED = "proposal.approved"
    PROPOSAL_REJECTED = "proposal.rejected"
    ACTION_CREATED = "action.created"
    ACTION_STATUS_CHANGED = "action.status_changed"
    ACTION_BLOCKED = "action.blocked"
    ACTION_SUBMITTED = "action.submitted"
    ACTION_APPROVED = "action.approved"
    ACTION_CHANGES_REQUESTED = "action.changes_requested"


# Types autorisés pour les webhooks n8n (docs/API_CONTRACT.md).
N8N_EVENT_TYPES = frozenset(
    {"action.created", "action.submitted", "action.approved", "action.blocked"}
)
