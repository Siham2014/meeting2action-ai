"""Propositions : édition, approbation (→ action), rejet."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import services
from ..database import get_session
from ..deps import get_proposal
from ..models import Proposal
from ..roles import REVIEW_DEPENDENCY
from ..schemas import ActionOut, ApproveIn, ProposalOut, ProposalPatch, RejectIn

router = APIRouter(tags=["proposals"])


@router.patch(
    "/api/proposals/{proposal_id}",
    response_model=ProposalOut,
    summary="Éditer une proposition (text, assignee, due_date, source_quote)",
    dependencies=[REVIEW_DEPENDENCY],
)
def patch_proposal(
    payload: ProposalPatch,
    proposal: Proposal = Depends(get_proposal),
    session: Session = Depends(get_session),
) -> ProposalOut:
    updated = services.patch_proposal(session, proposal, payload)
    return ProposalOut.model_validate(updated)


@router.post(
    "/api/proposals/{proposal_id}/approve",
    response_model=ActionOut,
    summary="Approuver explicitement une proposition → crée une action TODO",
    dependencies=[REVIEW_DEPENDENCY],
)
def approve_proposal(
    payload: ApproveIn,
    proposal: Proposal = Depends(get_proposal),
    session: Session = Depends(get_session),
) -> ActionOut:
    action = services.approve_proposal(session, proposal, payload)
    return ActionOut.model_validate(action)


@router.post(
    "/api/proposals/{proposal_id}/reject",
    response_model=ProposalOut,
    summary="Rejeter une proposition avec motif",
    dependencies=[REVIEW_DEPENDENCY],
)
def reject_proposal(
    payload: RejectIn,
    proposal: Proposal = Depends(get_proposal),
    session: Session = Depends(get_session),
) -> ProposalOut:
    rejected = services.reject_proposal(session, proposal, payload)
    return ProposalOut.model_validate(rejected)
