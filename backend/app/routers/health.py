"""Santé du service."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_session
from ..models import Meeting

from ..schemas import HealthOut

router = APIRouter(tags=["system"])


@router.get("/api/health", response_model=HealthOut, summary="Sonde de santé")
def health(session: Session = Depends(get_session)) -> HealthOut:
    session.scalar(select(Meeting.id).limit(1))
    return HealthOut(status="ok")
