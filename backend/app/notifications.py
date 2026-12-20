"""Notifications par e-mail via n8n : aperçu, envoi confirmé, audit, idempotence.

Sécurité :
- ``NOTIFICATIONS_MODE=simulation_only`` par défaut : n8n reçoit ``mode`` et ne
  doit envoyer aucun e-mail ; sans URL n8n, rien ne sort du backend ;
- ``real_email`` exige en plus une liste blanche ``NOTIFY_ALLOWED_RECIPIENTS`` :
  tout destinataire absent est ignoré (utiliser des boîtes de test) ;
- le jeton ``X-M2A-Webhook-Token`` ne vit que côté backend (jamais dans le front) ;
- chaque tentative est consignée dans ``notification_log`` ;
- clé d'idempotence = destinataire + événement + empreinte des tâches : un
  second clic ne renvoie rien ; seul un échec peut être retenté ;
- relances avec backoff exponentiel sur erreurs réseau / 5xx / 429.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from datetime import date, timedelta
from typing import Protocol

import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import settings
from .errors import DomainError
from .live_models import MeetingParticipant, NotificationLog
from .models import Action, Meeting, new_id, utcnow

logger = logging.getLogger("meeting2action.notifications")

EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$")

EVENT_TYPES = (
    "meeting.tasks_assigned",
    "action.updated",
    "action.submitted",
    "action.approved",
    "action.blocked",
    "action.reminder",
)
_SUBJECTS = {
    "meeting.tasks_assigned": "Vos tâches suite à la réunion « {title} »",
    "action.updated": "Mise à jour de vos tâches — « {title} »",
    "action.submitted": "Tâche(s) soumise(s) pour revue — « {title} »",
    "action.approved": "Tâche(s) approuvée(s) — « {title} »",
    "action.blocked": "Tâche(s) bloquée(s) — « {title} »",
    "action.reminder": "Rappel d'échéance — « {title} »",
}
_INTROS = {
    "meeting.tasks_assigned": "Voici les tâches qui vous ont été attribuées lors de la réunion :",
    "action.updated": "Vos tâches ont été mises à jour :",
    "action.submitted": "Ces tâches ont été soumises et attendent une revue :",
    "action.approved": "Ces tâches ont été approuvées. Merci !",
    "action.blocked": "Ces tâches sont signalées comme bloquées :",
    "action.reminder": "Ces tâches arrivent à échéance ou sont en retard :",
}
OPEN_STATUSES = {"TODO", "IN_PROGRESS", "BLOCKED", "IN_REVIEW"}


def valid_email(value: str | None) -> bool:
    return bool(value) and len(value) <= 254 and EMAIL_RE.match(value) is not None


class NotifyError(RuntimeError):
    def __init__(self, message: str, retryable: bool = True) -> None:
        super().__init__(message)
        self.retryable = retryable


class NotifyTransport(Protocol):
    def post(self, url: str, payload: dict, headers: dict[str, str], timeout: float) -> tuple[int, str]: ...


class HttpNotifyTransport:
    def post(self, url, payload, headers, timeout):
        response = httpx.post(url, json=payload, headers=headers, timeout=timeout)
        return response.status_code, response.text


class FakeNotifyTransport:
    """Transport de test : mémorise les envois ; ``script`` = réponses successives."""

    def __init__(self, script: list | None = None) -> None:
        self.calls: list[dict] = []
        self.headers: list[dict[str, str]] = []
        self.script = list(script or [])

    def post(self, url, payload, headers, timeout):
        self.calls.append(payload)
        self.headers.append(dict(headers))
        if self.script:
            step = self.script.pop(0)
            if isinstance(step, Exception):
                raise step
            return step
        email_sent = payload.get("mode") == "real_email"
        return 200, json.dumps({"ok": True, "email_sent": email_sent, "simulated": not email_sent})


_transport: NotifyTransport = HttpNotifyTransport()


def set_transport(transport: NotifyTransport | None) -> None:
    global _transport
    _transport = transport or HttpNotifyTransport()


def config_view() -> dict:
    return {
        "mode": settings.notifications_mode,
        "webhook_configured": bool(settings.n8n_notify_webhook_url),
        "token_configured": bool(settings.n8n_webhook_token),
        "allowed_recipients_count": len(settings.notify_allowed_recipients),
        "max_attempts": settings.notify_max_attempts,
        "event_types": list(EVENT_TYPES),
    }


# ----------------------------------------------------------- tâches / aperçu


def _tasks_for(event_type: str, actions: list[Action], today: date) -> list[Action]:
    if event_type in {"meeting.tasks_assigned", "action.updated"}:
        return [a for a in actions if a.status in OPEN_STATUSES]
    if event_type == "action.submitted":
        return [a for a in actions if a.status == "IN_REVIEW"]
    if event_type == "action.approved":
        return [a for a in actions if a.status == "APPROVED"]
    if event_type == "action.blocked":
        return [a for a in actions if a.status == "BLOCKED"]
    horizon = today + timedelta(days=2)
    return [a for a in actions if a.status in OPEN_STATUSES and a.due_date and a.due_date <= horizon]


def _task_dict(action: Action, today: date) -> dict:
    return {
        "action_id": action.id,
        "title": action.title,
        "due_date": action.due_date.isoformat() if action.due_date else None,
        "status": action.status,
        "overdue": bool(action.due_date and action.due_date < today and action.status != "APPROVED"),
        "link": f"{settings.app_base_url}/actions",
    }


def _render(meeting: Meeting, name: str, event_type: str, tasks: list[dict]) -> tuple[str, str]:
    subject = _SUBJECTS[event_type].format(title=meeting.title)
    lines = [f"Bonjour {name},", "", _INTROS[event_type], ""]
    for task in tasks:
        due = f" — échéance : {task['due_date']}" if task["due_date"] else " — sans échéance"
        late = " (EN RETARD)" if task["overdue"] else ""
        lines.append(f"• {task['title']}{due}{late} [{task['status']}]")
    lines += ["", f"Voir mes tâches : {settings.app_base_url}/actions", "", "— MEETING2ACTION AI"]
    return subject, "\n".join(lines)


def _idempotency_key(meeting_id: str, participant: MeetingParticipant, event_type: str, tasks: list[dict]) -> str:
    digest = json.dumps(
        [(t["action_id"], t["title"], t["due_date"], t["status"]) for t in sorted(tasks, key=lambda t: t["action_id"])]
    )
    raw = f"{meeting_id}|{participant.id}|{(participant.email or '').lower()}|{event_type}|{digest}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:40]


def participants_of(session: Session, meeting_id: str) -> list[MeetingParticipant]:
    return list(
        session.scalars(
            select(MeetingParticipant)
            .where(MeetingParticipant.meeting_id == meeting_id)
            .order_by(MeetingParticipant.created_at, MeetingParticipant.full_name)
        )
    )


def _existing_log(session: Session, key: str) -> NotificationLog | None:
    return session.scalar(select(NotificationLog).where(NotificationLog.idempotency_key == key))


def build_preview(session: Session, meeting: Meeting, event_type: str, today: date | None = None) -> list[dict]:
    if event_type not in EVENT_TYPES:
        raise DomainError(422, f"unknown event_type; expected one of: {', '.join(EVENT_TYPES)}")
    today = today or date.today()
    actions = list(session.scalars(select(Action).where(Action.meeting_id == meeting.id)))
    previews = []
    for participant in participants_of(session, meeting.id):
        mine = [a for a in actions if a.assignee.strip().lower() == participant.full_name.strip().lower()]
        tasks = [_task_dict(a, today) for a in _tasks_for(event_type, mine, today)]
        if not tasks:
            continue
        subject, body = _render(meeting, participant.full_name, event_type, tasks)
        key = _idempotency_key(meeting.id, participant, event_type, tasks)
        log = _existing_log(session, key)
        problems = []
        if not participant.email:
            problems.append("adresse e-mail manquante")
        elif not valid_email(participant.email):
            problems.append("adresse e-mail invalide")
        elif settings.notifications_mode == "real_email" and participant.email.lower() not in settings.notify_allowed_recipients:
            problems.append("destinataire hors liste blanche (NOTIFY_ALLOWED_RECIPIENTS)")
        already = log is not None and log.status in {"sent", "simulated"}
        previews.append(
            {
                "participant_id": participant.id,
                "name": participant.full_name,
                "email": participant.email,
                "event_type": event_type,
                "subject": subject,
                "body_text": body,
                "tasks": tasks,
                "idempotency_key": key,
                "problems": problems,
                "already_sent": already,
                "will_send": not problems and not already,
                "mode": settings.notifications_mode,
            }
        )
    return previews


# ------------------------------------------------------------------ envoi


def _redact(text: str) -> str:
    token = settings.n8n_webhook_token
    if token:
        text = text.replace(token, "[REDACTED]")
    return text[:1000]


def _deliver(payload: dict) -> tuple[int, str, int]:
    """POST avec relances + backoff exponentiel ; retourne (code, corps, tentatives)."""
    url = settings.n8n_notify_webhook_url
    if not url:
        raise NotifyError("N8N_NOTIFY_WEBHOOK_URL non configuré", retryable=False)
    headers = {"Content-Type": "application/json"}
    if settings.n8n_webhook_token:
        headers[settings.n8n_webhook_header_name] = settings.n8n_webhook_token
    last_error = "unknown error"
    for attempt in range(1, settings.notify_max_attempts + 1):
        try:
            status, text = _transport.post(url, payload, headers, settings.notify_timeout_seconds)
            if settings.serverless:
                if status != 200:
                    raise NotifyError(f"n8n HTTP {status}", retryable=False)
                ack = json.loads(text)
                if not (isinstance(ack, dict) and ack.get("ok") is True
                        and ack.get("simulated") is True and ack.get("email_sent") is False
                        and ack.get("idempotency_key") == payload["idempotency_key"]):
                    raise NotifyError("Simulation non confirmée", retryable=False)
                # Never persist webhook request headers or arbitrary provider output.
                return status, json.dumps({"ok": True, "simulated": True, "email_sent": False}), attempt
            if 200 <= status < 300:
                return status, text, attempt
            retryable = status in {408, 429} or status >= 500
            last_error = f"HTTP {status}: {text[:300]}"
            if not retryable:
                raise NotifyError(last_error, retryable=False)
        except NotifyError:
            raise
        except Exception as exc:  # noqa: BLE001 - réseau, timeout…
            last_error = type(exc).__name__ if settings.serverless else str(exc)
        if attempt < settings.notify_max_attempts:
            time.sleep(settings.notify_backoff_seconds * (2 ** (attempt - 1)))
    raise NotifyError(f"échec après {settings.notify_max_attempts} tentatives: {last_error}")


def send(
    session: Session,
    meeting: Meeting,
    *,
    event_type: str,
    participant_ids: list[str] | None,
    confirm: bool,
    today: date | None = None,
) -> list[dict]:
    if not confirm:
        raise DomainError(422, "explicit confirmation required (confirm must be true)")
    previews = build_preview(session, meeting, event_type, today)
    if participant_ids is not None:
        wanted = set(participant_ids)
        previews = [p for p in previews if p["participant_id"] in wanted]
    if not previews:
        raise DomainError(409, "no notification to send for this event (no matching tasks)")

    results = []
    for preview in previews:
        results.append(_send_one(session, meeting, preview))
    return results


def _send_one(session: Session, meeting: Meeting, preview: dict) -> dict:
    mode = settings.notifications_mode
    key = preview["idempotency_key"]
    log = _existing_log(session, key)

    if log is not None and log.status in {"sent", "simulated"}:
        return _result(log, duplicate=True)
    if log is not None and log.status == "pending":
        return _result(log, in_progress=True)

    if log is None:
        log = NotificationLog(
            id=new_id(),
            meeting_id=meeting.id,
            participant_id=preview["participant_id"],
            recipient_name=preview["name"],
            recipient_email=preview["email"] or "",
            event_type=preview["event_type"],
            idempotency_key=key,
            status="pending",
            mode=mode,
            task_count=len(preview["tasks"]),
            subject=preview["subject"],
            created_at=utcnow(),
        )
        session.add(log)
        try:
            session.commit()  # la contrainte d'unicité sérialise les doubles clics
        except IntegrityError:
            session.rollback()
            existing = _existing_log(session, key)
            return _result(existing, in_progress=True) if existing else {"status": "pending"}
    else:  # échec/ignoré antérieur : nouvelle tentative autorisée
        log.status, log.mode, log.error = "pending", mode, None
        session.commit()

    if preview["problems"]:
        log.status = "skipped"
        log.error = "; ".join(preview["problems"])
        session.commit()
        return _result(log)

    payload = {
        "event_id": new_id(),
        "idempotency_key": key,
        "event_type": preview["event_type"],
        "mode": mode,
        "simulation_only": mode != "real_email",
        "meeting_id": meeting.id,
        "meeting_title": meeting.title,
        "recipient": {"name": preview["name"], "email": preview["email"]},
        "subject": preview["subject"],
        "body_text": preview["body_text"],
        "tasks": preview["tasks"],
        "tasks_url": f"{settings.app_base_url}/actions",
    }

    if mode != "real_email" and not settings.n8n_notify_webhook_url:
        log.status = "simulated"
        log.attempts = 0
        log.provider_response = "simulation locale : aucun webhook n8n configuré, aucun e-mail envoyé"
        log.sent_at = utcnow()
        session.commit()
        return _result(log)

    if settings.serverless:
        session.info["reserve_notification"]()
    try:
        status, text, attempts = _deliver(payload)
        log.attempts = attempts
        log.provider_response = _redact(text)
        try:
            body = json.loads(text)
        except ValueError:
            body = {}
        really_sent = mode == "real_email" and body.get("email_sent") is True
        log.status = "sent" if really_sent else "simulated"
        if mode == "real_email" and not really_sent:
            log.error = "n8n n'a pas confirmé l'envoi (email_sent != true) : traité comme simulé"
        log.sent_at = utcnow()
    except NotifyError as exc:
        log.attempts = settings.notify_max_attempts if exc.retryable else max(log.attempts, 1)
        log.status = "failed"
        log.error = _redact(str(exc))
        logger.warning("notification failed: %s", log.error)
    session.commit()
    return _result(log)


def _result(log: NotificationLog, duplicate: bool = False, in_progress: bool = False) -> dict:
    view = log_view(log)
    view["duplicate"] = duplicate
    view["in_progress"] = in_progress
    return view


def log_view(log: NotificationLog) -> dict:
    from .live import iso

    return {
        "id": log.id,
        "participant_id": log.participant_id,
        "recipient_name": log.recipient_name,
        "recipient_email": log.recipient_email,
        "event_type": log.event_type,
        "status": log.status,
        "mode": log.mode,
        "attempts": log.attempts,
        "task_count": log.task_count,
        "subject": log.subject,
        "provider_response": log.provider_response,
        "error": log.error,
        "created_at": iso(log.created_at),
        "sent_at": iso(log.sent_at),
    }
