"""Réunion en direct : session, segments de transcription, analyse incrémentale.

Principes de sécurité :
- aucune session sans consentement micro explicite ;
- l'IA ne crée jamais de tâche : elle ne produit que des ``Proposal`` au
  statut PROPOSED (non confirmées) que les humains approuvent via l'API existante ;
- les doublons (segments et propositions) sont filtrés ; les propositions
  rejetées ne sont jamais re-proposées ;
- l'analyse est anti-rebond et mono-vol (un seul appel modèle à la fois).
"""

from __future__ import annotations

import logging
import re
import threading
from datetime import date, datetime, timedelta
from difflib import SequenceMatcher

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import context, extraction, llm_extraction, services
from .config import settings
from .enums import EventType, ProposalStatus
from .errors import ConflictError, DomainError
from .live_models import (
    AgentQuestion,
    LiveInsight,
    LiveProposalMeta,
    LiveSession,
    TranscriptSegment,
)
from .models import Meeting, Proposal, new_id, utcnow
from .schemas import ensure_utc

logger = logging.getLogger("meeting2action.live")

LIVE_ACTOR = "system:live-extractor"
MAX_SEGMENT_CHARS = 2000
ECHO_WINDOW = timedelta(seconds=120)
_STOPWORDS = frozenset(
    "le la les un une des de du d l et ou a au aux en pour par sur dans que qui "
    "ce cet cette ces se sa son ses est sont il elle on nous vous ils elles je tu "
    "doit doivent faut faudra va vont avec sans plus pas ne y".split()
)
FIRST_PERSON_RE = re.compile(r"^(?:je\b|j'|moi\b)")
DECISION_RE = re.compile(
    r"(?<![\w-])(?:on a decide|nous avons decide|decision|c'est decide|on part sur|on retient|"
    r"convenu|on valide|nous validons|il est decide)(?![\w-])"
)
BLOCKER_RE = re.compile(
    r"(?<![\w-])(?:bloque|bloquee|bloques|blocage|on attend|en attente de|impossible de|"
    r"pas d'acces|pas acces|n'avons pas acces|probleme)(?![\w-])"
)

_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def _lock_for(meeting_id: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(meeting_id, threading.Lock())


def iso(value: datetime | None) -> str | None:
    value = ensure_utc(value)
    return value.strftime("%Y-%m-%dT%H:%M:%S.%fZ") if value else None


def fold(text: str) -> str:
    return " ".join(extraction._fold(text).replace("’", "'").split())


def tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", fold(text)) if len(t) > 2 and t not in _STOPWORDS}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


# ----------------------------------------------------------------- session


def get_live(session: Session, meeting_id: str) -> LiveSession | None:
    return session.scalar(select(LiveSession).where(LiveSession.meeting_id == meeting_id))


def require_live(session: Session, meeting_id: str) -> LiveSession:
    live = get_live(session, meeting_id)
    if live is None:
        raise DomainError(404, "no live session for this meeting; start one first")
    return live


def start_session(
    session: Session,
    meeting: Meeting,
    *,
    mic_consent: bool,
    agent_mode: str = "chat",
    agent_frequency: str = "normal",
    agent_enabled: bool = True,
) -> tuple[LiveSession, bool]:
    """Démarre (ou récupère) la session ; retourne ``(session, recovered)``."""
    if not mic_consent and settings.stt_provider != "none":
        raise DomainError(
            422,
            "explicit consent is required to start a live meeting "
            "(mic_consent must be true; audio is processed in memory and never stored)",
        )
    live = get_live(session, meeting.id)
    now = utcnow()
    if live is not None:
        recovered = live.status in {"active", "paused"}
        if live.status == "stopped":
            live.status = "active"
            live.ended_at = None
        live.mic_consent = mic_consent
        live.consent_at = (live.consent_at or now) if mic_consent else None
        session.commit()
        return live, recovered
    live = LiveSession(
        id=new_id(),
        meeting_id=meeting.id,
        status="active",
        mic_consent=mic_consent,
        consent_at=now if mic_consent else None,
        audio_persisted=False,
        agent_enabled=agent_enabled,
        agent_mode=agent_mode,
        agent_frequency=agent_frequency,
        started_at=now,
    )
    session.add(live)
    services.record(
        session,
        actor="organizer",
        event_type=EventType.MEETING_CREATED,
        meeting_id=meeting.id,
        comment="live session started (microphone consent given)",
    )
    session.commit()
    return live, False


_TRANSITIONS = {
    "pause": ({"active"}, "paused"),
    "resume": ({"paused"}, "active"),
    "stop": ({"active", "paused"}, "stopped"),
}


def change_state(session: Session, live: LiveSession, verb: str) -> LiveSession:
    allowed, target = _TRANSITIONS[verb]
    if live.status not in allowed:
        raise ConflictError(f"cannot {verb} a live session that is {live.status}")
    live.status = target
    if target == "stopped":
        live.ended_at = utcnow()
    session.commit()
    return live


# ---------------------------------------------------------------- segments


def render_transcript(segments: list[TranscriptSegment]) -> str:
    lines = []
    for seg in segments:
        lines.append(f"{seg.speaker}: {seg.text}" if seg.speaker else seg.text)
    return "\n".join(lines)


def list_segments(session: Session, meeting_id: str) -> list[TranscriptSegment]:
    return list(
        session.scalars(
            select(TranscriptSegment)
            .where(TranscriptSegment.meeting_id == meeting_id)
            .order_by(TranscriptSegment.seq)
        )
    )


def sync_meeting_transcript(session: Session, meeting: Meeting) -> None:
    meeting.transcript = render_transcript(list_segments(session, meeting.id))


def _clean(text: str) -> str:
    return " ".join((text or "").split())


def add_segment(
    session: Session,
    meeting: Meeting,
    live: LiveSession,
    *,
    client_id: str,
    text: str,
    speaker: str | None = None,
    start_ms: int = 0,
    source: str = "manual",
) -> tuple[TranscriptSegment | None, str]:
    """Ajoute un segment. Statut : created | duplicate | echo | empty."""
    if live.status != "active":
        raise ConflictError(f"live session is {live.status}; segments are accepted only when active")
    text = _clean(text)[:MAX_SEGMENT_CHARS]
    if not text:
        return None, "empty"
    client_id = (client_id or "").strip() or new_id()

    existing = session.scalar(
        select(TranscriptSegment).where(
            TranscriptSegment.meeting_id == meeting.id, TranscriptSegment.client_id == client_id
        )
    )
    if existing is not None:
        return existing, "duplicate"

    folded = fold(text)
    recent = list(
        session.scalars(
            select(TranscriptSegment)
            .where(TranscriptSegment.meeting_id == meeting.id)
            .order_by(TranscriptSegment.seq.desc())
            .limit(5)
        )
    )
    for seg in recent:
        if (folded.strip(" .!?") == fold(seg.text).strip(" .!?")
                and (not speaker or not seg.speaker or speaker == seg.speaker)):
            return seg, "duplicate"

    # Voix de l'agent captée par le micro : jamais une déclaration de participant.
    cutoff = utcnow() - ECHO_WINDOW
    questions = session.scalars(
        select(AgentQuestion).where(AgentQuestion.meeting_id == meeting.id)
    ).all()
    for question in questions:
        asked = ensure_utc(question.asked_at)
        if asked is None or asked < cutoff:
            continue
        q_folded = fold(question.text)
        if source == "stt" and (
            SequenceMatcher(None, folded, q_folded).ratio() >= 0.7
            or (len(folded) >= 12 and folded in q_folded)
        ):
            return None, "echo"

    seq = (
        session.scalar(
            select(func.max(TranscriptSegment.seq)).where(TranscriptSegment.meeting_id == meeting.id)
        )
        or 0
    ) + 1
    speaker = _clean(speaker or "") or None
    segment = TranscriptSegment(
        id=new_id(),
        meeting_id=meeting.id,
        seq=seq,
        client_id=client_id,
        speaker=speaker,
        speaker_confirmed=bool(speaker) and source != "stt",
        text=text,
        start_ms=max(0, int(start_ms)),
        source=source,
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    session.add(segment)
    session.flush()
    sync_meeting_transcript(session, meeting)
    session.commit()
    return segment, "created"


def edit_segment(
    session: Session,
    meeting: Meeting,
    segment: TranscriptSegment,
    *,
    text: str | None,
    speaker: str | None,
    speaker_set: bool,
) -> TranscriptSegment:
    if text is not None:
        cleaned = _clean(text)[:MAX_SEGMENT_CHARS]
        if not cleaned:
            raise DomainError(422, "text must not be empty")
        if cleaned != segment.text:
            segment.text = cleaned
            segment.edited = True
    if speaker_set:
        segment.speaker = _clean(speaker or "") or None
        segment.speaker_confirmed = segment.speaker is not None
    segment.updated_at = utcnow()
    session.flush()
    sync_meeting_transcript(session, meeting)
    session.commit()
    return segment


# ---------------------------------------------------------------- analyse


def _confidence(item_assignee, item_due, needs_clar: bool, engine: str) -> tuple[float, str | None]:
    score = 0.45
    notes: list[str] = []
    if item_assignee:
        score += 0.2
    else:
        notes.append("responsable non identifié")
    if item_due:
        score += 0.15
    else:
        notes.append("échéance non précisée")
    if needs_clar:
        score -= 0.1
        notes.append("formulation ambiguë ou à confirmer")
    else:
        score += 0.15
    if engine == "llm":
        score += 0.05
    score = round(max(0.05, min(0.95, score)), 2)
    return score, ("; ".join(notes) or None)


def _item_fields(item) -> tuple[str, str, str | None, date | None, bool]:
    due = item.due_date
    if isinstance(due, str):
        due = date.fromisoformat(due)
    return item.text, item.source_quote, item.assignee, due, bool(item.needs_clarification)


def _segment_for_quote(quote: str, segments: list[TranscriptSegment]) -> TranscriptSegment | None:
    q = fold(quote)
    for seg in segments:
        s = fold(seg.text)
        if q and (q in s or s in q):
            return seg
    return None


def _canonical_participant(name: str | None, participants: list[str]) -> str | None:
    if not name:
        return None
    for candidate in participants:
        if fold(candidate) == fold(name):
            return candidate
    return None


def _run_extraction(text: str, participants: list[str]) -> tuple[list, str, str | None]:
    """Retourne (items, moteur, erreur) ; repli règles si le LLM échoue."""
    if settings.extraction_mode == "llm":
        try:
            provider = None
            if settings.llm_provider == "ollama":
                provider = llm_extraction.OllamaProvider(
                    base_url=settings.llm_base_url, model=settings.llm_model,
                    api_key=settings.llm_api_key, timeout=settings.live_llm_timeout_seconds,
                )
            return llm_extraction.extract_with_provider(text, participants, provider), "llm", None
        except llm_extraction.LLMProviderError as exc:
            logger.warning("live extraction: LLM unavailable, rules fallback (%s)", exc)
            return extraction.extract_actions(text, participants), "rules", str(exc)
    return extraction.extract_actions(text, participants), "rules", None


def _detect_insights(session: Session, meeting: Meeting, segments: list[TranscriptSegment]) -> int:
    existing = {
        row.dedupe_key
        for row in session.scalars(select(LiveInsight).where(LiveInsight.meeting_id == meeting.id))
    }
    created = 0
    for seg in segments:
        for sentence in extraction.split_sentences(seg.text):
            folded = fold(sentence)
            kind = context.category(sentence)
            if kind == "discussion":
                continue
            kind = kind or ("decision" if DECISION_RE.search(folded) else (
                "blocker" if BLOCKER_RE.search(folded) else None
            ))
            if not kind:
                continue
            key = kind + ":" + folded
            if key in existing:
                continue
            existing.add(key)
            if kind == "decision":
                # Only supersede a choice explicitly identified in the replacement.
                for old in session.scalars(select(LiveInsight).where(
                    LiveInsight.meeting_id == meeting.id, LiveInsight.kind == "decision"
                )):
                    if context.replaces(folded, fold(old.text)):
                        old.kind = "superseded"
            session.add(
                LiveInsight(
                    id=new_id(),
                    meeting_id=meeting.id,
                    segment_id=seg.id,
                    kind=kind,
                    text=sentence.strip(),
                    dedupe_key=key,
                    created_at=utcnow(),
                )
            )
            created += 1
    return created


def analyze(
    session: Session,
    meeting: Meeting,
    live: LiveSession,
    *,
    force: bool = False,
    segment_ids: list[str] | None = None,
) -> dict:
    """Analyse incrémentale des nouveaux segments (anti-rebond, mono-vol)."""
    lock = _lock_for(meeting.id)
    if not lock.acquire(blocking=False):
        return {"status": "skipped", "reason": "busy"}
    try:
        all_segments = list_segments(session, meeting.id)
        if segment_ids:
            wanted = set(segment_ids)
            fresh = [s for s in all_segments if s.id in wanted]
        else:
            fresh = [
                s for s in all_segments if s.seq > live.last_analyzed_seq and s.source != "answer"
            ]
        if not fresh:
            return {"status": "skipped", "reason": "no_new_segments"}

        now = utcnow()
        if not force and not segment_ids:
            chars = sum(len(s.text) for s in fresh)
            last = ensure_utc(live.last_analysis_at)
            # Give short final turns a bounded wait, even without a next speaker.
            idle = (now - ensure_utc(fresh[-1].updated_at)).total_seconds()
            if chars < settings.live_analysis_min_chars and idle < settings.live_analysis_debounce_seconds:
                return {"status": "skipped", "reason": "not_enough_text"}
            if last and (now - last).total_seconds() < settings.live_analysis_debounce_seconds:
                return {"status": "skipped", "reason": "debounced"}

        text = "\n".join(
            s.text if s.text[-1:] in ".!?…" else s.text + "." for s in fresh
        )
        participants = list(meeting.participants or [])
        live.analysis_status = "running"
        session.commit()

        items, engine, error = _run_extraction(text, participants)
        history = (seg.text for seg in all_segments if seg.seq < fresh[0].seq and seg.source != "answer")
        reviewed = {
            fold(p.source_quote): (None if p.status == ProposalStatus.REJECTED.value else p.assignee)
            for p in session.scalars(select(Proposal).where(Proposal.meeting_id == meeting.id))
            if p.status != ProposalStatus.PROPOSED.value or p.assignee
        }
        items = context.refine(items, text, participants, history, reviewed)
        new_count, merged = _store_proposals(session, meeting, items, fresh, participants, engine)
        insight_count = _detect_insights(session, meeting, fresh)

        if not segment_ids:
            live.last_analyzed_seq = max(s.seq for s in fresh)
        live.last_analysis_at = utcnow()
        live.analysis_status = "fallback_rules" if error else "ok"
        live.analysis_error = error
        session.commit()
        return {
            "status": "ran",
            "engine": engine if not error else "rules-fallback",
            "new_proposals": new_count,
            "merged": merged,
            "insights": insight_count,
            "error": error,
        }
    except Exception:
        session.rollback()
        live.analysis_status = "error"
        session.commit()
        raise
    finally:
        lock.release()


def _store_proposals(
    session: Session,
    meeting: Meeting,
    items: list,
    fresh: list[TranscriptSegment],
    participants: list[str],
    engine: str,
) -> tuple[int, int]:
    existing = list(
        session.scalars(select(Proposal).where(Proposal.meeting_id == meeting.id))
    )
    position = max((p.position for p in existing), default=0)
    created = merged = 0

    for item in items:
        title, quote, assignee, due, needs_clar = _item_fields(item)
        assignee = _canonical_participant(assignee, participants)
        segment = _segment_for_quote(quote, fresh)
        if segment and quote not in segment.text and quote.rstrip(".") in segment.text:
            quote = quote.rstrip(".")
        uncertainty_extra = f"Contexte à vérifier · « {item.support} »" if item.support else None

        # Première personne + locuteur confirmé manuellement → responsable déduit.
        if (
            assignee is None
            and segment is not None
            and segment.speaker_confirmed
            and FIRST_PERSON_RE.match(fold(quote))
        ):
            inferred = _canonical_participant(segment.speaker, participants)
            if inferred:
                assignee = inferred
                uncertainty_extra = "responsable déduit de la 1re personne (locuteur confirmé)"

        title_tokens = tokens(title)
        duplicate: Proposal | None = None
        for prop in existing:
            if context.same(prop, item, participants):
                duplicate = prop
                break

        if duplicate is not None:
            if duplicate.status == ProposalStatus.PROPOSED.value:
                changed = []
                if duplicate.assignee is None and assignee:
                    duplicate.assignee = assignee
                    changed.append("assignee")
                if duplicate.due_date is None and due:
                    duplicate.due_date = due
                    changed.append("due_date")
                meta = session.get(LiveProposalMeta, duplicate.id)
                if meta and quote != duplicate.source_quote and quote not in (meta.uncertainty or ""):
                    meta.uncertainty = f"Autre extrait · « {quote[:300]} »"
                if changed:
                    if meta:
                        meta.confidence, _ = _confidence(duplicate.assignee, duplicate.due_date, True, engine)
                    services.record(
                        session,
                        actor=LIVE_ACTOR,
                        event_type=EventType.PROPOSAL_UPDATED,
                        proposal=duplicate,
                        old_status=duplicate.status,
                        new_status=duplicate.status,
                        comment="live merge (filled): " + ", ".join(changed),
                    )
                    merged += 1
            continue

        position += 1
        confidence, uncertainty = _confidence(assignee, due, needs_clar, engine)
        if item.support:
            confidence = min(confidence, 0.65)
        if uncertainty_extra:
            uncertainty = f"{uncertainty}; {uncertainty_extra}" if uncertainty else uncertainty_extra
        proposal = Proposal(
            id=new_id(),
            meeting_id=meeting.id,
            position=position,
            text=title,
            source_quote=quote,
            assignee=assignee,
            due_date=due,
            needs_clarification=needs_clar or assignee is None,
            status=ProposalStatus.PROPOSED.value,
            created_at=utcnow(),
            updated_at=utcnow(),
        )
        session.add(proposal)
        session.flush()
        session.add(
            LiveProposalMeta(
                proposal_id=proposal.id,
                meeting_id=meeting.id,
                segment_id=segment.id if segment else None,
                kind=_kind_of(quote, due),
                confidence=confidence,
                uncertainty=uncertainty,
                dedupe_key=" ".join(sorted(title_tokens)),
                engine=engine,
                created_at=utcnow(),
            )
        )
        services.record(
            session,
            actor=LIVE_ACTOR,
            event_type=EventType.PROPOSAL_CREATED,
            proposal=proposal,
            new_status=ProposalStatus.PROPOSED.value,
            comment=f"live extraction ({engine}); unconfirmed until human review",
        )
        existing.append(proposal)
        created += 1
    session.commit()
    return created, merged


def _kind_of(quote: str, due: date | None) -> str:
    folded = fold(quote)
    if BLOCKER_RE.search(folded):
        return "blocker"
    if DECISION_RE.search(folded):
        return "decision"
    return "deadline" if due else "action"


# ------------------------------------------------------------------ vues


def proposal_view(proposal: Proposal, meta: LiveProposalMeta | None, segment_text: str | None) -> dict:
    return {
        "id": proposal.id,
        "meeting_id": proposal.meeting_id,
        "text": proposal.text,
        "source_quote": proposal.source_quote,
        "assignee": proposal.assignee,
        "due_date": proposal.due_date.isoformat() if proposal.due_date else None,
        "needs_clarification": proposal.needs_clarification,
        "status": proposal.status,
        "confirmed": False if proposal.status == "PROPOSED" else proposal.status == "APPROVED",
        "unconfirmed": proposal.status == "PROPOSED",
        "kind": meta.kind if meta else "action",
        "confidence": meta.confidence if meta else None,
        "uncertainty": meta.uncertainty if meta else None,
        "evidence_segment_id": meta.segment_id if meta else None,
        "evidence_text": segment_text,
        "engine": meta.engine if meta else None,
        "confirmed_by": meta.confirmed_by if meta else None,
        "live": meta is not None,
    }


def segment_view(seg: TranscriptSegment) -> dict:
    return {
        "id": seg.id,
        "seq": seg.seq,
        "client_id": seg.client_id,
        "speaker": seg.speaker,
        "speaker_confirmed": seg.speaker_confirmed,
        "text": seg.text,
        "start_ms": seg.start_ms,
        "source": seg.source,
        "edited": seg.edited,
        "created_at": iso(seg.created_at),
    }


def question_view(q: AgentQuestion) -> dict:
    return {
        "id": q.id,
        "proposal_id": q.proposal_id,
        "kind": q.kind,
        "text": q.text,
        "status": q.status,
        "answer": q.answer,
        "answered_by": q.answered_by,
        "resolved": q.resolved,
        "agent_reply": q.agent_reply,
        "asked_at": iso(q.asked_at),
        "answered_at": iso(q.answered_at),
    }


def session_view(live: LiveSession) -> dict:
    return {
        "id": live.id,
        "meeting_id": live.meeting_id,
        "status": live.status,
        "mic_consent": live.mic_consent,
        "audio_persisted": live.audio_persisted,
        "agent_enabled": live.agent_enabled,
        "agent_mode": live.agent_mode,
        "agent_frequency": live.agent_frequency,
        "analysis_status": live.analysis_status,
        "analysis_error": live.analysis_error,
        "last_analysis_at": iso(live.last_analysis_at),
        "started_at": iso(live.started_at),
        "ended_at": iso(live.ended_at),
    }


def build_state(session: Session, meeting: Meeting) -> dict:
    from . import stt

    live = get_live(session, meeting.id)
    segments = list_segments(session, meeting.id)
    seg_by_id = {s.id: s for s in segments}
    metas = {
        m.proposal_id: m
        for m in session.scalars(
            select(LiveProposalMeta).where(LiveProposalMeta.meeting_id == meeting.id)
        )
    }
    proposals = list(
        session.scalars(
            select(Proposal).where(Proposal.meeting_id == meeting.id).order_by(Proposal.position)
        )
    )
    views = []
    for prop in proposals:
        meta = metas.get(prop.id)
        if meta is None:
            continue  # seules les propositions détectées en direct sont listées ici
        seg = seg_by_id.get(meta.segment_id) if meta.segment_id else None
        view = proposal_view(prop, meta, seg.text if seg else None)
        if seg and seg.edited and fold(prop.source_quote).strip(".") not in fold(seg.text):
            view.update(confidence=0.0, needs_clarification=True,
                        uncertainty="Extrait modifié depuis l’analyse. Vérifiez ou rejetez cette proposition.")
        views.append(view)
    insights = session.scalars(
        select(LiveInsight).where(LiveInsight.meeting_id == meeting.id).order_by(LiveInsight.created_at)
    ).all()
    questions = session.scalars(
        select(AgentQuestion)
        .where(AgentQuestion.meeting_id == meeting.id)
        .order_by(AgentQuestion.asked_at)
    ).all()
    ok, detail = stt.get_provider().status()
    return {
        "meeting_id": meeting.id,
        "title": meeting.title,
        "participants": list(meeting.participants or []),
        "session": session_view(live) if live else None,
        "segments": [segment_view(s) for s in segments],
        "proposals": views,
        "insights": [
            {"id": i.id, "kind": i.kind, "text": i.text, "segment_id": i.segment_id} for i in insights
        ],
        "questions": [question_view(q) for q in questions],
        "stt": {"available": ok, "detail": detail, "provider": stt.get_provider().name},
    }

