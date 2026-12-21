"""Services métier : cycle complet proposition → validation → action → suivi.

Chaque changement est journalisé (acteur, horodatage, ancien/nouveau statut,
motif) et, le cas échéant, publié vers n8n **après** le commit — jamais une
écriture n8n avant la persistance en base.
"""

from __future__ import annotations

from datetime import date

from . import context, events, extraction, llm_extraction
from .config import settings
from .enums import ActionStatus, EventType, ProposalStatus, ReviewDecision
from .errors import ConflictError, DomainError
from .models import Action, HistoryEvent, Meeting, Proposal, new_id, utcnow
from .schemas import (
    ApproveIn,
    MeetingCreate,
    ProposalPatch,
    RejectIn,
    ReviewIn,
    StatusUpdateIn,
    SubmitIn,
)
from .transitions import (
    DECISION_RESULTS,
    check_review,
    check_status_endpoint_target,
    check_submit,
    check_transition,
)

EXTRACTOR_ACTOR = "system:deterministic-extractor"


# ------------------------------------------------------------- historique


def record(
    session,
    *,
    actor: str,
    event_type: EventType,
    action: Action | None = None,
    proposal: Proposal | None = None,
    meeting_id: str | None = None,
    old_status: str | None = None,
    new_status: str | None = None,
    comment: str | None = None,
) -> HistoryEvent:
    """Journalise une transition (toujours avant le commit)."""
    # Ordre des INSERT : les entités référencées (réunion, proposition,
    # action) doivent être persistées avant l'événement qui les référence.
    session.flush()
    if meeting_id is None:
        if action is not None:
            meeting_id = action.meeting_id
        elif proposal is not None:
            meeting_id = proposal.meeting_id
    event = HistoryEvent(
        id=new_id(),
        action_id=action.id if action is not None else None,
        proposal_id=proposal.id if proposal is not None else None,
        meeting_id=meeting_id,
        actor=actor,
        event_type=event_type.value,
        old_status=old_status,
        new_status=new_status,
        comment=comment,
        timestamp=utcnow(),
    )
    session.add(event)
    return event


# ---------------------------------------------------------------- meetings


def create_meeting(session, payload: MeetingCreate) -> Meeting:
    meeting = Meeting(
        id=new_id(),
        title=payload.title,
        transcript=payload.transcript,
        participants=list(payload.participants),
        created_at=utcnow(),
    )
    session.add(meeting)
    record(
        session,
        actor="organizer",
        event_type=EventType.MEETING_CREATED,
        meeting_id=meeting.id,
        comment=f"meeting '{meeting.title}' created",
    )
    session.commit()
    return meeting


def extract_proposals(session, meeting: Meeting) -> list[Proposal]:
    """Extraction de propositions ; idempotente (retourne l'existant).

    Le mode est sélectionné par ``settings.extraction_mode`` :
    - ``rules`` : moteur déterministe hors ligne (inchangé) ;
    - ``llm``   : fournisseur LLM configurable (Ollama par défaut).

    En cas d'erreur de configuration/connexion du fournisseur LLM, une
    exception est levée : aucune proposition n'est créée et aucune liste
    vide ne masque la panne.
    """
    if meeting.proposals:
        return list(meeting.proposals)

    if settings.extraction_mode == "llm":
        extracted = llm_extraction.extract_with_provider(
            meeting.transcript, meeting.participants
        )
    else:
        extracted = extraction.extract_actions(meeting.transcript, meeting.participants)

    extracted = context.refine(extracted, meeting.transcript, meeting.participants or [])
    created: list[Proposal] = []
    for position, item in enumerate(extracted, start=1):
        due = item.due_date
        if isinstance(due, str):
            due = date.fromisoformat(due)

        assignee = item.assignee
        if assignee is not None and meeting.participants and assignee not in meeting.participants:
            # Aucun responsable inventé : le nom doit figurer parmi les
            # participants déclarés de la réunion.
            assignee = None

        proposal = Proposal(
            id=new_id(),
            meeting_id=meeting.id,
            position=position,
            text=item.text,
            source_quote=item.source_quote,
            assignee=assignee,
            due_date=due,
            needs_clarification=item.needs_clarification,
            status=ProposalStatus.PROPOSED.value,
            created_at=utcnow(),
            updated_at=utcnow(),
        )
        session.add(proposal)
        record(
            session,
            actor=EXTRACTOR_ACTOR,
            event_type=EventType.PROPOSAL_CREATED,
            proposal=proposal,
            new_status=ProposalStatus.PROPOSED.value,
            comment=(
                "llm extraction from transcript"
                if settings.extraction_mode == "llm"
                else "deterministic extraction from transcript"
            ),
        )
        created.append(proposal)

    session.commit()
    return created


# -------------------------------------------------------------- propositions


def patch_proposal(session, proposal: Proposal, patch: ProposalPatch) -> Proposal:
    if proposal.status != ProposalStatus.PROPOSED.value:
        raise ConflictError(
            f"proposal {proposal.id} is {proposal.status}; only PROPOSED proposals "
            "can be edited (a decided proposal is immutable)"
        )

    changes: list[str] = []
    for field in ("text", "assignee", "due_date", "source_quote"):
        if field in patch.model_fields_set:
            setattr(proposal, field, getattr(patch, field))
            changes.append(field)

    proposal.updated_at = utcnow()
    record(
        session,
        actor="organizer",
        event_type=EventType.PROPOSAL_UPDATED,
        proposal=proposal,
        old_status=proposal.status,
        new_status=proposal.status,
        comment="updated: " + ", ".join(changes) if changes else "no field to update",
    )
    session.commit()
    return proposal


def approve_proposal(session, proposal: Proposal, payload: ApproveIn) -> Action:
    if proposal.status == ProposalStatus.APPROVED.value:
        raise ConflictError(f"proposal {proposal.id} is already APPROVED")
    if proposal.status == ProposalStatus.REJECTED.value:
        raise ConflictError(
            f"proposal {proposal.id} is REJECTED; rejected proposals cannot be approved"
        )

    assignee = payload.assignee or proposal.assignee
    if not assignee:
        raise DomainError(
            422,
            "assignee is required to approve a proposal "
            "(the extraction never invents a responsible)",
        )
    due_date = payload.due_date if payload.due_date is not None else proposal.due_date

    proposal.status = ProposalStatus.APPROVED.value
    proposal.assignee = assignee
    proposal.due_date = due_date
    proposal.updated_at = utcnow()

    action = Action(
        id=new_id(),
        meeting_id=proposal.meeting_id,
        proposal_id=proposal.id,
        title=proposal.text,
        assignee=assignee,
        due_date=due_date,
        status=ActionStatus.TODO.value,
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    session.add(action)

    record(
        session,
        actor=payload.reviewer,
        event_type=EventType.PROPOSAL_APPROVED,
        proposal=proposal,
        old_status=ProposalStatus.PROPOSED.value,
        new_status=ProposalStatus.APPROVED.value,
        comment=f"approved by {payload.reviewer}",
    )
    record(
        session,
        actor=payload.reviewer,
        event_type=EventType.ACTION_CREATED,
        action=action,
        new_status=ActionStatus.TODO.value,
        comment=f"action created from proposal {proposal.id}",
    )
    session.commit()

    events.queue_event(
        session,
        events.build_payload(
            "action.created",
            meeting_id=action.meeting_id,
            action_id=action.id,
            title=action.title,
            assignee=action.assignee,
            due_date=action.due_date,
        )
    )
    return action


def reject_proposal(session, proposal: Proposal, payload: RejectIn) -> Proposal:
    if proposal.status != ProposalStatus.PROPOSED.value:
        raise ConflictError(
            f"proposal {proposal.id} is {proposal.status}; only PROPOSED proposals "
            "can be rejected"
        )
    old_status = proposal.status
    proposal.status = ProposalStatus.REJECTED.value
    proposal.updated_at = utcnow()
    record(
        session,
        actor=payload.reviewer,
        event_type=EventType.PROPOSAL_REJECTED,
        proposal=proposal,
        old_status=old_status,
        new_status=ProposalStatus.REJECTED.value,
        comment=payload.reason,
    )
    session.commit()
    return proposal


# ------------------------------------------------------------------ actions


def change_action_status(session, action: Action, payload: StatusUpdateIn) -> Action:
    current = ActionStatus(action.status)
    target = payload.status
    check_status_endpoint_target(target)
    check_transition(current, target)

    action.status = target.value
    action.updated_at = utcnow()
    event_type = (
        EventType.ACTION_BLOCKED
        if target == ActionStatus.BLOCKED
        else EventType.ACTION_STATUS_CHANGED
    )
    record(
        session,
        actor=payload.actor,
        event_type=event_type,
        action=action,
        old_status=current.value,
        new_status=target.value,
        comment=payload.comment,
    )
    session.commit()

    if target == ActionStatus.BLOCKED:
        events.queue_event(
            session,
            events.build_payload(
                "action.blocked",
                meeting_id=action.meeting_id,
                action_id=action.id,
                title=action.title,
                assignee=action.assignee,
                due_date=action.due_date,
            )
        )
    return action


def submit_action(session, action: Action, payload: SubmitIn) -> Action:
    current = ActionStatus(action.status)
    check_submit(current)

    action.status = ActionStatus.IN_REVIEW.value
    if payload.proof_link is not None:
        action.proof_link = payload.proof_link
    action.updated_at = utcnow()
    record(
        session,
        actor=payload.actor,
        event_type=EventType.ACTION_SUBMITTED,
        action=action,
        old_status=current.value,
        new_status=ActionStatus.IN_REVIEW.value,
        comment=payload.comment,
    )
    session.commit()

    events.queue_event(
        session,
        events.build_payload(
            "action.submitted",
            meeting_id=action.meeting_id,
            action_id=action.id,
            title=action.title,
            assignee=action.assignee,
            due_date=action.due_date,
        )
    )
    return action


def review_action(session, action: Action, payload: ReviewIn) -> Action:
    current = ActionStatus(action.status)
    check_review(current)

    target = DECISION_RESULTS[payload.decision]
    if payload.decision == ReviewDecision.REQUEST_CHANGES and not payload.comment:
        raise DomainError(
            422,
            "comment is required when requesting changes "
            "(the responsible must know what to redo)",
        )

    action.status = target.value
    action.updated_at = utcnow()
    approved = payload.decision == ReviewDecision.APPROVE
    record(
        session,
        actor=payload.reviewer,
        event_type=EventType.ACTION_APPROVED if approved else EventType.ACTION_CHANGES_REQUESTED,
        action=action,
        old_status=current.value,
        new_status=target.value,
        comment=payload.comment,
    )
    session.commit()

    if approved:
        events.queue_event(
            session,
            events.build_payload(
                "action.approved",
                meeting_id=action.meeting_id,
                action_id=action.id,
                title=action.title,
                assignee=action.assignee,
                due_date=action.due_date,
            )
        )
    return action
