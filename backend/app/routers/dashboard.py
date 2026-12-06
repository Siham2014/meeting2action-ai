"""Tableau de bord (jury) et journal global des transitions."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_session
from ..enums import ActionStatus
from ..models import Action, HistoryEvent
from ..roles import READ_DEPENDENCY
from ..schemas import DashboardOut, HistoryEventOut, HistoryList

router = APIRouter(tags=["dashboard"])


@router.get(
    "/api/dashboard",
    response_model=DashboardOut,
    summary="Synthèse des actions (dont retards)",
    dependencies=[READ_DEPENDENCY],
)
def dashboard(session: Session = Depends(get_session)) -> DashboardOut:
    def count_status(status: ActionStatus) -> int:
        return int(
            session.scalar(
                select(func.count()).select_from(Action).where(Action.status == status.value)
            )
            or 0
        )

    total = int(
        session.scalar(select(func.count()).select_from(Action)) or 0
    )
    overdue = int(
        session.scalar(
            select(func.count())
            .select_from(Action)
            .where(
                Action.due_date.is_not(None),
                Action.due_date < datetime.now(timezone.utc).date(),
                Action.status != ActionStatus.APPROVED.value,
            )
        )
        or 0
    )
    return DashboardOut(
        total_actions=total,
        in_review=count_status(ActionStatus.IN_REVIEW),
        blocked=count_status(ActionStatus.BLOCKED),
        approved=count_status(ActionStatus.APPROVED),
        overdue=overdue,
    )


@router.get(
    "/api/history",
    response_model=HistoryList,
    summary="Journal global des transitions (filtres facultatifs)",
    dependencies=[READ_DEPENDENCY],
)
def global_history(
    meeting_id: str | None = Query(default=None),
    action_id: str | None = Query(default=None),
    proposal_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    session: Session = Depends(get_session),
) -> HistoryList:
    """Extra du contrat : historique consultable de toutes les transitions."""
    statement = select(HistoryEvent)
    if meeting_id:
        statement = statement.where(HistoryEvent.meeting_id == meeting_id)
    if action_id:
        statement = statement.where(HistoryEvent.action_id == action_id)
    if proposal_id:
        statement = statement.where(HistoryEvent.proposal_id == proposal_id)
    statement = statement.order_by(HistoryEvent.seq.desc()).limit(limit)
    events = session.scalars(statement).all()
    return HistoryList(items=[HistoryEventOut.model_validate(e) for e in events])
