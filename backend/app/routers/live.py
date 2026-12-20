"""Réunion en direct : session, transcription incrémentale, détection, agent."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from .. import agent, live, stt
from ..database import get_session
from ..deps import get_meeting
from ..errors import DomainError, NotFoundError
from ..live_models import AgentQuestion, TranscriptSegment
from ..models import Meeting, utcnow
from ..roles import READ_DEPENDENCY, REVIEW_DEPENDENCY

router = APIRouter(prefix="/api/meetings/{meeting_id}/live", tags=["live"])

AgentMode = Literal["chat", "voice"]
Frequency = Literal["low", "normal", "high"]


class StartIn(BaseModel):
    mic_consent: bool = Field(False, description="Consentement explicite à l'usage du micro.")
    agent_mode: AgentMode = "chat"
    agent_frequency: Frequency = "normal"
    agent_enabled: bool = True


class SettingsIn(BaseModel):
    agent_enabled: bool | None = None
    agent_mode: AgentMode | None = None
    agent_frequency: Frequency | None = None


class SegmentIn(BaseModel):
    client_id: str = Field("", max_length=64)
    text: str
    speaker: str | None = Field(None, max_length=120)
    start_ms: int = 0


class SegmentPatch(BaseModel):
    text: str | None = None
    speaker: str | None = Field(None, max_length=120)


class AnalyzeIn(BaseModel):
    force: bool = False
    segment_ids: list[str] | None = None


class AnswerIn(BaseModel):
    text: str
    answered_by: str = Field("participant", max_length=120)


def _segment(session: Session, meeting: Meeting, segment_id: str) -> TranscriptSegment:
    seg = session.get(TranscriptSegment, segment_id)
    if seg is None or seg.meeting_id != meeting.id:
        raise NotFoundError("segment", segment_id)
    return seg


def _question(session: Session, meeting: Meeting, question_id: str) -> AgentQuestion:
    q = session.get(AgentQuestion, question_id)
    if q is None or q.meeting_id != meeting.id:
        raise NotFoundError("question", question_id)
    return q


@router.get("", summary="État complet de la réunion en direct (reprise de session)",
            dependencies=[READ_DEPENDENCY])
def get_state(meeting: Meeting = Depends(get_meeting), session: Session = Depends(get_session)):
    return live.build_state(session, meeting)


@router.post("/start", summary="Démarrer (ou reprendre) la session — consentement requis",
             dependencies=[REVIEW_DEPENDENCY])
def start(payload: StartIn, meeting: Meeting = Depends(get_meeting),
          session: Session = Depends(get_session)):
    _, recovered = live.start_session(
        session, meeting, mic_consent=payload.mic_consent, agent_mode=payload.agent_mode,
        agent_frequency=payload.agent_frequency, agent_enabled=payload.agent_enabled,
    )
    state = live.build_state(session, meeting)
    state["recovered"] = recovered
    return state


def _transition(verb: str):
    def handler(meeting: Meeting = Depends(get_meeting), session: Session = Depends(get_session)):
        current = live.require_live(session, meeting.id)
        live.change_state(session, current, verb)
        if verb == "stop":
            try:
                live.analyze(session, meeting, current, force=True)
            except Exception:  # noqa: BLE001 - l'arrêt ne doit jamais échouer
                session.rollback()
        return live.build_state(session, meeting)

    return handler


for _verb, _summary in (("pause", "Mettre en pause"), ("resume", "Reprendre"), ("stop", "Arrêter")):
    router.add_api_route(f"/{_verb}", _transition(_verb), methods=["POST"], summary=_summary,
                         dependencies=[REVIEW_DEPENDENCY])


@router.patch("/settings", summary="Agent : activer/couper, mode, fréquence",
              dependencies=[REVIEW_DEPENDENCY])
def update_settings(payload: SettingsIn, meeting: Meeting = Depends(get_meeting),
                    session: Session = Depends(get_session)):
    current = live.require_live(session, meeting.id)
    for field in payload.model_fields_set:
        value = getattr(payload, field)
        if value is not None:
            setattr(current, field, value)
    session.commit()
    return live.session_view(current)


@router.post("/segments", summary="Ajouter un segment saisi manuellement",
             dependencies=[REVIEW_DEPENDENCY])
def add_manual_segment(payload: SegmentIn, meeting: Meeting = Depends(get_meeting),
                       session: Session = Depends(get_session)):
    current = live.require_live(session, meeting.id)
    segment, status = live.add_segment(
        session, meeting, current, client_id=payload.client_id, text=payload.text,
        speaker=payload.speaker, start_ms=payload.start_ms, source="manual",
    )
    return {"status": status, "segment": live.segment_view(segment) if segment else None}


@router.patch("/segments/{segment_id}", summary="Corriger le texte ou le locuteur",
              dependencies=[REVIEW_DEPENDENCY])
def patch_segment(segment_id: str, payload: SegmentPatch, meeting: Meeting = Depends(get_meeting),
                  session: Session = Depends(get_session)):
    live.require_live(session, meeting.id)
    segment = _segment(session, meeting, segment_id)
    live.edit_segment(
        session, meeting, segment, text=payload.text, speaker=payload.speaker,
        speaker_set="speaker" in payload.model_fields_set,
    )
    return live.segment_view(segment)


@router.post("/audio", summary="Transcrire un segment audio WAV 16 kHz mono (en mémoire)",
             dependencies=[REVIEW_DEPENDENCY])
async def post_audio(
    request: Request,
    client_id: str,
    start_ms: int = 0,
    agent_speaking: bool = False,
    meeting: Meeting = Depends(get_meeting),
    session: Session = Depends(get_session),
):
    if stt.settings.stt_provider == "none":
        raise DomainError(503, "Transcription audio désactivée")
    data = await request.body()

    def work():
        current = live.require_live(session, meeting.id)
        if current.status != "active":
            raise DomainError(409, f"live session is {current.status}")
        if agent_speaking:
            return {"status": "ignored_agent_speaking", "segments": []}
        clean_id = client_id.strip()[:50]
        # Les jokers SQL (`%`, `_`) du client_id sont neutralisés : sinon un
        # identifiant comme « dup% » ferait traiter tout chunk « dup… » en
        # doublon et perdrait sa transcription.
        like_pattern = (
            clean_id.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        )
        already = session.scalar(
            select(TranscriptSegment).where(
                TranscriptSegment.meeting_id == meeting.id,
                TranscriptSegment.client_id.like(like_pattern, escape="\\"),
            )
        )
        if already is not None:
            return {"status": "duplicate", "segments": [live.segment_view(already)]}
        try:
            stt.validate_wav(data)
            hint = "Participants : " + ", ".join(meeting.participants or []) + "." if meeting.participants else ""
            results = stt.get_provider().transcribe(data, stt.settings.stt_language, hint)
        except stt.SttUnavailable as exc:
            raise DomainError(503, str(exc)) from exc
        except stt.SttError as exc:
            raise DomainError(422, str(exc)) from exc
        out, statuses = [], []
        for index, item in enumerate(results):
            segment, status = live.add_segment(
                session, meeting, current, client_id=f"{clean_id}:{index}", text=item.text,
                speaker=None, start_ms=start_ms + int(item.start * 1000), source="stt",
            )
            statuses.append(status)
            if segment is not None and status == "created":
                out.append(live.segment_view(segment))
        return {"status": "created" if out else ("silence" if not results else statuses[0]),
                "segments": out}

    return await run_in_threadpool(work)


@router.post("/analyze", summary="Analyse incrémentale (anti-rebond) + question éventuelle de l'agent",
             dependencies=[REVIEW_DEPENDENCY])
def analyze(payload: AnalyzeIn, meeting: Meeting = Depends(get_meeting),
            session: Session = Depends(get_session)):
    current = live.require_live(session, meeting.id)
    started = utcnow()
    result = live.analyze(session, meeting, current, force=payload.force,
                          segment_ids=payload.segment_ids)
    # Polling must not recycle old suggestions into spoken interruptions.
    question = None
    if current.agent_mode != "voice" or result["status"] == "ran" or (
        payload.force and result.get("reason") == "no_new_segments"
    ):
        question = agent.maybe_ask(session, meeting, current, since=None if payload.force else started)
    return {"analysis": result, "question": live.question_view(question) if question else None}


@router.post("/questions/{question_id}/answer", summary="Répondre à l'agent",
             dependencies=[REVIEW_DEPENDENCY])
def answer(question_id: str, payload: AnswerIn, meeting: Meeting = Depends(get_meeting),
           session: Session = Depends(get_session)):
    current = live.require_live(session, meeting.id)
    question = _question(session, meeting, question_id)
    agent.answer_question(session, meeting, current, question, text=payload.text,
                          answered_by=payload.answered_by)
    return live.question_view(question)


@router.post("/questions/{question_id}/dismiss", summary="Ignorer la question",
             dependencies=[REVIEW_DEPENDENCY])
def dismiss(question_id: str, meeting: Meeting = Depends(get_meeting),
            session: Session = Depends(get_session)):
    current = live.require_live(session, meeting.id)
    question = _question(session, meeting, question_id)
    agent.dismiss_question(session, question, current)
    return live.question_view(question)
