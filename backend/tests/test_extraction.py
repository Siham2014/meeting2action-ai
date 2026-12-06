"""Extraction déterministe des propositions d'actions."""

from __future__ import annotations

from datetime import date

from app.extraction import extract_actions

from helpers import PARTICIPANTS, DEMO_TRANSCRIPT, create_meeting, extract, extract_proposals


def _create_and_extract(client):
    meeting = create_meeting(client).json()
    return meeting, extract_proposals(client, meeting["id"])


def test_extraction_returns_four_proposals(client):
    _, proposals = _create_and_extract(client)
    assert len(proposals) == 4
    assert [proposal["status"] for proposal in proposals] == ["PROPOSED"] * 4


def test_every_proposal_has_a_source_quote(client):
    _, proposals = _create_and_extract(client)
    for proposal in proposals:
        assert proposal["source_quote"].strip()
        assert proposal["source_quote"] in DEMO_TRANSCRIPT


def test_sara_maquettes_proposal(client):
    _, proposals = _create_and_extract(client)
    maquettes = proposals[0]
    assert maquettes["text"].startswith("Finaliser les maquettes")
    assert maquettes["assignee"] == "Sara"
    assert maquettes["due_date"] == "2026-12-09"
    assert maquettes["needs_clarification"] is False


def test_youssef_tests_proposal_is_flagged_as_uncertain(client):
    _, proposals = _create_and_extract(client)
    tests = proposals[1]
    assert tests["assignee"] == "Youssef"
    assert tests["due_date"] is None  # aucune échéance explicite dans la phrase
    assert tests["needs_clarification"] is True  # « envisage » = hypothèse


def test_ambiguous_access_proposal_is_flagged(client):
    _, proposals = _create_and_extract(client)
    acces = proposals[2]
    assert acces["assignee"] is None  # aucun responsable nommé → jamais inventé
    assert acces["due_date"] is None
    assert acces["needs_clarification"] is True  # « ambiguë »


def test_demonstration_postponed_proposal(client):
    _, proposals = _create_and_extract(client)
    report = proposals[3]
    assert report["assignee"] is None
    assert report["due_date"] is None  # « date ultérieure » n'est pas une échéance
    assert report["needs_clarification"] is False
    assert report["text"].startswith("Reporter la démonstration")


def test_extraction_never_invents_responsible_nor_due_date(client):
    _, proposals = _create_and_extract(client)
    for proposal in proposals:
        if proposal["assignee"] is not None:
            assert proposal["assignee"] in PARTICIPANTS
        if proposal["due_date"] is not None:
            assert proposal["due_date"] == "2026-12-09"


def test_extraction_is_idempotent(client):
    meeting = create_meeting(client).json()
    first = extract_proposals(client, meeting["id"])
    second = extract_proposals(client, meeting["id"])
    assert [proposal["id"] for proposal in first] == [proposal["id"] for proposal in second]
    detail = client.get(f"/api/meetings/{meeting['id']}").json()
    assert detail["proposal_count"] == len(first)


def test_extraction_of_transcript_without_actions(client):
    meeting = create_meeting(
        client,
        title="Compte rendu",
        transcript=(
            "Amine rappelle le calendrier de la démonstration.\n"
            "Les participants prennent note du compte rendu."
        ),
    ).json()
    response = extract(client, meeting["id"])
    assert response.status_code == 200
    assert response.json()["proposals"] == []


def test_extraction_is_deterministic():
    first = extract_actions(DEMO_TRANSCRIPT, PARTICIPANTS)
    second = extract_actions(DEMO_TRANSCRIPT, PARTICIPANTS)
    assert first == second
    assert [item.due_date for item in first] == [
        date(2026, 12, 9),
        None,
        None,
        None,
    ]


def test_relative_dates_are_not_interpreted():
    items = extract_actions(
        "Sara finalise les maquettes vendredi et la semaine prochaine.",
        ["Sara"],
    )
    assert len(items) == 1
    assert items[0].due_date is None  # jamais d'échéance inventée
