"""Tables additionnelles de la réunion en direct (migration additive).

Aucune table existante n'est modifiée : ``create_all`` ne crée que ce qui
manque, les bases SQLite existantes conservent donc tous leurs enregistrements.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .models import new_id, utcnow


class LiveSession(Base):
    """Session de réunion en direct (une par réunion)."""

    __tablename__ = "live_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meeting_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="active")
    mic_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # Toujours faux : l'audio n'est jamais conservé (traité en mémoire).
    audio_persisted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    agent_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    agent_mode: Mapped[str] = mapped_column(String(8), nullable=False, default="chat")
    agent_frequency: Mapped[str] = mapped_column(String(8), nullable=False, default="normal")
    last_analyzed_seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_analysis_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_question_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    analysis_status: Mapped[str] = mapped_column(String(20), nullable=False, default="idle")
    analysis_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"
    __table_args__ = (UniqueConstraint("meeting_id", "client_id", name="uq_segment_client"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meeting_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    client_id: Mapped[str] = mapped_column(String(64), nullable=False)
    speaker: Mapped[str | None] = mapped_column(String(120), nullable=True)
    speaker_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[str] = mapped_column(String(10), nullable=False, default="manual")
    edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )


class LiveProposalMeta(Base):
    """Métadonnées d'une proposition détectée en direct (preuve, confiance)."""

    __tablename__ = "live_proposal_meta"

    proposal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("proposals.id", ondelete="CASCADE"), primary_key=True
    )
    meeting_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    segment_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    kind: Mapped[str] = mapped_column(String(12), nullable=False, default="action")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    uncertainty: Mapped[str | None] = mapped_column(Text, nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    engine: Mapped[str] = mapped_column(String(20), nullable=False, default="rules")
    confirmed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class LiveInsight(Base):
    """Décision ou blocage détecté (information, jamais une tâche)."""

    __tablename__ = "live_insights"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meeting_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    segment_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    kind: Mapped[str] = mapped_column(String(12), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class AgentQuestion(Base):
    __tablename__ = "agent_questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meeting_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    proposal_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("proposals.id", ondelete="CASCADE"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(12), nullable=False)  # assignee|deadline|confirm
    text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="pending")
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    answered_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    agent_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    asked_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class MeetingParticipant(Base):
    __tablename__ = "meeting_participants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meeting_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    role: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    attendance: Mapped[str] = mapped_column(String(10), nullable=False, default="unknown")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )


class NotificationLog(Base):
    """Historique auditable de chaque tentative de notification."""

    __tablename__ = "notification_log"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_notification_idem"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meeting_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    participant_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    recipient_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    recipient_email: Mapped[str] = mapped_column(String(254), nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(80), nullable=False)
    # pending | sent | simulated | failed | skipped
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="pending")
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="simulation_only")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    task_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    subject: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    provider_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


__all__ = [
    "AgentQuestion",
    "LiveInsight",
    "LiveProposalMeta",
    "LiveSession",
    "MeetingParticipant",
    "NotificationLog",
    "TranscriptSegment",
]
