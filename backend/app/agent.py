"""Agent de réunion : questions de clarification sobres et bornées.

Garanties :
- une seule question en attente à la fois, jamais pour chaque phrase ;
- cadence (``low`` / ``normal`` / ``high``) : délai minimal entre deux
  questions et plafond par session ;
- au plus 2 questions par (proposition, type) → pas de boucle infinie ;
- les réponses complètent une proposition mais ne l'approuvent JAMAIS et ne
  déclenchent pas de nouvelle question immédiate ;
- l'agent n'affirme jamais qu'une information incertaine est confirmée ;
- agent désactivé / muet → aucune question.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import context, extraction, services, voice_context
from .enums import EventType, ProposalStatus
from .errors import ConflictError, DomainError
from .live import fold
from .live_models import AgentQuestion, LiveProposalMeta, LiveSession
from .models import Meeting, Proposal, new_id, utcnow
from .schemas import ensure_utc

# frequency -> (délai minimal entre questions en s, maximum de questions par session)
FREQUENCIES: dict[str, tuple[int, int]] = {
    "low": (90, 4),
    "normal": (45, 8),
    "high": (20, 15),
}
MAX_ASKS_PER_TARGET = 2
POSITIVE_RE = re.compile(r"(?<![\w-])(?:oui|confirme|confirmé|confirmee|d'accord|exact|ok|bien sur|tout a fait|affirmatif)(?![\w-])")
NEGATIVE_RE = re.compile(r"(?<![\w-])(?:non|pas|jamais|annule|incertain)(?![\w-])")


def _question_text(kind: str, proposal: Proposal) -> str:
    label = proposal.text.rstrip(".")
    if kind == "deadline" and (month := re.search(
        rf"\b({'|'.join(context.MONTHS)}) \d{{1,2}}\b", proposal.source_quote, re.I
    )):
        return f"Pour « {label} », quelle année faut-il retenir pour {month[0]} ?"

    if kind == "assignee":
        return f"Qui est responsable de « {label} » ?"
    if kind == "deadline":
        return f"Quelle est l'échéance pour « {label} » ({proposal.assignee}) ?"
    if proposal.assignee:
        return f"Pouvez-vous confirmer que « {label} » est bien à la charge de {proposal.assignee} ?"
    return f"Pouvez-vous confirmer cet élément : « {label} » ?"


def _asked_counts(session: Session, meeting_id: str) -> dict[tuple[str | None, str], int]:
    rows = session.execute(
        select(AgentQuestion.proposal_id, AgentQuestion.kind, func.count())
        .where(AgentQuestion.meeting_id == meeting_id)
        .group_by(AgentQuestion.proposal_id, AgentQuestion.kind)
    ).all()
    return {(pid, kind): count for pid, kind, count in rows}


def maybe_ask(session: Session, meeting: Meeting, live: LiveSession, *, since: datetime | None = None) -> AgentQuestion | None:
    """Retourne une nouvelle question en attente si, et seulement si, elle est justifiée."""
    if not live.agent_enabled or live.status != "active":
        return None
    gap, max_total = FREQUENCIES.get(live.agent_frequency, FREQUENCIES["normal"])

    questions = list(
        session.scalars(select(AgentQuestion).where(AgentQuestion.meeting_id == meeting.id))
    )
    voice = live.agent_mode == "voice"
    if voice:
        gap, max_total = max(60, gap), min(4, max_total)

    counts = _asked_counts(session, meeting.id)
    metas = {
        m.proposal_id: m
        for m in session.scalars(
            select(LiveProposalMeta).where(LiveProposalMeta.meeting_id == meeting.id)
        )
    }
    proposals = session.scalars(
        select(Proposal)
        .where(
            Proposal.meeting_id == meeting.id,
            Proposal.status == ProposalStatus.PROPOSED.value,
        )
        .order_by(Proposal.position)
    ).all()

    if any(not p.assignee for p in proposals):
        # An explanation of a product is not an assignment. A role only
        # suggests an owner for explicit commitments in the same domain.
        owner = voice_context.technical_owner(session, meeting)
        changed = False
        for proposal in proposals:
            meta = metas.get(proposal.id)
            quote = proposal.source_quote
            if (not owner or not meta or not meta.segment_id or meta.kind in {"decision", "blocker"}
                    or proposal.assignee or re.search(r"\bje\b", fold(quote))
                    or not voice_context.needs_spoken_owner(quote)
                    or not voice_context.TECHNICAL.search(fold(quote))
                    or extraction.find_assignees(quote, list(meeting.participants or []))):
                continue
            _set_field(session, proposal, "agent", assignee=owner, needs_clarification=True)
            meta.uncertainty = "Responsable proposé d’après le rôle technique, à vérifier"
            for q in questions:
                if q.proposal_id == proposal.id and q.status == "pending" and q.kind == "assignee":
                    q.status, q.answered_at = "dismissed", utcnow()
            changed = True
        if changed:
            session.commit()

    # A later turn may have filled the field without using the reply box.
    open_proposals = {p.id: p for p in proposals}
    for q in questions:
        p = open_proposals.get(q.proposal_id)
        if q.status == "pending" and (not p or (q.kind == "assignee" and p.assignee)
                                      or (q.kind == "deadline" and p.due_date)):
            q.status, q.answered_at = "dismissed", utcnow()
    if session.dirty:
        session.commit()
    if any(q.status == "pending" for q in questions) or len(questions) >= max_total:
        return None
    last = ensure_utc(live.last_question_at)
    if last and utcnow() - last < timedelta(seconds=gap):
        return None

    for wanted in (("assignee", "deadline") if voice else ("assignee", "deadline", "confirm")):
        for proposal in proposals:
            meta = metas.get(proposal.id)
            if meta is None or meta.kind == "blocker":
                continue
            if voice and ((wanted == "assignee" and not voice_context.needs_spoken_owner(proposal.source_quote)
                           and not context.MODAL.search(fold(proposal.source_quote)))
                          or not meta.segment_id
                          or meta.kind in {"decision", "blocker"}
                          or (since and ensure_utc(proposal.created_at) < since)
                          or (last and ensure_utc(proposal.created_at) <= last)):
                continue
            if counts.get((proposal.id, wanted), 0) >= (1 if voice else MAX_ASKS_PER_TARGET):
                continue
            if wanted == "assignee" and (proposal.assignee or re.search(
                r"\b(?:envisage|peut-etre|pourrait|reportons)\b", fold(proposal.source_quote)
            )):
                continue
            quote = fold(proposal.source_quote)
            if wanted == "deadline" and (proposal.due_date or not proposal.assignee
                                          or not context.DATE_HINT.search(quote)):
                continue
            if wanted == "confirm":
                if not proposal.assignee or meta.confirmed_by:
                    continue
                if not re.search(r"\b(?:envisage|peut-etre|a confirmer|incertain)\b", quote):
                    continue
            question = AgentQuestion(
                id=new_id(),
                meeting_id=meeting.id,
                proposal_id=proposal.id,
                kind=wanted,
                text=_question_text(wanted, proposal),
                status="pending",
                asked_at=utcnow(),
            )
            session.add(question)
            live.last_question_at = utcnow()
            session.commit()
            return question
    return None


def _set_field(session, proposal: Proposal, actor: str, **changes) -> None:
    for key, value in changes.items():
        setattr(proposal, key, value)
    proposal.updated_at = utcnow()
    services.record(
        session,
        actor=f"live:{actor}",
        event_type=EventType.PROPOSAL_UPDATED,
        proposal=proposal,
        old_status=proposal.status,
        new_status=proposal.status,
        comment=("technical role suggestion: " if actor == "agent" else "clarified by participant answer: ")
        + ", ".join(changes),
    )


def answer_question(
    session: Session,
    meeting: Meeting,
    live: LiveSession,
    question: AgentQuestion,
    *,
    text: str,
    answered_by: str,
) -> AgentQuestion:
    if question.meeting_id != meeting.id:
        raise DomainError(404, f"question not found: {question.id}")
    if question.status != "pending":
        raise ConflictError(f"question already {question.status}")
    answer = " ".join((text or "").split())
    if not answer:
        raise DomainError(422, "answer must not be empty")
    answered_by = " ".join((answered_by or "").split()) or "participant"

    proposal = session.get(Proposal, question.proposal_id) if question.proposal_id else None
    resolved = False
    reply = "Merci. Je note votre réponse (non appliquée automatiquement)."

    if proposal is not None and proposal.status == ProposalStatus.PROPOSED.value:
        meta = session.get(LiveProposalMeta, proposal.id)
        if question.kind == "assignee":
            names = extraction.find_assignees(answer, list(meeting.participants or []))
            if len(names) == 1 and not voice_context.NEGATIVE.search(fold(answer)) and "?" not in answer:
                _set_field(session, proposal, answered_by, assignee=names[0])
                resolved = True
                reply = (
                    f"Noté : {names[0]} proposé comme responsable. "
                    "La proposition reste non confirmée jusqu'à approbation."
                )
            else:
                reply = (
                    "Je n'ai pas pu identifier un participant unique ; "
                    "le responsable reste à définir."
                )
        elif question.kind == "deadline":
            due = None if voice_context.NEGATIVE.search(fold(answer)) else context.due(answer)
            if due is not None:
                _set_field(session, proposal, answered_by, due_date=due)
                resolved = True
                reply = (
                    f"Noté : échéance proposée le {due.isoformat()}. "
                    "La proposition reste non confirmée jusqu'à approbation."
                )
            else:
                reply = (
                    "Je n'ai pas reconnu de date précise ; "
                    "indiquez-la au format « 12 décembre 2026 » ou renseignez-la à la main."
                )
        else:  # confirm
            folded = fold(answer)
            if POSITIVE_RE.search(folded) and not NEGATIVE_RE.search(folded):
                if meta is not None:
                    meta.confirmed_by = answered_by
                    meta.confidence = min(0.95, round(meta.confidence + 0.1, 2))
                _set_field(session, proposal, answered_by, needs_clarification=False)
                resolved = True
                reply = (
                    f"Confirmation de {answered_by} enregistrée. "
                    "La tâche n'est créée qu'après approbation humaine."
                )
            else:
                reply = "Compris : l'élément reste à clarifier et non confirmé."

    question.status = "answered"
    question.answer = answer
    question.answered_by = answered_by
    question.resolved = resolved
    question.agent_reply = reply
    question.answered_at = utcnow()
    # Une réponse ne relance jamais immédiatement une nouvelle question.
    live.last_question_at = utcnow()
    session.commit()
    return question


def dismiss_question(session: Session, question: AgentQuestion, live: LiveSession) -> AgentQuestion:
    if question.status != "pending":
        raise ConflictError(f"question already {question.status}")
    question.status = "dismissed"
    question.answered_at = utcnow()
    live.last_question_at = utcnow()
    session.commit()
    return question

