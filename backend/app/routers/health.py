"""Santé du service."""

from __future__ import annotations

from fastapi import APIRouter

from ..schemas import HealthOut

router = APIRouter(tags=["system"])


@router.get("/api/health", response_model=HealthOut, summary="Sonde de santé")
def health() -> HealthOut:
    return HealthOut(status="ok")
