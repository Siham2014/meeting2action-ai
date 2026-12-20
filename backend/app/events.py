"""Émission **facultative** des événements métier vers n8n (webhook).

Comportement :
- désactivé par défaut : ``N8N_WEBHOOK_URL`` est vide → aucun appel réseau ;
- le jeton d'authentification n'est envoyé que s'il est configuré ;
- quand renseigné, l'envoi se fait dans un fil d'exécution détaché avec un
  court ``N8N_TIMEOUT_SECONDS`` (2 s par défaut) : une panne de n8n ralentit
  ou perd l'événement, **elle ne bloque jamais l'API** ;
- toutes les erreurs sont journalisées prudemment (``WARNING``), sans
  exception propagée vers l'appelant ;
- un faux transport (:class:`FakeTransport`) permet de tester sans réseau.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import uuid
from datetime import date, datetime, timezone
from typing import Protocol

import httpx

from .config import settings
from .enums import N8N_EVENT_TYPES

logger = logging.getLogger("meeting2action.events")


class Transport(Protocol):
    """Contrat minimal d'un transport d'événements."""

    inline: bool

    def send(
        self,
        url: str,
        payload: dict,
        timeout: float,
        headers: dict[str, str] | None = None,
    ) -> None: ...


class HttpTransport:
    """Transport réel (HTTP POST JSON), exécuté hors du fil de requête."""

    inline = False

    def send(
        self,
        url: str,
        payload: dict,
        timeout: float,
        headers: dict[str, str] | None = None,
    ) -> None:
        response = httpx.post(url, json=payload, headers=headers, timeout=timeout)
        response.raise_for_status()


class FakeTransport:
    """Faux transport pour les tests : mémorise les appels, aucun réseau.

    ``inline=True`` rend l'appel déterministe (pas de fil d'exécution) pour
    que les tests puissent lire ``payloads`` juste après la requête.
    """

    inline = True

    def __init__(self, fail: bool = False) -> None:
        self.payloads: list[dict] = []
        self.urls: list[str] = []
        self.headers: list[dict[str, str] | None] = []
        self.fail = fail

    def send(
        self,
        url: str,
        payload: dict,
        timeout: float,
        headers: dict[str, str] | None = None,
    ) -> None:
        if self.fail:
            raise RuntimeError("simulated n8n outage")
        self.urls.append(url)
        self.payloads.append(payload)
        self.headers.append(dict(headers) if headers is not None else None)


_transport: Transport = HttpTransport()


def set_transport(transport: Transport) -> None:
    """Remplace le transport (tests / usage interne)."""
    global _transport
    _transport = transport


def reset_transport() -> None:
    """Restaure le transport HTTP réel."""
    global _transport
    _transport = HttpTransport()


def build_payload(
    event_type: str,
    *,
    meeting_id: str,
    action_id: str,
    title: str,
    assignee: str,
    due_date: date | str | None,
) -> dict:
    """Construit le corps JSON attendu par le webhook n8n."""
    if isinstance(due_date, date):
        due_value: str | None = due_date.isoformat()
    else:
        due_value = due_date
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "occurred_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "meeting_id": meeting_id,
        "action_id": action_id,
        "title": title,
        "assignee": assignee,
        "due_date": due_value,
    }


def _safe_send(
    url: str,
    payload: dict,
    headers: dict[str, str] | None,
    token: str,
) -> None:
    try:
        _transport.send(url, payload, settings.n8n_timeout_seconds, headers)
        logger.info("n8n event emitted: %s", payload.get("event_type"))
    except Exception as exc:  # noqa: BLE001 - on n'échoue jamais sur n8n
        error_message = str(exc).replace(url, "[REDACTED]")
        if token:
            error_message = error_message.replace(token, "[REDACTED]")
        logger.warning(
            "n8n event delivery failed (%s): %s",
            payload.get("event_type"),
            error_message,
        )


def queue_event(session, payload: dict) -> None:
    """A serverless SQLite commit is private until the Blob write succeeds."""
    if not settings.serverless:
        emit_event(payload)
    elif settings.n8n_webhook_url and "outgoing" in session.info:
        session.info["outgoing"].append(payload)


async def dispatch_saved(client, outgoing: list[dict]) -> str:
    """Await the simulation acknowledgement before the function can be frozen."""
    if not settings.n8n_webhook_token or not settings.n8n_webhook_url:
        return "disabled"
    headers = {settings.n8n_webhook_header_name: settings.n8n_webhook_token}
    results = []
    for payload in outgoing:
        kind = payload["event_type"]
        requests = [(kind, settings.n8n_webhook_url, payload)]
        status = {"action.blocked": "BLOCKED", "action.submitted": "IN_REVIEW"}.get(kind)
        if status and settings.n8n_reminder_url:
            item = {k: payload[k] for k in ("meeting_id", "assignee", "title", "due_date")}
            item.update(id=payload["action_id"], status=status)
            requests.append(("reminder", settings.n8n_reminder_url, {
                "reference_date": payload["occurred_at"][:10], "items": [item],
            }))

        async def deliver(label, url, body):
            code = None
            try:
                response = await client.post(url, json=body, headers=headers,
                                             timeout=settings.n8n_timeout_seconds,
                                             follow_redirects=False)
                code = response.status_code
                response.raise_for_status()
                ack = response.json()
                ok = (isinstance(ack, dict) and ack.get("status") == "ok"
                      and ack.get("email_sent") is False)
                if label == "reminder":
                    ok = ok and ack.get("reminders_count") == 1
                else:
                    ok = ok and ack.get("event_id") == payload["event_id"] and ack.get("event_type") == kind
            except (httpx.HTTPError, ValueError, TypeError):
                ok = False
            logger.log(logging.INFO if ok else logging.WARNING,
                       "n8n %s event=%s status=%s confirmed=%s", label,
                       payload["event_id"], code, ok)
            return f"{label}={'ok' if ok else 'failed'}"

        results.extend(await asyncio.gather(*(deliver(*args) for args in requests)))
    return ", ".join(results)


def emit_event(payload: dict) -> None:
    """Publie un événement si n8n est configuré ; ne lève jamais d'erreur."""
    event_type = payload.get("event_type")
    if event_type not in N8N_EVENT_TYPES:
        logger.warning("event type not allowed by contract: %s", event_type)
        return

    url = settings.n8n_webhook_url
    if not url:
        logger.debug("n8n disabled (N8N_WEBHOOK_URL not set): %s", event_type)
        return

    token = (settings.n8n_webhook_token or "").strip()
    header_name = (
        (settings.n8n_webhook_header_name or "X-M2A-Webhook-Token").strip()
        or "X-M2A-Webhook-Token"
    )
    headers = {header_name: token} if token else None

    if _transport.inline:
        _safe_send(url, payload, headers, token)
        return

    threading.Thread(
        target=_safe_send,
        args=(url, payload, headers, token),
        daemon=True,
        name="n8n-emit",
    ).start()
