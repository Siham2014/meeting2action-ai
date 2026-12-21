"""Réunion en direct : session, segments, STT, analyse incrémentale."""

from __future__ import annotations

import pytest

from app import live as live_service
from app import llm_extraction, stt
from app.config import settings
from app.database import SessionLocal
from app.live_models import LiveSession
from app.models import Action

from helpers import reject
from live_helpers import (
    FakeStt,
    analyze,
    live_url,
    make_meeting,
    say,
    start_live,
    state,
    wav_bytes,
)


@pytest.fixture(autouse=True)
def _reset_stt():
    yield
    stt.set_provider(None)


# ---------------------------------------------------------------- session


def test_start_requires_explicit_consent(client):
    meeting_id = make_meeting(client)
    response = client.post(live_url(meeting_id, "/start"), json={"mic_consent": False})
    assert response.status_code == 422
    assert "consent" in response.json()["detail"]
    assert state(client, meeting_id)["session"] is None


def test_start_records_consent_and_never_persists_audio(client):
    meeting_id = make_meeting(client)
    data = start_live(client, meeting_id)
    assert data["session"]["status"] == "active"
    assert data["session"]["mic_consent"] is True
    assert data["session"]["audio_persisted"] is False
    assert data["recovered"] is False


def test_session_recovery_after_reconnect(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Bonjour à tous", "Sara")
    again = start_live(client, meeting_id)
    assert again["recovered"] is True
    assert [s["text"] for s in again["segments"]] == ["Bonjour à tous"]


def test_pause_resume_stop_state_machine(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    assert client.post(live_url(meeting_id, "/resume")).status_code == 409
    assert client.post(live_url(meeting_id, "/pause")).json()["session"]["status"] == "paused"
    blocked = client.post(live_url(meeting_id, "/segments"), json={"text": "pendant la pause"})
    assert blocked.status_code == 409
    assert client.post(live_url(meeting_id, "/resume")).json()["session"]["status"] == "active"
    stopped = client.post(live_url(meeting_id, "/stop")).json()
    assert stopped["session"]["status"] == "stopped" and stopped["session"]["ended_at"]
    assert client.post(live_url(meeting_id, "/pause")).status_code == 409
    assert client.post(live_url(meeting_id, "/segments"), json={"text": "après"}).status_code == 409


def test_viewer_cannot_start(client):
    meeting_id = make_meeting(client)
    response = client.post(
        live_url(meeting_id, "/start"), json={"mic_consent": True}, headers={"X-Demo-Role": "viewer"}
    )
    assert response.status_code == 403


# --------------------------------------------------------------- segments


def test_segment_deduplication_by_client_id_and_text(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    first = say(client, meeting_id, "Sara prépare le rapport", "Sara", client_id="c1")
    assert first["status"] == "created"
    assert say(client, meeting_id, "texte différent", None, client_id="c1")["status"] == "duplicate"
    assert say(client, meeting_id, "Sara  prépare le rapport.", "Sara", client_id="c2")["status"] == "duplicate"
    assert say(client, meeting_id, "   ")["status"] == "empty"
    assert len(state(client, meeting_id)["segments"]) == 1


def test_edit_segment_updates_transcript_and_confirms_speaker(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    seg = say(client, meeting_id, "youssef revoit le dashbord")["segment"]
    assert seg["speaker"] is None and seg["speaker_confirmed"] is False
    response = client.patch(
        live_url(meeting_id, f"/segments/{seg['id']}"),
        json={"text": "Youssef revoit le dashboard", "speaker": "Youssef"},
    )
    assert response.status_code == 200
    edited = response.json()
    assert edited["edited"] and edited["speaker"] == "Youssef" and edited["speaker_confirmed"]
    transcript = client.get(f"/api/meetings/{meeting_id}").json()["transcript"]
    assert transcript == "Youssef: Youssef revoit le dashboard"
    assert client.patch(live_url(meeting_id, "/segments/nope"), json={"text": "x"}).status_code == 404
    assert client.patch(live_url(meeting_id, f"/segments/{seg['id']}"), json={"text": " "}).status_code == 422


# -------------------------------------------------------------------- STT


def _post_audio(client, meeting_id, client_id, data=None, **params):
    query = "&".join([f"client_id={client_id}"] + [f"{k}={v}" for k, v in params.items()])
    return client.post(
        live_url(meeting_id, f"/audio?{query}"),
        content=data if data is not None else wav_bytes(),
        headers={"Content-Type": "application/octet-stream"},
    )


def test_audio_is_transcribed_and_chunk_retry_is_idempotent(client):
    fake = FakeStt(["Sara prépare le rapport"])
    stt.set_provider(fake)
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    first = _post_audio(client, meeting_id, "chunk-1")
    assert first.status_code == 200 and first.json()["status"] == "created"
    seg = first.json()["segments"][0]
    assert seg["source"] == "stt" and seg["speaker"] is None and seg["speaker_confirmed"] is False
    retry = _post_audio(client, meeting_id, "chunk-1")
    assert retry.json()["status"] == "duplicate"
    assert fake.calls == 1
    assert len(state(client, meeting_id)["segments"]) == 1


def test_audio_client_id_sql_wildcards_do_not_swallow_other_chunks(client):
    """Un client_id contenant `%` ne doit pas masquer les chunks suivants."""
    fake = FakeStt([
        "Sara prépare le rapport",
        "Youssef vérifie le tableau de bord",
        "Fatima validera les résultats finaux",
    ])
    stt.set_provider(fake)
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    first = _post_audio(client, meeting_id, "dup%")
    assert first.json()["status"] == "created"
    second = _post_audio(client, meeting_id, "dup2")
    assert second.json()["status"] == "created"
    third = _post_audio(client, meeting_id, "du_p")
    assert third.json()["status"] == "created"
    assert fake.calls == 3
    assert len(state(client, meeting_id)["segments"]) == 3


def test_audio_errors_are_explicit(client):
    stt.set_provider(FakeStt(available=False))
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    assert _post_audio(client, meeting_id, "a", data=b"not a wav").status_code == 422
    assert _post_audio(client, meeting_id, "b", data=wav_bytes(rate=8000)).status_code == 422
    unavailable = _post_audio(client, meeting_id, "c")
    assert unavailable.status_code == 503
    assert "unavailable" in unavailable.json()["detail"]


def test_audio_ignored_while_agent_speaks_and_silence(client):
    fake = FakeStt([])
    stt.set_provider(fake)
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    assert _post_audio(client, meeting_id, "x", agent_speaking="true").json()["status"] == "ignored_agent_speaking"
    assert fake.calls == 0
    assert _post_audio(client, meeting_id, "y").json()["status"] == "silence"


def test_state_reports_stt_availability(client):
    stt.set_provider(FakeStt(available=False))
    meeting_id = make_meeting(client)
    assert state(client, meeting_id)["stt"]["available"] is False


def test_agent_voice_is_not_recorded_as_participant_speech(client):
    """L'écho de la question de l'agent captée par le micro est écarté."""
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Il faudra valider les résultats finaux.", "Fatima")
    question = analyze(client, meeting_id)["question"]
    assert question and question["kind"] == "assignee"
    stt.set_provider(FakeStt([question["text"]]))
    echoed = _post_audio(client, meeting_id, "echo-1")
    assert echoed.status_code == 200
    assert echoed.json()["segments"] == []
    assert len(state(client, meeting_id)["segments"]) == 1


# --------------------------------------------------------------- analyse


def test_analysis_creates_unconfirmed_proposals_with_evidence_never_actions(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Youssef vérifie le tableau de bord avant la réunion de vendredi.", "Sara")
    result = analyze(client, meeting_id)
    assert result["analysis"]["status"] == "ran"
    assert result["analysis"]["new_proposals"] == 1
    proposal = state(client, meeting_id)["proposals"][0]
    assert proposal["status"] == "PROPOSED" and proposal["unconfirmed"] is True
    assert proposal["assignee"] == "Youssef"
    assert proposal["evidence_text"].startswith("Youssef vérifie")
    assert 0.05 <= proposal["confidence"] <= 0.95
    assert "échéance non précisée" in proposal["uncertainty"]
    with SessionLocal() as session:
        assert session.query(Action).count() == 0


def test_first_person_assignee_requires_confirmed_speaker(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    # Locuteur non confirmé (aucun libellé) → aucun responsable inventé.
    say(client, meeting_id, "Je prépare le rapport mensuel pour le 20 décembre 2026.")
    analyze(client, meeting_id)
    proposal = state(client, meeting_id)["proposals"][0]
    assert proposal["assignee"] is None
    assert proposal["due_date"] == "2026-12-20"
    assert proposal["needs_clarification"] is True

    other = make_meeting(client)
    start_live(client, other)
    say(client, other, "Je prépare le rapport mensuel pour le 20 décembre 2026.", "Sara")
    analyze(client, other)
    inferred = state(client, other)["proposals"][0]
    assert inferred["assignee"] == "Sara"
    assert "1re personne" in inferred["uncertainty"]


def test_repeated_statements_are_deduplicated_and_gaps_filled(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Il faudra valider les résultats finaux.", "Fatima")
    analyze(client, meeting_id)
    say(client, meeting_id, "Fatima valide les résultats finaux", "Sara")  # reformulation + nom
    say(client, meeting_id, "Il faudra valider les résultats finaux, vraiment.", "Sara")
    result = analyze(client, meeting_id)["analysis"]
    proposals = state(client, meeting_id)["proposals"]
    assert len(proposals) == 1
    assert result["new_proposals"] == 0


def test_rejected_proposals_are_not_reproposed(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Youssef vérifie le tableau de bord.", "Sara")
    analyze(client, meeting_id)
    proposal_id = state(client, meeting_id)["proposals"][0]["id"]
    assert reject(client, proposal_id).status_code == 200
    say(client, meeting_id, "Youssef vérifie le tableau de bord demain matin.", "Sara")
    analyze(client, meeting_id)
    assert len(state(client, meeting_id)["proposals"]) == 1


def test_analysis_is_debounced_and_incremental(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Bonjour.", "Sara")
    assert analyze(client, meeting_id, force=False)["analysis"]["reason"] == "not_enough_text"
    say(client, meeting_id, "Youssef vérifie le tableau de bord avant la réunion de vendredi prochain.", "Sara")
    assert analyze(client, meeting_id, force=False)["analysis"]["status"] == "ran"
    say(client, meeting_id, "Il faudra valider les résultats finaux pour la direction générale.", "Sara")
    assert analyze(client, meeting_id, force=False)["analysis"]["reason"] == "debounced"
    assert analyze(client, meeting_id, force=True)["analysis"]["status"] == "ran"
    assert analyze(client, meeting_id, force=True)["analysis"]["reason"] == "no_new_segments"


def test_analysis_is_single_flight(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Youssef vérifie le tableau de bord.", "Sara")
    lock = live_service._lock_for(meeting_id)
    assert lock.acquire(blocking=False)
    try:
        assert analyze(client, meeting_id)["analysis"]["reason"] == "busy"
    finally:
        lock.release()


def test_decisions_and_blockers_are_insights_not_tasks(client):
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "On part sur une publication en janvier.", "Sara")
    say(client, meeting_id, "Le tableau de bord est bloqué, on attend l'accès aux données.", "Youssef")
    analyze(client, meeting_id)
    snapshot = state(client, meeting_id)
    assert {i["kind"] for i in snapshot["insights"]} == {"decision", "blocker"}
    assert snapshot["proposals"] == []


def test_llm_failure_falls_back_to_rules(client, monkeypatch):
    def boom(*_args, **_kwargs):
        raise llm_extraction.LLMProviderError("Ollama indisponible")

    monkeypatch.setattr(settings, "extraction_mode", "llm")
    monkeypatch.setattr(llm_extraction, "extract_with_provider", boom)
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Youssef vérifie le tableau de bord.", "Sara")
    result = analyze(client, meeting_id)["analysis"]
    assert result["engine"] == "rules-fallback" and "Ollama" in result["error"]
    snapshot = state(client, meeting_id)
    assert snapshot["session"]["analysis_status"] == "fallback_rules"
    assert len(snapshot["proposals"]) == 1


def test_llm_engine_is_used_when_configured(client, monkeypatch):
    seen = {}

    def fake(text, participants, provider=None):
        seen["text"] = text
        seen["provider"] = provider
        return [
            llm_extraction.LLMItem(
                text="Relire le rapport",
                source_quote="Fatima relit le rapport.",
                assignee="Fatima",
                due_date="2026-12-24",
            )
        ]

    monkeypatch.setattr(settings, "extraction_mode", "llm")
    monkeypatch.setattr(llm_extraction, "extract_with_provider", fake)
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Fatima relit le rapport.", "Sara")
    analyze(client, meeting_id)
    proposal = state(client, meeting_id)["proposals"][0]
    assert proposal["engine"] == "llm" and proposal["assignee"] == "Fatima"
    assert proposal["due_date"] is None  # The model supplied a date absent from the source.
    assert seen["text"] == "Fatima relit le rapport."
    assert seen["provider"] is None  # fournisseur stub par défaut dans les tests


def test_existing_databases_are_untouched_by_new_tables(client):
    """Les tables live sont additives : les réunions sans session restent valides."""
    meeting_id = make_meeting(client)
    assert client.get(f"/api/meetings/{meeting_id}").status_code == 200
    with SessionLocal() as session:
        assert session.query(LiveSession).count() == 0


def test_participant_names_are_passed_to_stt_as_vocabulary_hint(client):
    fake = FakeStt(["Youssef vérifie le tableau de bord"])
    stt.set_provider(fake)
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    assert _post_audio(client, meeting_id, "hint-1").status_code == 200
    assert fake.hints == ["Participants : Sara, Youssef, Fatima."]


def test_live_llm_uses_dedicated_short_timeout(client, monkeypatch):
    seen = {}

    def fake(text, participants, provider=None):
        seen["timeout"] = provider.timeout
        return []

    monkeypatch.setattr(settings, "extraction_mode", "llm")
    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(settings, "llm_timeout_seconds", 300.0)
    monkeypatch.setattr(settings, "live_llm_timeout_seconds", 42.0)
    monkeypatch.setattr(llm_extraction, "extract_with_provider", fake)
    meeting_id = make_meeting(client)
    start_live(client, meeting_id)
    say(client, meeting_id, "Youssef vérifie le tableau de bord.", "Sara")
    analyze(client, meeting_id)
    assert seen["timeout"] == 42.0
