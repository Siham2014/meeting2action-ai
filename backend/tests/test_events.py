"""Émission facultative des événements n8n (désactivée par défaut)."""

from __future__ import annotations

import re

from app import config, events
from app.config import settings

from helpers import (
    action_state,
    approve,
    create_meeting,
    extract_proposals,
    new_action,
    review,
    set_status,
    submit,
)

CONTRACT_PAYLOAD_KEYS = {
    "event_id",
    "event_type",
    "occurred_at",
    "meeting_id",
    "action_id",
    "title",
    "assignee",
    "due_date",
}
OCCURRED_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
N8N_TEST_TOKEN = "test-only-n8n-token"


class InlineHttpTransport(events.HttpTransport):
    """Transport HTTP réel avec exécution synchrone pour tests simulés."""

    inline = True


def test_n8n_token_configuration_defaults_and_overrides(monkeypatch):
    monkeypatch.setattr(config, "_load_dotenv", lambda path: None)
    monkeypatch.delenv("N8N_WEBHOOK_TOKEN", raising=False)
    monkeypatch.delenv("N8N_WEBHOOK_HEADER_NAME", raising=False)

    defaults = config.Settings()
    assert defaults.n8n_webhook_token == ""
    assert defaults.n8n_webhook_header_name == "X-M2A-Webhook-Token"

    monkeypatch.setenv("N8N_WEBHOOK_TOKEN", N8N_TEST_TOKEN)
    monkeypatch.setenv("N8N_WEBHOOK_HEADER_NAME", "X-Test-Webhook-Token")
    configured = config.Settings()
    assert configured.n8n_webhook_token == N8N_TEST_TOKEN
    assert configured.n8n_webhook_header_name == "X-Test-Webhook-Token"


def test_http_transport_sends_header_only_with_configured_token(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

    def fake_post(url, *, json, headers, timeout):
        captured.update(url=url, payload=json, headers=headers, timeout=timeout)
        return FakeResponse()

    monkeypatch.setattr(events.httpx, "post", fake_post)
    monkeypatch.setattr(events, "_transport", InlineHttpTransport())
    monkeypatch.setattr(
        settings, "n8n_webhook_url", "https://n8n.example.test/webhook/test"
    )
    monkeypatch.setattr(settings, "n8n_webhook_token", N8N_TEST_TOKEN)
    monkeypatch.setattr(
        settings, "n8n_webhook_header_name", "X-M2A-Webhook-Token"
    )

    events.emit_event({"event_type": "action.created"})

    assert captured["url"] == settings.n8n_webhook_url
    assert captured["headers"] == {
        "X-M2A-Webhook-Token": N8N_TEST_TOKEN,
    }


def test_http_transport_omits_auth_header_without_token(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

    def fake_post(url, *, json, headers, timeout):
        captured["headers"] = headers
        return FakeResponse()

    monkeypatch.setattr(events.httpx, "post", fake_post)
    monkeypatch.setattr(events, "_transport", InlineHttpTransport())
    monkeypatch.setattr(
        settings, "n8n_webhook_url", "https://n8n.example.test/webhook/test"
    )
    monkeypatch.setattr(settings, "n8n_webhook_token", "")

    events.emit_event({"event_type": "action.created"})

    assert captured["headers"] is None


def test_n8n_http_error_does_not_expose_token_or_escape(caplog, monkeypatch):
    def fake_post(url, *, json, headers, timeout):
        raise RuntimeError(f"simulated failure containing {N8N_TEST_TOKEN}")

    monkeypatch.setattr(events.httpx, "post", fake_post)
    monkeypatch.setattr(events, "_transport", InlineHttpTransport())
    monkeypatch.setattr(
        settings, "n8n_webhook_url", "https://n8n.example.test/webhook/test"
    )
    monkeypatch.setattr(settings, "n8n_webhook_token", N8N_TEST_TOKEN)

    events.emit_event({"event_type": "action.created"})

    assert N8N_TEST_TOKEN not in caplog.text
    assert "[REDACTED]" in caplog.text


def test_n8n_http_status_error_403_does_not_escape_or_leak_token(caplog, monkeypatch):
    def fake_post(url, *, json, headers, timeout):
        req = events.httpx.Request("POST", url, headers=headers)
        return events.httpx.Response(403, request=req, text="Forbidden")

    monkeypatch.setattr(events.httpx, "post", fake_post)
    monkeypatch.setattr(events, "_transport", InlineHttpTransport())
    monkeypatch.setattr(
        settings, "n8n_webhook_url", "https://n8n.example.test/webhook/test"
    )
    monkeypatch.setattr(settings, "n8n_webhook_token", N8N_TEST_TOKEN)

    events.emit_event({"event_type": "action.created"})

    assert "403" in caplog.text
    assert N8N_TEST_TOKEN not in caplog.text


def test_empty_webhook_url_still_sends_nothing_with_token(monkeypatch):
    calls = []

    def fake_post(url, *, json, headers, timeout):
        calls.append(url)

    monkeypatch.setattr(events.httpx, "post", fake_post)
    monkeypatch.setattr(events, "_transport", InlineHttpTransport())
    monkeypatch.setattr(settings, "n8n_webhook_url", None)
    monkeypatch.setattr(settings, "n8n_webhook_token", N8N_TEST_TOKEN)

    events.emit_event({"event_type": "action.created"})

    assert calls == []


def test_no_emission_when_webhook_url_is_unset(client, fake_transport):
    """Défaut : aucun appel réseau, la démo ne dépend pas de n8n."""
    meeting = create_meeting(client).json()
    proposals = extract_proposals(client, meeting["id"])
    action = approve(client, proposals[0]["id"]).json()
    set_status(client, action["id"], "IN_PROGRESS")
    submit(client, action["id"])
    review(client, action["id"], "approve")
    assert fake_transport.payloads == []
    assert fake_transport.urls == []


def test_action_created_payload_matches_contract(client, n8n_enabled):
    meeting = create_meeting(client).json()
    proposals = extract_proposals(client, meeting["id"])
    action = approve(client, proposals[0]["id"]).json()

    assert len(n8n_enabled.payloads) == 1
    payload = n8n_enabled.payloads[0]
    assert set(payload) == CONTRACT_PAYLOAD_KEYS
    assert payload["event_type"] == "action.created"
    assert payload["meeting_id"] == meeting["id"]
    assert payload["action_id"] == action["id"]
    assert payload["title"] == proposals[0]["text"]
    assert payload["assignee"] == "Sara"
    assert payload["due_date"] == "2026-12-09"
    assert OCCURRED_AT_RE.match(payload["occurred_at"]), payload["occurred_at"]
    assert payload["event_id"]
    assert n8n_enabled.urls == ["https://n8n.example.test/webhook/meeting2action"]


def test_event_types_follow_contract(client, n8n_enabled):
    action = new_action(client).json()
    set_status(client, action["id"], "IN_PROGRESS")
    submit(client, action["id"])
    review(client, action["id"], "approve", comment="Conforme")

    emitted = [payload["event_type"] for payload in n8n_enabled.payloads]
    assert emitted == ["action.created", "action.submitted", "action.approved"]
    assert set(emitted) <= {
        "action.created",
        "action.submitted",
        "action.approved",
        "action.blocked",
    }


def test_blocked_action_emits_blocked_event(client, n8n_enabled):
    action = new_action(client).json()  # émet déjà action.created
    set_status(client, action["id"], "BLOCKED", comment="En attente")
    emitted = [payload["event_type"] for payload in n8n_enabled.payloads]
    assert emitted[-1] == "action.blocked"


def test_plain_status_change_emits_nothing(client, n8n_enabled):
    action = new_action(client).json()
    set_status(client, action["id"], "IN_PROGRESS")
    emitted = [payload["event_type"] for payload in n8n_enabled.payloads]
    assert emitted == ["action.created"]  # aucun événement pour un simple démarrage


def test_disallowed_event_type_is_not_sent(n8n_enabled):
    events.emit_event(
        {
            "event_id": "x",
            "event_type": "action.reopened",
            "occurred_at": "2026-12-05T10:00:00Z",
            "meeting_id": "m",
            "action_id": "a",
            "title": "t",
            "assignee": "Sara",
            "due_date": None,
        }
    )
    assert n8n_enabled.payloads == []


def test_transport_failure_never_blocks_the_api(client, fake_transport):
    previous = settings.n8n_webhook_url
    settings.n8n_webhook_url = "https://n8n.example.test/webhook/meeting2action"
    fake_transport.fail = True
    try:
        meeting = create_meeting(client).json()
        proposals = extract_proposals(client, meeting["id"])
        action = approve(client, proposals[0]["id"]).json()
        assert set_status(client, action["id"], "IN_PROGRESS").status_code == 200
        assert submit(client, action["id"]).status_code == 200
        assert review(client, action["id"], "approve").status_code == 200
        assert action_state(client, action)["status"] == "APPROVED"
    finally:
        settings.n8n_webhook_url = previous
