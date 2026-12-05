"""Dépendances FastAPI : chargement des entités ou erreur 404."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from .database import get_session
from .errors import NotFoundError
from .models import Action, Meeting, Proposal


def get_meeting(meeting_id: str, session: Session = Depends(get_session)) -> Meeting:
    meeting = session.get(Meeting, meeting_id)
    if meeting is None:
        raise NotFoundError("meeting", meeting_id)
    return meeting


def get_proposal(proposal_id: str, session: Session = Depends(get_session)) -> Proposal:
    proposal = session.get(Proposal, proposal_id)
    if proposal is None:
        raise NotFoundError("proposal", proposal_id)
    return proposal


def get_action(action_id: str, session: Session = Depends(get_session)) -> Action:
    action = session.get(Action, action_id)
    if action is None:
        raise NotFoundError("action", action_id)
    return action
