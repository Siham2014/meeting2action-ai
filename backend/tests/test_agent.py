"""Agent de réunion : questions sobres, bornées, jamais d'approbation implicite."""

from __future__ import annotations

from datetime import timedelta

from app.database import SessionLocal
from app.live_models import AgentQuestion, LiveSession
from app.models import Action, utcnow

from live_helpers import analyze, live_url, make_meeting, say, start_live, state


def _answer(client, meeting_id, question_id, text, by="Sara"):
    response = client.post(
        live_url(meeting_id, f"/questions/{question_id}/answer"), json={"text": text, "answered_by": by}
    )
    assert response.status_code == 200, response.text
    return response.json()


def _age_last_question(meeting_id, seconds=3600):
    with SessionLocal() as session:
        live = session.query(LiveSession).filter_by(meeting_id=meeting_id).one()
        live.last_question_at = utcnow() - timedelta(seconds=seconds)
        session.commit()


def _setup_unassigned(client, **start_kwargs):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id, **start_kwargs)
    say(client, meeting_id, "Il faudra valider les résultats finaux.", "Fatima")
    return meeting_id


def test_asks_who_is_responsible_when_assignee_is_missing(client):
    meeting_id = _setup_unassigned(client)
    question = analyze(client, meeting_id)["question"]
    assert question["kind"] == "assignee" and question["status"] == "pending"
    assert question["text"].startswith("Qui est responsable de")


def test_only_one_pending_question_and_cooldown_between_questions(client):
    meeting_id = _setup_unassigned(client)
    say(client, meeting_id, "Youssef vérifie le tableau de bord avant vendredi.", "Sara")
    first = analyze(client, meeting_id)["question"]
    assert first is not None
    assert analyze(client, meeting_id)["question"] is None  # une seule en attente
    _answer(client, meeting_id, first["id"], "Fatima")
    # La réponse relance le délai : pas de nouvelle question immédiate.
    assert analyze(client, meeting_id)["question"] is None
    _age_last_question(meeting_id)
    follow_up = analyze(client, meeting_id)["question"]
    assert follow_up is not None and follow_up["kind"] == "deadline"


def test_answer_fills_assignee_but_never_approves(client):
    meeting_id = _setup_unassigned(client)
    question = analyze(client, meeting_id)["question"]
    answered = _answer(client, meeting_id, question["id"], "C'est Fatima qui s'en occupe")
    assert answered["resolved"] is True and "non confirmée" in answered["agent_reply"]
    proposal = state(client, meeting_id)["proposals"][0]
    assert proposal["assignee"] == "Fatima"
    assert proposal["status"] == "PROPOSED" and proposal["unconfirmed"] is True
    with SessionLocal() as session:
        assert session.query(Action).count() == 0


def test_ambiguous_or_unknown_answers_do_not_invent_data(client):
    meeting_id = _setup_unassigned(client)
    question = analyze(client, meeting_id)["question"]
    answered = _answer(client, meeting_id, question["id"], "Sara ou Youssef, on verra")
    assert answered["resolved"] is False
    assert state(client, meeting_id)["proposals"][0]["assignee"] is None
    assert "reste à définir" in answered["agent_reply"]


def test_deadline_answer_is_parsed(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Youssef vérifie le tableau de bord avant vendredi.", "Sara")
    question = analyze(client, meeting_id)["question"]
    assert question["kind"] == "deadline"
    bad = _answer(client, meeting_id, question["id"], "bientôt")
    assert bad["resolved"] is False
    assert state(client, meeting_id)["proposals"][0]["due_date"] is None
    _age_last_question(meeting_id)
    retry = analyze(client, meeting_id)["question"]
    assert retry["kind"] == "deadline"  # 2e et dernière tentative
    ok = _answer(client, meeting_id, retry["id"], "Pour le 22 décembre 2026")
    assert ok["resolved"] is True
    assert state(client, meeting_id)["proposals"][0]["due_date"] == "2026-12-22"


def test_confirmation_question_and_negative_answer(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Youssef envisage peut-être de revoir le tableau de bord pour le 22 décembre 2026.", "Sara")
    question = analyze(client, meeting_id)["question"]
    assert question["kind"] == "confirm"
    no = _answer(client, meeting_id, question["id"], "Non, pas sûr")
    assert no["resolved"] is False
    assert state(client, meeting_id)["proposals"][0]["confirmed_by"] is None
    _age_last_question(meeting_id)
    again = analyze(client, meeting_id)["question"]
    yes = _answer(client, meeting_id, again["id"], "Oui, confirmé", by="Youssef")
    assert yes["resolved"] is True
    proposal = state(client, meeting_id)["proposals"][0]
    assert proposal["confirmed_by"] == "Youssef" and proposal["status"] == "PROPOSED"


def test_no_infinite_question_loop(client):
    meeting_id = _setup_unassigned(client)
    asked = 0
    for _ in range(6):
        question = analyze(client, meeting_id)["question"]
        if question is None:
            _age_last_question(meeting_id)
            question = analyze(client, meeting_id)["question"]
        if question is None:
            break
        asked += 1
        _answer(client, meeting_id, question["id"], "je ne sais pas")
        _age_last_question(meeting_id)
    assert asked == 2  # max 2 questions par (proposition, type)
    with SessionLocal() as session:
        assert session.query(AgentQuestion).count() == 2


def test_frequency_caps_total_questions(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id, agent_frequency="low")  # plafond 4
    for topic in ("valider le budget", "rédiger la documentation", "tester le module",
                  "livrer la maquette", "préparer la démonstration", "relire le contrat"):
        say(client, meeting_id, f"Il faudra {topic}.", "Fatima")
    total = 0
    for _ in range(10):
        _age_last_question(meeting_id)
        question = analyze(client, meeting_id)["question"]
        if question is None:
            continue
        total += 1
        _answer(client, meeting_id, question["id"], "inconnu")
    assert total == 4


def test_muted_agent_asks_nothing_and_can_be_unmuted(client):
    meeting_id = _setup_unassigned(client)
    muted = client.patch(live_url(meeting_id, "/settings"), json={"agent_enabled": False})
    assert muted.json()["agent_enabled"] is False
    assert analyze(client, meeting_id)["question"] is None
    client.patch(live_url(meeting_id, "/settings"), json={"agent_enabled": True, "agent_mode": "voice"})
    question = analyze(client, meeting_id)["question"]
    assert question is not None
    assert state(client, meeting_id)["session"]["agent_mode"] == "voice"


def test_dismiss_and_double_answer(client):
    meeting_id = _setup_unassigned(client)
    question = analyze(client, meeting_id)["question"]
    assert client.post(live_url(meeting_id, f"/questions/{question['id']}/dismiss")).json()["status"] == "dismissed"
    again = client.post(
        live_url(meeting_id, f"/questions/{question['id']}/answer"), json={"text": "Sara", "answered_by": "Sara"}
    )
    assert again.status_code == 409
    assert client.post(live_url(meeting_id, "/questions/unknown/dismiss")).status_code == 404


def test_no_question_when_paused_or_when_nothing_is_missing(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Youssef vérifie le tableau de bord pour le 22 décembre 2026.", "Sara")
    assert analyze(client, meeting_id)["question"] is None  # complet : rien à demander
    other = _setup_unassigned(client)
    client.post(live_url(other, "/pause"))
    response = client.post(live_url(other, "/analyze"), json={"force": True})
    assert response.json()["question"] is None
