import pytest
from live_helpers import analyze, make_meeting, say, start_live, state


def room(client):
    mid = make_meeting(client, ["Amin", "Sara"])
    start_live(client, mid, agent_mode="voice")
    return mid


@pytest.mark.parametrize("role", [
    "Le respo technique, c’est Amin.",
    "Amin est le responsable technique.",
    "Pour la partie technique, le responsable est Amin.",
    "C'est la partie technique, le respo technique Amin.",
])
def test_role_guides_only_technical_commitments(client, role):
    mid = room(client)
    say(client, mid, role)
    analyze(client, mid)
    say(client, mid, "Il faudra vérifier le pipeline RAG.")
    assert analyze(client, mid)["question"] is None
    proposal = state(client, mid)["proposals"][-1]
    assert proposal["assignee"] == "Amin"
    assert proposal["unconfirmed"] and proposal["status"] == "PROPOSED"


@pytest.mark.parametrize("text", [
    "Le RAG permet de poser des questions internes.",
    "Il faut pouvoir poser des questions internes dans le RAG.",
    "Il faut que le système vérifie les documents internes.",
    "On va pouvoir vérifier les documents dans le RAG.",
])
def test_product_explanations_do_not_interrupt(client, text):
    mid = room(client)
    say(client, mid, text)
    assert analyze(client, mid)["question"] is None
    assert not state(client, mid)["proposals"]


def test_role_does_not_override_explicit_owner_or_nontechnical_work(client):
    mid = room(client)
    say(client, mid, "Amin est le responsable technique.")
    say(client, mid, "Sara doit vérifier le serveur.")
    say(client, mid, "Il faudra rédiger le compte rendu.")
    assert analyze(client, mid)["question"]["kind"] == "assignee"
    assert [p["assignee"] for p in state(client, mid)["proposals"]] == ["Sara", None]


def test_role_given_after_question_closes_it(client):
    mid = room(client)
    say(client, mid, "Il faudra vérifier le serveur.")
    assert analyze(client, mid)["question"]["kind"] == "assignee"
    say(client, mid, "Le responsable technique est Amin.")
    assert analyze(client, mid)["question"] is None
    assert state(client, mid)["questions"][0]["status"] == "dismissed"
    assert state(client, mid)["proposals"][0]["assignee"] == "Amin"


def test_ambiguous_roles_do_not_assign(client):
    mid = room(client)
    say(client, mid, "Amin est le responsable technique. Sara est la responsable technique.")
    say(client, mid, "Il faudra vérifier le serveur.")
    assert analyze(client, mid)["question"]["kind"] == "assignee"
    assert state(client, mid)["proposals"][0]["assignee"] is None
