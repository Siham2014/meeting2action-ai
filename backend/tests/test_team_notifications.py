"""Participants, revue finale, notifications n8n (simulation, réel, idempotence)."""

from __future__ import annotations

import json

import pytest

from app import notifications
from app.config import settings

from helpers import create_meeting, extract_proposals, set_status, submit

N8N_URL = "https://n8n.example.test/webhook/m2a-meeting-notify"


@pytest.fixture()
def transport(monkeypatch):
    fake = notifications.FakeNotifyTransport()
    notifications.set_transport(fake)
    monkeypatch.setattr(settings, "notify_backoff_seconds", 0.0)
    yield fake
    notifications.set_transport(None)


def _meeting(client):
    response = create_meeting(client, participants=["Sara", "Youssef", "Fatima"])
    return response.json()["id"]


def _add(client, meeting_id, name, email=None, **extra):
    return client.post(
        f"/api/meetings/{meeting_id}/participants",
        json={"full_name": name, "email": email, **extra},
    )


def _team_with_actions(client):
    """3 participants, e-mails de test, 3 actions approuvées."""
    meeting_id = _meeting(client)
    for name, email in (("Sara", "sara@test.invalid"), ("Youssef", "youssef@test.invalid"), ("Fatima", None)):
        participants = client.get(f"/api/meetings/{meeting_id}/participants").json()["items"]
        pid = next(p["id"] for p in participants if p["full_name"] == name)
        client.patch(f"/api/meetings/{meeting_id}/participants/{pid}", json={"email": email, "attendance": "present"})
    proposals = extract_proposals(client, meeting_id)
    return meeting_id, proposals


def _approved_actions(client, meeting_id):
    """Crée des actions via propositions saisies à la main (indépendant du moteur)."""
    from app.database import SessionLocal
    from app.models import Action, new_id, utcnow
    from datetime import date

    ids = []
    with SessionLocal() as session:
        for assignee, title, due in (
            ("Sara", "Préparer le rapport", date(2026, 12, 20)),
            ("Youssef", "Vérifier le tableau de bord", date(2026, 12, 22)),
            ("Fatima", "Valider les résultats", None),
        ):
            action = Action(id=new_id(), meeting_id=meeting_id, title=title, assignee=assignee,
                            due_date=due, status="TODO", created_at=utcnow(), updated_at=utcnow())
            session.add(action)
            ids.append(action.id)
        session.commit()
    return ids


# ------------------------------------------------------------ participants


def test_participants_are_seeded_from_existing_meeting(client):
    meeting_id = _meeting(client)
    items = client.get(f"/api/meetings/{meeting_id}/participants").json()["items"]
    assert [p["full_name"] for p in items] == ["Sara", "Youssef", "Fatima"]
    assert all(p["email"] is None and p["attendance"] == "unknown" for p in items)


def test_email_validation_and_duplicates(client):
    meeting_id = _meeting(client)
    assert _add(client, meeting_id, "Amine", "pas-un-email").status_code == 422
    assert _add(client, meeting_id, "Amine", "amine@test.invalid", role="PM", attendance="present").status_code == 200
    assert _add(client, meeting_id, "amine", "autre@test.invalid").status_code == 409
    detail = client.get(f"/api/meetings/{meeting_id}").json()
    assert "Amine" in detail["participants"]
    pid = next(p["id"] for p in client.get(f"/api/meetings/{meeting_id}/participants").json()["items"] if p["full_name"] == "Amine")
    bad = client.patch(f"/api/meetings/{meeting_id}/participants/{pid}", json={"email": "a@b"})
    assert bad.status_code == 422
    cleared = client.patch(f"/api/meetings/{meeting_id}/participants/{pid}", json={"email": ""})
    assert cleared.json()["email"] is None


def test_rename_propagates_and_delete_is_blocked_with_tasks(client):
    meeting_id = _meeting(client)
    _approved_actions(client, meeting_id)
    items = client.get(f"/api/meetings/{meeting_id}/participants").json()["items"]
    sara = next(p for p in items if p["full_name"] == "Sara")
    assert client.delete(f"/api/meetings/{meeting_id}/participants/{sara['id']}").status_code == 409
    renamed = client.patch(f"/api/meetings/{meeting_id}/participants/{sara['id']}", json={"full_name": "Sara B."})
    assert renamed.json()["full_name"] == "Sara B."
    actions = client.get(f"/api/meetings/{meeting_id}/actions").json()["items"]
    assert "Sara B." in {a["assignee"] for a in actions}
    amine = _add(client, meeting_id, "Amine").json()
    assert client.delete(f"/api/meetings/{meeting_id}/participants/{amine['id']}").status_code == 200
    assert client.delete(f"/api/meetings/{meeting_id}/participants/{amine['id']}").status_code == 404


def test_final_review_groups_tasks_by_assignee(client):
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    review = client.get(f"/api/meetings/{meeting_id}/review").json()
    groups = {g["assignee"]: g for g in review["groups"]}
    assert set(groups) == {"Fatima", "Sara", "Youssef"}
    assert groups["Sara"]["email_ready"] is True and groups["Fatima"]["email_ready"] is False
    assert groups["Youssef"]["tasks"][0]["due_date"] == "2026-12-22"
    assert review["task_count"] == 3


# ----------------------------------------------------------- notifications


def test_preview_flags_problems_and_never_sends(client, transport):
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    preview = client.get(f"/api/meetings/{meeting_id}/notifications/preview").json()
    items = {i["name"]: i for i in preview["items"]}
    assert items["Sara"]["will_send"] is True and "Préparer le rapport" in items["Sara"]["body_text"]
    assert items["Sara"]["subject"].startswith("Vos tâches")
    assert items["Fatima"]["will_send"] is False and "adresse e-mail manquante" in items["Fatima"]["problems"]
    assert transport.calls == []
    assert client.get(f"/api/meetings/{meeting_id}/notifications/preview?event_type=nope").status_code == 422


def test_send_requires_explicit_confirmation(client, transport):
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    response = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": False})
    assert response.status_code == 422
    assert client.get(f"/api/meetings/{meeting_id}/notifications").json()["items"] == []


def test_default_mode_is_simulation_and_sends_nothing_without_webhook(client, transport):
    assert settings.notifications_mode == "simulation_only"
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    result = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()
    by_name = {r["recipient_name"]: r for r in result["results"]}
    assert by_name["Sara"]["status"] == "simulated" and by_name["Youssef"]["status"] == "simulated"
    assert by_name["Fatima"]["status"] == "skipped"
    assert transport.calls == []


def test_simulation_with_webhook_posts_mode_and_token_header(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    monkeypatch.setattr(settings, "n8n_webhook_token", "s3cret-token")
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    result = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()
    assert {c["recipient"]["email"] for c in transport.calls} == {"sara@test.invalid", "youssef@test.invalid"}
    assert all(c["mode"] == "simulation_only" and c["simulation_only"] is True for c in transport.calls)
    assert all(h["X-M2A-Webhook-Token"] == "s3cret-token" for h in transport.headers)
    assert "s3cret-token" not in json.dumps(result)  # jamais renvoyé au navigateur
    assert "s3cret-token" not in json.dumps(client.get(f"/api/meetings/{meeting_id}/notifications").json())
    assert "s3cret-token" not in json.dumps(client.get("/api/notifications/config").json())


def test_repeated_send_is_idempotent_until_tasks_change(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    meeting_id, _ = _team_with_actions(client)
    ids = _approved_actions(client, meeting_id)
    first = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()
    assert len(transport.calls) == 2
    second = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()
    assert len(transport.calls) == 2  # aucun doublon
    assert all(r["duplicate"] for r in second["results"] if r["status"] == "simulated")
    # Une tâche modifiée → nouveau message légitime.
    set_status(client, ids[0], "IN_PROGRESS", actor="Sara")
    third = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()
    assert len(transport.calls) == 3
    assert {r["recipient_name"] for r in third["results"] if not r["duplicate"] and r["status"] == "simulated"} == {"Sara"}
    assert first["results"][0]["status"] == "simulated"
    history = client.get(f"/api/meetings/{meeting_id}/notifications").json()["items"]
    assert len([h for h in history if h["status"] == "simulated"]) == 3


def test_retry_with_backoff_then_success(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    transport.script = [(500, "boom"), RuntimeError("timeout"), (200, '{"ok":true,"email_sent":false}')]
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    sara = next(p for p in client.get(f"/api/meetings/{meeting_id}/notifications/preview").json()["items"] if p["name"] == "Sara")
    result = client.post(
        f"/api/meetings/{meeting_id}/notifications/send",
        json={"confirm": True, "participant_ids": [sara["participant_id"]]},
    ).json()["results"][0]
    assert result["status"] == "simulated" and result["attempts"] == 3


def test_permanent_failure_is_logged_and_can_be_retried(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    monkeypatch.setattr(settings, "n8n_webhook_token", "tok-123")
    transport.script = [(401, "bad tok-123")]
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    sara_id = next(p["participant_id"] for p in client.get(f"/api/meetings/{meeting_id}/notifications/preview").json()["items"] if p["name"] == "Sara")
    body = {"confirm": True, "participant_ids": [sara_id]}
    failed = client.post(f"/api/meetings/{meeting_id}/notifications/send", json=body).json()["results"][0]
    assert failed["status"] == "failed" and "401" in failed["error"] and "tok-123" not in failed["error"]
    assert len(transport.calls) == 1  # 4xx : pas de relance automatique
    retried = client.post(f"/api/meetings/{meeting_id}/notifications/send", json=body).json()["results"][0]
    assert retried["status"] == "simulated" and retried["id"] == failed["id"]


def test_all_attempts_exhausted_marks_failed(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    transport.script = [(503, "x"), (503, "x"), (503, "x")]
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    sara_id = next(p["participant_id"] for p in client.get(f"/api/meetings/{meeting_id}/notifications/preview").json()["items"] if p["name"] == "Sara")
    result = client.post(f"/api/meetings/{meeting_id}/notifications/send",
                         json={"confirm": True, "participant_ids": [sara_id]}).json()["results"][0]
    assert result["status"] == "failed" and result["attempts"] == 3 and len(transport.calls) == 3


def test_real_email_requires_allowlist(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "notifications_mode", "real_email")
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    monkeypatch.setattr(settings, "notify_allowed_recipients", ["sara@test.invalid"])
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    results = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()["results"]
    by_name = {r["recipient_name"]: r for r in results}
    assert by_name["Sara"]["status"] == "sent"
    assert by_name["Youssef"]["status"] == "skipped" and "liste blanche" in by_name["Youssef"]["error"]
    assert [c["recipient"]["email"] for c in transport.calls] == ["sara@test.invalid"]
    assert transport.calls[0]["mode"] == "real_email" and transport.calls[0]["simulation_only"] is False


def test_real_email_without_allowlist_sends_nothing(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "notifications_mode", "real_email")
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    monkeypatch.setattr(settings, "notify_allowed_recipients", [])
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    results = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()["results"]
    assert all(r["status"] == "skipped" for r in results)
    assert transport.calls == []


def test_real_email_not_confirmed_by_n8n_is_not_reported_as_sent(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "notifications_mode", "real_email")
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    monkeypatch.setattr(settings, "notify_allowed_recipients", ["sara@test.invalid"])
    transport.script = [(200, '{"ok":true,"email_sent":false,"simulated":true}')]
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    results = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()["results"]
    sara = next(r for r in results if r["recipient_name"] == "Sara")
    assert sara["status"] == "simulated" and "n'a pas confirmé" in sara["error"]


def test_real_email_without_webhook_fails_cleanly(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "notifications_mode", "real_email")
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", None)
    monkeypatch.setattr(settings, "notify_allowed_recipients", ["sara@test.invalid"])
    meeting_id, _ = _team_with_actions(client)
    _approved_actions(client, meeting_id)
    results = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()["results"]
    sara = next(r for r in results if r["recipient_name"] == "Sara")
    assert sara["status"] == "failed" and "N8N_NOTIFY_WEBHOOK_URL" in sara["error"]


def test_event_specific_selection_and_reminders(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    meeting_id, _ = _team_with_actions(client)
    ids = _approved_actions(client, meeting_id)
    set_status(client, ids[0], "BLOCKED", actor="Sara", comment="accès manquant")
    blocked = client.get(f"/api/meetings/{meeting_id}/notifications/preview?event_type=action.blocked").json()["items"]
    assert [i["name"] for i in blocked] == ["Sara"]
    approved = client.get(f"/api/meetings/{meeting_id}/notifications/preview?event_type=action.approved").json()["items"]
    assert approved == []
    nothing = client.post(f"/api/meetings/{meeting_id}/notifications/send",
                          json={"confirm": True, "event_type": "action.approved"})
    assert nothing.status_code == 409
    from datetime import date
    from app.database import SessionLocal
    from app.models import Meeting
    with SessionLocal() as session:
        meeting = session.get(Meeting, meeting_id)
        due = notifications.build_preview(session, meeting, "action.reminder", today=date(2026, 12, 20))
    assert {i["name"] for i in due} == {"Sara", "Youssef"}
    assert any(t["overdue"] for i in due for t in i["tasks"]) is False
    with SessionLocal() as session:
        late = notifications.build_preview(session, session.get(Meeting, meeting_id), "action.reminder", today=date(2026, 12, 30))
    assert any(t["overdue"] for i in late for t in i["tasks"])


def test_submitted_event_uses_real_status(client, transport, monkeypatch):
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    meeting_id, _ = _team_with_actions(client)
    ids = _approved_actions(client, meeting_id)
    set_status(client, ids[1], "IN_PROGRESS", actor="Youssef")
    assert submit(client, ids[1], actor="Youssef").status_code == 200
    items = client.get(f"/api/meetings/{meeting_id}/notifications/preview?event_type=action.submitted").json()["items"]
    assert [i["name"] for i in items] == ["Youssef"]
    assert items[0]["tasks"][0]["status"] == "IN_REVIEW"


def test_collaborator_cannot_send(client, transport):
    meeting_id, _ = _team_with_actions(client)
    response = client.post(f"/api/meetings/{meeting_id}/notifications/send",
                           json={"confirm": True}, headers={"X-Demo-Role": "collaborator"})
    assert response.status_code == 403
