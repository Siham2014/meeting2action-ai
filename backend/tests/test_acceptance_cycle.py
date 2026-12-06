"""Critère d'acceptation : cycle complet démontré de bout en bout.

proposition → validation humaine → tâche → réalisation → validation finale
"""

from __future__ import annotations

from helpers import (
    COLLABORATOR,
    VIEWER,
    action_state,
    approve,
    create_meeting,
    extract_proposals,
    history,
    reject,
    review,
    set_status,
    submit,
)


def test_full_demo_cycle_via_api(client):
    # 1. Import d'une transcription de réunion de 15 minutes.
    meeting = create_meeting(client).json()
    assert meeting["title"]

    # 2. Extraction déterministe : 4 propositions avec extraits sources,
    #    dont 2 marquées « à clarifier ».
    proposals = extract_proposals(client, meeting["id"])
    assert len(proposals) == 4
    assert all(proposal["source_quote"] for proposal in proposals)
    assert sum(1 for p in proposals if p["needs_clarification"]) == 2

    # 3. L'organisateur tranche : approbation de la première proposition,
    #    rejet motivée de la plus ambiguë.
    ambiguous = proposals[2]
    rejected = reject(
        client, ambiguous["id"], reason="Responsable non désigné dans la réunion"
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "REJECTED"

    approved = approve(client, proposals[0]["id"])
    assert approved.status_code == 200
    action = approved.json()
    assert action["status"] == "TODO"
    assert action["assignee"] == "Sara"

    # 4. Le collaborateur fait avancer sa tâche (rôles explicites).
    started = set_status(
        client, action["id"], "IN_PROGRESS", actor="Sara", headers=COLLABORATOR
    )
    assert started.status_code == 200

    # 5. Soumission d'une réalisation avec preuve.
    submitted = submit(client, action["id"], actor="Sara", headers=COLLABORATOR)
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "IN_REVIEW"
    assert submitted.json()["proof_link"]

    # 6. Le responsable demande une correction (retour en IN_PROGRESS).
    changes = review(
        client,
        action["id"],
        "request_changes",
        reviewer="Amine",
        comment="Ajouter la vue mobile",
        headers={"X-Demo-Role": "organizer"},
    )
    assert changes.status_code == 200
    assert changes.json()["status"] == "IN_PROGRESS"

    # 7. Nouvelle soumission puis approbation finale.
    assert submit(client, action["id"], actor="Sara").status_code == 200
    final = review(client, action["id"], "approve", reviewer="Amine", comment="Conforme")
    assert final.status_code == 200
    assert final.json()["status"] == "APPROVED"

    # 8. Traçabilité complète de toutes les transitions.
    events = history(client, action["id"]).json()["items"]
    assert [event["event_type"] for event in events] == [
        "action.created",
        "action.status_changed",
        "action.submitted",
        "action.changes_requested",
        "action.submitted",
        "action.approved",
    ]
    assert all(event["actor"] for event in events)
    assert events[-1]["new_status"] == "APPROVED"

    # 9. La proposition rejetée n'a jamais créé d'action.
    detail = client.get(f"/api/meetings/{meeting['id']}").json()
    assert len(detail["actions"]) == 1
    assert action_state(client, action)["status"] == "APPROVED"

    # 10. Le jury consulte (lecture seule) et voit les compteurs.
    assert client.get("/api/dashboard", headers=VIEWER).status_code == 200
    dashboard = client.get("/api/dashboard").json()
    assert dashboard["total_actions"] == 1
    assert dashboard["approved"] == 1
    assert dashboard["in_review"] == 0
    assert dashboard["blocked"] == 0


def test_rejected_proposal_never_becomes_an_action(client):
    meeting = create_meeting(client).json()
    proposals = extract_proposals(client, meeting["id"])
    reject(client, proposals[1]["id"], reason="Doublon")

    detail = client.get(f"/api/meetings/{meeting['id']}").json()
    assert detail["actions"] == []
    stored = next(p for p in detail["proposals"] if p["id"] == proposals[1]["id"])
    assert stored["status"] == "REJECTED"
