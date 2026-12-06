"""Schémas Pydantic (validation + sérialisation JSON du contrat API).

Conventions :
- identifiants : chaînes UUID ;
- dates d'échéance : ISO 8601 (``YYYY-MM-DD``), ``null`` si absentes ;
- horodatages : ISO 8601 UTC avec ``Z`` (jamais d'heure locale naïve) ;
- ``""`` est normalisé vers ``null`` pour les champs optionnels (souvent
  envoyés tels quels par un formulaire front).
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from pydantic import BaseModel, ConfigDict, field_validator

from .enums import ActionStatus, EventType, ProposalStatus, ReviewDecision


def ensure_utc(value: datetime | None) -> datetime | None:
    """Attache l'UTC aux horodatages naïfs lus depuis SQLite."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _blank_to_none(value):
    return None if value == "" else value


class ApiModel(BaseModel):
    """Base commune : lecture depuis ORM + normalisation des horodatages."""

    model_config = ConfigDict(from_attributes=True)

    @field_validator("*", mode="after")
    @classmethod
    def _normalize_datetimes(cls, value):
        if isinstance(value, datetime):
            return ensure_utc(value)
        if isinstance(value, list):
            return [ensure_utc(item) if isinstance(item, datetime) else item for item in value]
        return value


# ----------------------------------------------------------------- meetings


class MeetingCreate(ApiModel):
    title: str
    transcript: str
    participants: list[str] = []

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title must not be empty")
        return value

    @field_validator("participants")
    @classmethod
    def _clean_participants(cls, value: list[str]) -> list[str]:
        seen: list[str] = []
        for name in value:
            clean = name.strip()
            if clean and clean not in seen:
                seen.append(clean)
        return seen


class MeetingOut(ApiModel):
    id: str
    title: str
    participants: list[str]
    created_at: datetime
    proposal_count: int = 0
    action_count: int = 0


class MeetingDetail(MeetingOut):
    transcript: str
    proposals: list["ProposalOut"] = []
    actions: list["ActionOut"] = []


class MeetingList(ApiModel):
    items: list[MeetingOut]


# --------------------------------------------------------------- proposals


class ProposalOut(ApiModel):
    id: str
    meeting_id: str
    position: int = 0
    text: str
    source_quote: str
    assignee: str | None = None
    due_date: date | None = None
    needs_clarification: bool
    status: ProposalStatus
    created_at: datetime
    updated_at: datetime

    @field_validator("due_date", mode="before")
    @classmethod
    def _due_date(cls, value):
        return _blank_to_none(value)


class ProposalPatch(ApiModel):
    """Champs éditables : text, assignee, due_date, source_quote."""

    text: str | None = None
    assignee: str | None = None
    due_date: date | None = None
    source_quote: str | None = None

    @field_validator("text", "assignee", "source_quote", mode="before")
    @classmethod
    def _blank(cls, value):
        return _blank_to_none(value)

    @field_validator("due_date", mode="before")
    @classmethod
    def _due_date(cls, value):
        return _blank_to_none(value)


class ProposalList(ApiModel):
    items: list[ProposalOut]


class ExtractOut(ApiModel):
    proposals: list[ProposalOut]


class ApproveIn(ApiModel):
    reviewer: str
    assignee: str | None = None
    due_date: date | None = None

    @field_validator("reviewer")
    @classmethod
    def _reviewer(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("reviewer must not be empty")
        return value

    @field_validator("assignee", mode="before")
    @classmethod
    def _assignee(cls, value):
        return _blank_to_none(value)

    @field_validator("due_date", mode="before")
    @classmethod
    def _due_date(cls, value):
        return _blank_to_none(value)


class RejectIn(ApiModel):
    reviewer: str
    reason: str

    @field_validator("reviewer")
    @classmethod
    def _reviewer(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("reviewer must not be empty")
        return value

    @field_validator("reason")
    @classmethod
    def _reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("reason must not be empty")
        return value


# ----------------------------------------------------------------- actions


class ActionOut(ApiModel):
    id: str
    meeting_id: str
    proposal_id: str | None = None
    title: str
    assignee: str
    due_date: date | None = None
    status: ActionStatus
    proof_link: str | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("due_date", mode="before")
    @classmethod
    def _due_date(cls, value):
        return _blank_to_none(value)


class ActionList(ApiModel):
    items: list[ActionOut]


class StatusUpdateIn(ApiModel):
    actor: str
    status: ActionStatus
    comment: str | None = None

    @field_validator("actor")
    @classmethod
    def _actor(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("actor must not be empty")
        return value

    @field_validator("comment", mode="before")
    @classmethod
    def _comment(cls, value):
        return _blank_to_none(value)


class SubmitIn(ApiModel):
    actor: str
    proof_link: str | None = None
    comment: str | None = None

    @field_validator("actor")
    @classmethod
    def _actor(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("actor must not be empty")
        return value

    @field_validator("proof_link", "comment", mode="before")
    @classmethod
    def _blank(cls, value):
        return _blank_to_none(value)


class ReviewIn(ApiModel):
    reviewer: str
    decision: ReviewDecision
    comment: str | None = None

    @field_validator("reviewer")
    @classmethod
    def _reviewer(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("reviewer must not be empty")
        return value

    @field_validator("comment", mode="before")
    @classmethod
    def _comment(cls, value):
        return _blank_to_none(value)


# ----------------------------------------------------------------- history


class HistoryEventOut(ApiModel):
    id: str
    action_id: str | None = None
    proposal_id: str | None = None
    meeting_id: str | None = None
    actor: str
    event_type: EventType
    old_status: str | None = None
    new_status: str | None = None
    comment: str | None = None
    timestamp: datetime


class HistoryList(ApiModel):
    items: list[HistoryEventOut]


# --------------------------------------------------------------- dashboard


class DashboardOut(ApiModel):
    total_actions: int
    in_review: int
    blocked: int
    approved: int
    overdue: int


class HealthOut(ApiModel):
    status: str = "ok"


MeetingDetail.model_rebuild()
