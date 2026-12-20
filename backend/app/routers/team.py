"""Participants, revue finale par responsable et notifications e-mail (n8n)."""

from __future__ import annotations

from typing import Literal
from uuid import NAMESPACE_URL, uuid5

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import notifications
from ..database import get_session
from ..deps import get_meeting
from ..errors import ConflictError, DomainError, NotFoundError
from ..live_models import MeetingParticipant, NotificationLog
from ..models import Action, Meeting, Proposal, new_id, utcnow
from ..roles import READ_DEPENDENCY, REVIEW_DEPENDENCY

router = APIRouter(tags=["team"])

Attendance = Literal["present", "absent", "unknown"]


def _clean_email(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


class ParticipantIn(BaseModel):
    full_name: str = Field(..., max_length=120)
    email: str | None = None
    role: str = Field("", max_length=60)
    attendance: Attendance = "unknown"

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("full_name must not be empty")
        return value

    @field_validator("email", mode="before")
    @classmethod
    def _email(cls, value):
        value = _clean_email(value)
        if value is not None and not notifications.valid_email(value):
            raise ValueError("invalid email address")
        return value


class ParticipantPatch(BaseModel):
    full_name: str | None = Field(None, max_length=120)
    email: str | None = None
    role: str | None = Field(None, max_length=60)
    attendance: Attendance | None = None

    @field_validator("email", mode="before")
    @classmethod
    def _email(cls, value):
        value = _clean_email(value)
        if value is not None and not notifications.valid_email(value):
            raise ValueError("invalid email address")
        return value


class SendIn(BaseModel):
    event_type: str = "meeting.tasks_assigned"
    participant_ids: list[str] | None = None
    confirm: bool = False


def participant_view(p: MeetingParticipant) -> dict:
    from ..live import iso

    return {
        "id": p.id,
        "meeting_id": p.meeting_id,
        "full_name": p.full_name,
        "email": p.email,
        "email_valid": notifications.valid_email(p.email) if p.email else None,
        "role": p.role,
        "attendance": p.attendance,
        "updated_at": iso(p.updated_at),
    }


def _ensure_seeded(session: Session, meeting: Meeting) -> list[MeetingParticipant]:
    """Crée les fiches des participants déjà listés (réunions existantes)."""
    records = notifications.participants_of(session, meeting.id)
    known = {r.full_name.lower() for r in records}
    added = False
    for name in meeting.participants or []:
        if name.strip() and name.strip().lower() not in known:
            # GET requests do not persist a serverless snapshot. Recreate the
            # same initial participant ID when PATCH opens a fresh copy.
            participant_id = str(uuid5(NAMESPACE_URL, f"m2a:{meeting.id}:{name.strip().lower()}"))
            session.add(MeetingParticipant(id=participant_id, meeting_id=meeting.id,
                                           full_name=name.strip(), created_at=utcnow(),
                                           updated_at=utcnow()))
            known.add(name.strip().lower())
            added = True
    if added:
        session.commit()
        records = notifications.participants_of(session, meeting.id)
    return records


def _sync_names(session: Session, meeting: Meeting) -> None:
    """Garde ``meeting.participants`` (noms) aligné pour l'extraction existante."""
    names = [r.full_name for r in notifications.participants_of(session, meeting.id)]
    for legacy in meeting.participants or []:
        if legacy.lower() not in {n.lower() for n in names}:
            names.append(legacy)
    meeting.participants = names
    session.commit()


def _get_participant(session: Session, meeting: Meeting, pid: str) -> MeetingParticipant:
    p = session.get(MeetingParticipant, pid)
    if p is None or p.meeting_id != meeting.id:
        raise NotFoundError("participant", pid)
    return p


def _name_taken(session, meeting_id: str, name: str, except_id: str | None = None) -> bool:
    return any(
        r.full_name.lower() == name.lower() and r.id != except_id
        for r in notifications.participants_of(session, meeting_id)
    )


@router.get("/api/meetings/{meeting_id}/participants", dependencies=[READ_DEPENDENCY],
            summary="Participants (nom, e-mail, rôle, présence)")
def list_participants(meeting: Meeting = Depends(get_meeting),
                      session: Session = Depends(get_session)):
    return {"items": [participant_view(p) for p in _ensure_seeded(session, meeting)]}


@router.post("/api/meetings/{meeting_id}/participants", dependencies=[REVIEW_DEPENDENCY],
             summary="Ajouter un participant")
def add_participant(payload: ParticipantIn, meeting: Meeting = Depends(get_meeting),
                    session: Session = Depends(get_session)):
    _ensure_seeded(session, meeting)
    if _name_taken(session, meeting.id, payload.full_name):
        raise ConflictError(f"participant already exists: {payload.full_name}")
    record = MeetingParticipant(id=new_id(), meeting_id=meeting.id, full_name=payload.full_name,
                                email=payload.email, role=payload.role,
                                attendance=payload.attendance, created_at=utcnow(),
                                updated_at=utcnow())
    session.add(record)
    session.commit()
    _sync_names(session, meeting)
    return participant_view(record)


@router.patch("/api/meetings/{meeting_id}/participants/{participant_id}",
              dependencies=[REVIEW_DEPENDENCY], summary="Modifier un participant")
def patch_participant(participant_id: str, payload: ParticipantPatch,
                      meeting: Meeting = Depends(get_meeting),
                      session: Session = Depends(get_session)):
    _ensure_seeded(session, meeting)
    record = _get_participant(session, meeting, participant_id)
    old_name = record.full_name
    data = payload.model_dump(exclude_unset=True)
    if "full_name" in data and data["full_name"] is not None:
        new_name = " ".join(data["full_name"].split())
        if not new_name:
            raise DomainError(422, "full_name must not be empty")
        if _name_taken(session, meeting.id, new_name, record.id):
            raise ConflictError(f"participant already exists: {new_name}")
        record.full_name = new_name
    for field in ("email", "role", "attendance"):
        if field in data and (data[field] is not None or field == "email"):
            setattr(record, field, data[field])
    record.updated_at = utcnow()
    if record.full_name != old_name:
        meeting.participants = [record.full_name if n == old_name else n for n in meeting.participants]
        for action in session.scalars(select(Action).where(Action.meeting_id == meeting.id,
                                                           Action.assignee == old_name)):
            action.assignee = record.full_name
        for prop in session.scalars(select(Proposal).where(Proposal.meeting_id == meeting.id,
                                                           Proposal.assignee == old_name)):
            prop.assignee = record.full_name
    session.commit()
    return participant_view(record)


@router.delete("/api/meetings/{meeting_id}/participants/{participant_id}",
               dependencies=[REVIEW_DEPENDENCY], summary="Retirer un participant")
def delete_participant(participant_id: str, meeting: Meeting = Depends(get_meeting),
                       session: Session = Depends(get_session)):
    _ensure_seeded(session, meeting)
    record = _get_participant(session, meeting, participant_id)
    has_tasks = session.scalar(select(Action.id).where(Action.meeting_id == meeting.id,
                                                       Action.assignee == record.full_name).limit(1))
    if has_tasks:
        raise ConflictError("participant has assigned actions; reassign them first")
    meeting.participants = [n for n in meeting.participants if n != record.full_name]
    session.delete(record)
    session.commit()
    return {"deleted": participant_id}


@router.get("/api/meetings/{meeting_id}/review", dependencies=[READ_DEPENDENCY],
            summary="Revue finale : tâches approuvées groupées par responsable")
def review(meeting: Meeting = Depends(get_meeting), session: Session = Depends(get_session)):
    records = _ensure_seeded(session, meeting)
    by_name = {r.full_name.lower(): r for r in records}
    actions = list(session.scalars(select(Action).where(Action.meeting_id == meeting.id)
                                   .order_by(Action.created_at)))
    groups: dict[str, dict] = {}
    for action in actions:
        key = action.assignee.lower()
        record = by_name.get(key)
        group = groups.setdefault(key, {
            "assignee": record.full_name if record else action.assignee,
            "participant": participant_view(record) if record else None,
            "email_ready": bool(record and record.email and notifications.valid_email(record.email)),
            "tasks": [],
        })
        group["tasks"].append({
            "id": action.id, "title": action.title,
            "due_date": action.due_date.isoformat() if action.due_date else None,
            "status": action.status,
        })
    pending = session.scalars(select(Proposal).where(Proposal.meeting_id == meeting.id,
                                                     Proposal.status == "PROPOSED")).all()
    return {
        "meeting_id": meeting.id,
        "title": meeting.title,
        "groups": sorted(groups.values(), key=lambda g: g["assignee"].lower()),
        "task_count": len(actions),
        "pending_proposals": len(pending),
        "participants_without_tasks": [participant_view(r) for r in records
                                       if r.full_name.lower() not in groups],
    }


@router.get("/api/notifications/config", dependencies=[READ_DEPENDENCY],
            summary="Configuration des notifications (sans secret)")
def notification_config():
    return notifications.config_view()


@router.get("/api/meetings/{meeting_id}/notifications/preview", dependencies=[READ_DEPENDENCY],
            summary="Aperçu par participant (aucun envoi)")
def notification_preview(event_type: str = "meeting.tasks_assigned",
                         meeting: Meeting = Depends(get_meeting),
                         session: Session = Depends(get_session)):
    _ensure_seeded(session, meeting)
    return {"config": notifications.config_view(),
            "items": notifications.build_preview(session, meeting, event_type)}


@router.post("/api/meetings/{meeting_id}/notifications/send", dependencies=[REVIEW_DEPENDENCY],
             summary="Envoyer les notifications après confirmation explicite")
def notification_send(payload: SendIn, meeting: Meeting = Depends(get_meeting),
                      session: Session = Depends(get_session)):
    _ensure_seeded(session, meeting)
    results = notifications.send(session, meeting, event_type=payload.event_type,
                                 participant_ids=payload.participant_ids, confirm=payload.confirm)
    return {"mode": notifications.config_view()["mode"], "results": results}


@router.get("/api/meetings/{meeting_id}/notifications", dependencies=[READ_DEPENDENCY],
            summary="Historique auditable des notifications")
def notification_history(meeting: Meeting = Depends(get_meeting),
                         session: Session = Depends(get_session)):
    rows = session.scalars(select(NotificationLog).where(NotificationLog.meeting_id == meeting.id)
                           .order_by(NotificationLog.created_at.desc())).all()
    return {"items": [notifications.log_view(r) for r in rows]}
