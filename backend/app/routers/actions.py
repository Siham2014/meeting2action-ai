"""Actions : transitions de statut, soumission, revue finale, historique."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import services
from ..database import get_session
from ..deps import get_action
from ..models import Action, HistoryEvent
from ..roles import READ_DEPENDENCY, WORK_DEPENDENCY, REVIEW_DEPENDENCY
from ..schemas import (
    ActionOut,
    HistoryEventOut,
    HistoryList,
    ReviewIn,
    StatusUpdateIn,
    SubmitIn,
)

router = APIRouter(tags=["actions"])


@router.patch(
    "/api/actions/{action_id}/status",
    response_model=ActionOut,
    summary="Changer le statut d'une action (TODO/IN_PROGRESS/BLOCKED)",
    dependencies=[WORK_DEPENDENCY],
)
def update_status(
    payload: StatusUpdateIn,
    action: Action = Depends(get_action),
    session: Session = Depends(get_session),
) -> ActionOut:
    updated = services.change_action_status(session, action, payload)
    return ActionOut.model_validate(updated)


@router.post(
    "/api/actions/{action_id}/submit",
    response_model=ActionOut,
    summary="Soumettre une réalisation → IN_REVIEW",
    dependencies=[WORK_DEPENDENCY],
)
def submit(
    payload: SubmitIn,
    action: Action = Depends(get_action),
    session: Session = Depends(get_session),
) -> ActionOut:
    updated = services.submit_action(session, action, payload)
    return ActionOut.model_validate(updated)


@router.post(
    "/api/actions/{action_id}/review",
    response_model=ActionOut,
    summary="Revue finale : approve → APPROVED, request_changes → IN_PROGRESS",
    dependencies=[REVIEW_DEPENDENCY],
)
def review(
    payload: ReviewIn,
    action: Action = Depends(get_action),
    session: Session = Depends(get_session),
) -> ActionOut:
    updated = services.review_action(session, action, payload)
    return ActionOut.model_validate(updated)


@router.get(
    "/api/actions/{action_id}/history",
    response_model=HistoryList,
    summary="Historique complet des transitions d'une action",
    dependencies=[READ_DEPENDENCY],
)
def action_history(
    action: Action = Depends(get_action),
    session: Session = Depends(get_session),
) -> HistoryList:
    events = session.scalars(
        select(HistoryEvent)
        .where(HistoryEvent.action_id == action.id)
        .order_by(HistoryEvent.seq.asc())
    ).all()
    return HistoryList(items=[HistoryEventOut.model_validate(e) for e in events])
