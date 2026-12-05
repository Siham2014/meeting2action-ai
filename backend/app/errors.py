"""Erreurs métier et handlers HTTP homogènes.

Toutes les réponses d'erreur ont la forme ``{"detail": "..."}``.
"""

from __future__ import annotations

import logging
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("meeting2action")


class DomainError(Exception):
    """Erreur métier levée par les services (état invalide, droits, ...)."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class NotFoundError(DomainError):
    def __init__(self, resource: str, resource_id: str) -> None:
        super().__init__(404, f"{resource} not found: {resource_id}")


class ConflictError(DomainError):
    """Transition ou opération impossible dans l'état courant (HTTP 409)."""

    def __init__(self, detail: str) -> None:
        super().__init__(409, detail)


class ForbiddenError(DomainError):
    def __init__(self, detail: str) -> None:
        super().__init__(403, detail)


class RoleError(DomainError):
    """Rôle de démonstration absent ou invalide (HTTP 400)."""

    def __init__(self, detail: str) -> None:
        super().__init__(400, detail)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain_error(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        messages = []
        for error in exc.errors():
            location = ".".join(str(part) for part in error.get("loc", ()) if part != "body")
            message = error.get("msg", "invalid value")
            messages.append(f"{location}: {message}" if location else message)
        return JSONResponse(status_code=422, content={"detail": "; ".join(messages)})

    @app.exception_handler(Exception)
    async def _unhandled(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(status_code=500, content={"detail": "internal server error"})
