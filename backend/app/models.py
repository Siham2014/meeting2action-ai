"""Modèles SQLAlchemy (SQLite locale)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base
from .enums import ActionStatus, ProposalStatus


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    """Horodatage UTC conscient (normalisé à l'écriture comme à la lecture)."""
    return datetime.now(timezone.utc)


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    transcript: Mapped[str] = mapped_column(Text, nullable=False, default="")
    participants: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    proposals: Mapped[list[Proposal]] = relationship(
        back_populates="meeting",
        cascade="all, delete-orphan",
        order_by="Proposal.position",
    )
    actions: Mapped[list[Action]] = relationship(
        back_populates="meeting",
        cascade="all, delete-orphan",
        order_by="Action.created_at",
    )
    # Journal de la réunion (événements sans action/proposition) : supprimé en
    # cascade avec la réunion, comme les événements liés à une action/proposition
    # (ceux-ci le sont aussi par les clés étrangères SQLite).
    history: Mapped[list[HistoryEvent]] = relationship(
        cascade="all, delete-orphan",
        order_by="HistoryEvent.seq",
        primaryjoin="Meeting.id == HistoryEvent.meeting_id",
        foreign_keys="HistoryEvent.meeting_id",
    )


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meeting_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    source_quote: Mapped[str] = mapped_column(Text, nullable=False, default="")
    assignee: Mapped[str | None] = mapped_column(String(120), nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    needs_clarification: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ProposalStatus.PROPOSED.value
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    meeting: Mapped[Meeting] = relationship(back_populates="proposals")
    action: Mapped[Action | None] = relationship(
        back_populates="proposal", uselist=False, cascade="all, delete-orphan"
    )


class Action(Base):
    __tablename__ = "actions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meeting_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    proposal_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("proposals.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    assignee: Mapped[str] = mapped_column(String(120), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ActionStatus.TODO.value)
    proof_link: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    meeting: Mapped[Meeting] = relationship(back_populates="actions")
    proposal: Mapped[Proposal | None] = relationship(back_populates="action")
    history: Mapped[list[HistoryEvent]] = relationship(
        back_populates="action",
        cascade="all, delete-orphan",
        order_by="HistoryEvent.seq",
    )


class HistoryEvent(Base):
    """Journal de toutes les transitions (actor, horodatage, statuts, motif)."""

    __tablename__ = "history_events"

    # Séquence d'insertion (ordre garanti, même à horodatages identiques) ;
    # `id` reste l'identifiant UUID exposé par le contrat API.
    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, default=new_id)
    action_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("actions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    proposal_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("proposals.id", ondelete="CASCADE"), nullable=True, index=True
    )
    meeting_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    old_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    action: Mapped[Action | None] = relationship(back_populates="history")
