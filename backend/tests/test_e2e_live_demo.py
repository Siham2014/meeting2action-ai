"""Bout en bout : réunion live à 3 participants (Sara, Youssef, Fatima).

Parcours complet via l'API HTTP réelle de l'application (base temporaire,
STT et n8n simulés) : transcription, détection, questions de l'agent,
revue humaine, attribution, notifications de test.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pytest

from app import notifications, stt
from app.config import settings
from app.database import SessionLocal
from app.live_models import LiveSession
from app.models import Action, utcnow

from helpers import approve, set_status
from live_helpers import FakeStt, analyze, live_url, say, start_live, state, wav_bytes

SCRIPT = json.loads((Path(__file__).resolve().parents[1] / "demo" / "live_meeting_script.json").read_text(encoding="utf-8"))
N8N_URL = "https://n8n.example.test/webhook/m2a-meeting-notify"


@pytest.fixture()
def fake_n8n(monkeypatch):
    fake = notifications.FakeNotifyTransport()
    notifications.set_transport(fake)
    monkeypatch.setattr(settings, "n8n_notify_webhook_url", N8N_URL)
    monkeypatch.setattr(settings, "n8n_webhook_token", "demo-token")
    monkeypatch.setattr(settings, "notify_backoff_seconds", 0.0)
    yield fake
    notifications.set_transport(None)
    stt.set_provider(None)


def _age_question_clock(meeting_id):
    with SessionLocal() as session:
        live = session.query(LiveSession).filter_by(meeting_id=meeting_id).one()
        live.last_question_at = utcnow() - timedelta(hours=1)
        session.commit()


def _answer(client, meeting_id, question, text, by):
    response = client.post(live_url(meeting_id, f"/questions/{question['id']}/answer"),
                           json={"text": text, "answered_by": by})
    assert response.status_code == 200, response.text
    return response.json()


def test_three_person_live_meeting_end_to_end(client, fake_n8n):
    # 1. Réunion + équipe (e-mails de test réservés « .invalid »).
    meeting = client.post("/api/meetings", json={
        "title": SCRIPT["title"], "transcript": "",
        "participants": [p["name"] for p in SCRIPT["participants"]]}).json()
    meeting_id = meeting["id"]
    roster = {p["full_name"]: p for p in client.get(f"/api/meetings/{meeting_id}/participants").json()["items"]}
    for person in SCRIPT["participants"]:
        patched = client.patch(f"/api/meetings/{meeting_id}/participants/{roster[person['name']]['id']}",
                               json={"email": person["email"], "role": person["role"], "attendance": "present"})
        assert patched.status_code == 200

    # 2. Pas de consentement → pas de session.
    assert client.post(live_url(meeting_id, "/start"), json={"mic_consent": False}).status_code == 422
    start_live(client, meeting_id)

    # 3. Première phrase par la voie audio (STT simulé), les autres en saisie.
    stt.set_provider(FakeStt([SCRIPT["lines"][0]["text"]]))
    audio = client.post(live_url(meeting_id, "/audio?client_id=demo-1"), content=wav_bytes(),
                        headers={"Content-Type": "application/octet-stream"})
    assert audio.json()["segments"][0]["speaker"] is None  # aucun locuteur inventé
    first = audio.json()["segments"][0]
    client.patch(live_url(meeting_id, f"/segments/{first['id']}"), json={"speaker": "Sara"})
    for line in SCRIPT["lines"][1:]:
        say(client, meeting_id, line["text"], line["speaker"])

    # 4. Détection : propositions NON confirmées, aucune tâche créée.
    first_pass = analyze(client, meeting_id)
    snapshot = state(client, meeting_id)
    titles = {p["assignee"]: p for p in snapshot["proposals"] if p["assignee"]}
    assert titles["Sara"]["due_date"] == "2026-12-20" and "1re personne" in titles["Sara"]["uncertainty"]
    assert titles["Youssef"]["due_date"] is None
    assert all(p["unconfirmed"] for p in snapshot["proposals"])
    assert {i["kind"] for i in snapshot["insights"]} == {"decision", "blocker"}
    with SessionLocal() as session:
        assert session.query(Action).count() == 0

    # 5. L'agent pose des questions (une à la fois), les réponses restent à approuver.
    question = first_pass["question"]
    assert question["kind"] == "assignee"
    for expected in SCRIPT["agent_answers"]:
        assert question["kind"] == expected["kind"]
        _answer(client, meeting_id, question, expected["answer"], expected["answered_by"])
        assert analyze(client, meeting_id)["question"] is None  # pas de rafale
        _age_question_clock(meeting_id)
        question = analyze(client, meeting_id)["question"]
    snapshot = state(client, meeting_id)
    by_text = {p["assignee"]: p for p in snapshot["proposals"]}
    assert by_text["Fatima"]["status"] == "PROPOSED" and by_text["Youssef"]["due_date"] == "2026-12-22"

    # 6. Revue humaine : approbation explicite de chaque proposition.
    for proposal in snapshot["proposals"]:
        response = approve(client, proposal["id"], reviewer="Organisateur", assignee=proposal["assignee"],
                           due_date=proposal["due_date"])
        assert response.status_code == 200, response.text
    stopped = client.post(live_url(meeting_id, "/stop")).json()
    assert stopped["session"]["status"] == "stopped"

    # 7. Revue finale groupée par responsable.
    review = client.get(f"/api/meetings/{meeting_id}/review").json()
    assert [g["assignee"] for g in review["groups"]] == ["Fatima", "Sara", "Youssef"]
    assert all(g["email_ready"] for g in review["groups"]) and review["pending_proposals"] == 0

    # 8. Aperçu puis envoi confirmé (simulation par défaut) : 1 message par personne.
    preview = client.get(f"/api/meetings/{meeting_id}/notifications/preview").json()["items"]
    assert len(preview) == 3 and all(i["will_send"] for i in preview)
    assert fake_n8n.calls == []  # un aperçu n'envoie rien
    sent = client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True}).json()
    assert {r["status"] for r in sent["results"]} == {"simulated"}
    assert sorted(c["recipient"]["email"] for c in fake_n8n.calls) == sorted(p["email"] for p in SCRIPT["participants"])
    assert all(c["simulation_only"] for c in fake_n8n.calls)
    assert all(c["recipient"]["name"] in c["body_text"] for c in fake_n8n.calls)

    # 9. Aucun doublon au second clic ; une mise à jour légitime repart.
    client.post(f"/api/meetings/{meeting_id}/notifications/send", json={"confirm": True})
    assert len(fake_n8n.calls) == 3
    sara_action = next(g for g in review["groups"] if g["assignee"] == "Sara")["tasks"][0]["id"]
    set_status(client, sara_action, "IN_PROGRESS", actor="Sara")
    sara_id = next(p["participant_id"] for p in client.get(
        f"/api/meetings/{meeting_id}/notifications/preview?event_type=action.updated").json()["items"] if p["name"] == "Sara")
    client.post(f"/api/meetings/{meeting_id}/notifications/send",
                json={"confirm": True, "event_type": "action.updated", "participant_ids": [sara_id]})
    assert len(fake_n8n.calls) == 4  # seule Sara (destinataire choisi) reçoit la mise à jour
    history = client.get(f"/api/meetings/{meeting_id}/notifications").json()["items"]
    assert len(history) == 4 and all(h["status"] == "simulated" for h in history)
    assert "demo-token" not in json.dumps(history)
