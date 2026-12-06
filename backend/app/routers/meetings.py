"""Réunions : création, consultation, extraction de propositions."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import llm_extraction, services
from ..database import get_session
from ..deps import get_meeting
from ..errors import DomainError
from ..models import Action, Meeting
from ..roles import READ_DEPENDENCY, REVIEW_DEPENDENCY
from ..schemas import (
    ActionList,
    ExtractOut,
    MeetingCreate,
    MeetingDetail,
    MeetingList,
    MeetingOut,
    ProposalOut,
    ActionOut,
)

router = APIRouter(tags=["meetings"])


def _meeting_out(meeting: Meeting) -> MeetingOut:
    return MeetingOut(
        id=meeting.id,
        title=meeting.title,
        participants=list(meeting.participants or []),
        created_at=meeting.created_at,
        proposal_count=len(meeting.proposals),
        action_count=len(meeting.actions),
    )


@router.post(
    "/api/meetings",
    response_model=MeetingOut,
    summary="Créer une réunion à partir d'une transcription",
    dependencies=[REVIEW_DEPENDENCY],
)
def create_meeting(
    payload: MeetingCreate,
    session: Session = Depends(get_session),
) -> MeetingOut:
    meeting = services.create_meeting(session, payload)
    return _meeting_out(meeting)


@router.get(
    "/api/meetings",
    response_model=MeetingList,
    summary="Lister les réunions",
    dependencies=[READ_DEPENDENCY],
)
def list_meetings(session: Session = Depends(get_session)) -> MeetingList:
    meetings = session.scalars(select(Meeting).order_by(Meeting.created_at.desc())).all()
    return MeetingList(items=[_meeting_out(meeting) for meeting in meetings])


@router.get(
    "/api/meetings/{meeting_id}",
    response_model=MeetingDetail,
    summary="Détail d'une réunion (propositions et actions liées)",
    dependencies=[READ_DEPENDENCY],
)
def read_meeting(
    meeting: Meeting = Depends(get_meeting),
) -> MeetingDetail:
    detail = _meeting_out(meeting).model_dump()
    detail.update(
        {
            "transcript": meeting.transcript,
            "proposals": [ProposalOut.model_validate(p) for p in meeting.proposals],
            "actions": [ActionOut.model_validate(a) for a in meeting.actions],
        }
    )
    return MeetingDetail(**detail)


@router.post(
    "/api/meetings/{meeting_id}/extract",
    response_model=ExtractOut,
    summary="Extraire des propositions d'actions (déterministe, idempotent)",
    dependencies=[REVIEW_DEPENDENCY],
)
def extract(
    meeting: Meeting = Depends(get_meeting),
    session: Session = Depends(get_session),
) -> ExtractOut:
    try:
        proposals = services.extract_proposals(session, meeting)
    except llm_extraction.LLMProviderError as exc:
        raise DomainError(502, f"Échec de l'extraction LLM: {exc}")
    return ExtractOut(proposals=[ProposalOut.model_validate(p) for p in proposals])


@router.get(
    "/api/meetings/{meeting_id}/actions",
    response_model=ActionList,
    summary="Actions liées à une réunion",
    dependencies=[READ_DEPENDENCY],
)
def meeting_actions(
    meeting: Meeting = Depends(get_meeting),
    session: Session = Depends(get_session),
) -> ActionList:
    actions = session.scalars(
        select(Action)
        .where(Action.meeting_id == meeting.id)
        .order_by(Action.created_at.asc(), Action.id.asc())
    ).all()
    return ActionList(items=[ActionOut.model_validate(a) for a in actions])
