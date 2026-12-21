"""Context scenarios, real API with isolated SQLite and no external delivery."""
from app.database import SessionLocal
from app.models import Action
from helpers import approve, reject, create_meeting, extract_proposals
from live_helpers import make_meeting, say, analyze, state, start_live


def room(client, *lines, mode="voice"):
    mid = make_meeting(client, ["Ahmed", "Sara"])
    start_live(client, mid, agent_mode=mode)
    for line in lines:
        say(client, mid, line)
        analyze(client, mid)
    snapshot = state(client, mid)
    for p in snapshot["proposals"]:
        assert p["source_quote"] in lines and p["evidence_segment_id"]
        assert p["unconfirmed"]
    with SessionLocal() as session:
        assert session.query(Action).count() == 0
    return snapshot


def test_01_prior_role(client):
    s = room(client, "Ahmed prend en charge la partie IA.", "Il faudra intégrer le LLM.")
    p = s["proposals"][-1]
    assert p["assignee"] == "Ahmed" and not p["due_date"] and not s["questions"]
    assert "Ahmed prend" in p["uncertainty"]


def test_02_scope_is_not_a_new_deliverable(client):
    s = room(client, "Ahmed will take care of the AI part.",
             "We will use an LLM for the intelligent assistant.", mode="chat")
    assert len(s["proposals"]) == 1 and not s["questions"]
    assert s["proposals"][0]["assignee"] == "Ahmed" and not s["proposals"][0]["due_date"]


def test_03_optional_deadline_and_adjacent_pronoun(client):
    s = room(client, "Ahmed handles the AI module.", "He will implement the RAG pipeline.", mode="chat")
    assert s["proposals"][-1]["assignee"] == "Ahmed"
    assert not s["questions"] and not s["proposals"][-1]["due_date"]


def test_04_speculation(client):
    s = room(client, "We could use Azure.", "On pourrait déployer le serveur.")
    assert not s["insights"] and not s["proposals"] and not s["questions"]


def test_05_decision_plus_commitment(client):
    s = room(client, "We have decided to use Azure.",
             "Ahmed will implement the RAG pipeline by January 10, 2027.")
    assert [i["kind"] for i in s["insights"]] == ["decision"]
    p, = s["proposals"]
    assert p["assignee"] == "Ahmed" and p["due_date"] == "2027-01-10" and not s["questions"]


def test_06_scope_paraphrases(client):
    s = room(client, "Ahmed handles the AI module.", "Ahmed will work on the LLM.",
             "Ahmed is responsible for the intelligent assistant.")
    p, = s["proposals"]
    assert p["assignee"] == "Ahmed" and not p["due_date"] and not s["questions"]


def test_07_distinct_work(client):
    s = room(client, "Ahmed will implement the RAG pipeline.", "Ahmed will test the RAG pipeline.")
    assert len(s["proposals"]) == 2 and not s["questions"]
    assert all(p["assignee"] == "Ahmed" and not p["due_date"] for p in s["proposals"])


def test_08_replaced_choice(client):
    s = room(client, "We have decided to use Azure.", "We decided to use AWS instead of Azure.")
    assert [i["kind"] for i in s["insights"]] == ["superseded", "decision"]
    assert not s["proposals"] and not s["questions"]


def test_09_blocker_followup(client):
    s = room(client, "The RAG pipeline is blocked by missing access.", "We must request access to the server.")
    assert [i["kind"] for i in s["insights"]] == ["blocker"]
    p, = s["proposals"]
    q, = s["questions"]
    assert not p["assignee"] and not p["due_date"] and q["proposal_id"] == p["id"]
    assert q["kind"] == "assignee" and "access" in q["text"]


def test_10_only_review_creates_task(client):
    s = room(client, "Ahmed will implement the RAG pipeline.", "Sara will test the RAG pipeline.")
    a, b = s["proposals"]
    assert not s["questions"]
    assert reject(client, b["id"]).status_code == 200
    assert client.patch("/api/proposals/" + a["id"], json={"text": "Intégrer le RAG"}).status_code == 200
    assert approve(client, a["id"], assignee="Ahmed").json()["status"] == "TODO"
    with SessionLocal() as session:
        task = session.query(Action).one()
        assert task.assignee == "Ahmed" and task.title == "Intégrer le RAG"


def test_import_partial_date_and_no_scope_leak(client):
    mid = create_meeting(client, transcript="Ahmed handles the AI module. We must implement the LLM.",
                         participants=["Ahmed"]).json()["id"]
    assert extract_proposals(client, mid)[-1]["assignee"] == "Ahmed"
    s = room(client, "We must implement the LLM.")
    assert not s["proposals"][0]["assignee"]
    s = room(client, "Ahmed will implement the RAG pipeline by January 10.")
    assert not s["proposals"][0]["due_date"] and s["questions"][0]["kind"] == "deadline"


def test_completed_and_negative_no_new_commitment(client):
    s = room(client, "Ahmed has completed the RAG pipeline.", "We will not implement the LLM.")
    assert [i["kind"] for i in s["insights"]] == ["completed"]
    assert not s["proposals"] and not s["questions"]


def test_rejected_role_does_not_resurface(client):
    s = room(client, "Ahmed handles the AI module.")
    assert reject(client, s["proposals"][0]["id"]).status_code == 200
    say(client, s["meeting_id"], "We must implement the LLM.")
    assert analyze(client, s["meeting_id"])["question"]["kind"] == "assignee"


def test_do_not_assign_recipient_or_related_commercial_work(client):
    s = room(client, "Ahmed handles the AI module.", "Il faudra vérifier le budget du LLM.",
             "We must send the contract to Sara.")
    assert [p["assignee"] for p in s["proposals"]] == ["Ahmed", None, None]


def test_different_versions_survive_ingestion(client):
    s = room(client, "Ahmed will test the release of the RAG pipeline v1.",
             "Ahmed will test the release of the RAG pipeline v2.")
    assert len(s["proposals"]) == 2


def test_short_turn_survives_without_more_speech(client):
    from datetime import timedelta
    from app.live_models import TranscriptSegment
    from app.models import utcnow

    mid = make_meeting(client, ["Ahmed"])
    start_live(client, mid)
    say(client, mid, "Ahmed will test the LLM.")
    with SessionLocal() as db:
        db.query(TranscriptSegment).one().updated_at = utcnow() - timedelta(minutes=1)
        db.commit()
    assert analyze(client, mid, force=False)["analysis"]["new_proposals"] == 1


def test_pronoun_across_neutral_technology_choice(client):
    s = room(client, "Ahmed handles the AI module.",
             "We will use an LLM for the intelligent assistant.",
             "He will implement the RAG pipeline by January 10, 2027.", mode="chat")
    assert not s["questions"] and len(s["proposals"]) == 2
    assert s["proposals"][-1]["assignee"] == "Ahmed"
    assert s["proposals"][-1]["due_date"] == "2027-01-10"


def test_pronoun_does_not_cross_unrelated_turn(client):
    s = room(client, "Ahmed handles the AI module.", "Sara asks about the legal budget.",
             "He will implement the RAG pipeline.", mode="chat")
    assert not s["proposals"][-1]["assignee"] and s["questions"][0]["kind"] == "assignee"
