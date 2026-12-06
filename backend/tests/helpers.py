"""Helpers partagés par les tests pytest du backend."""

from __future__ import annotations

from datetime import datetime

DEMO_TRANSCRIPT = """Réunion de pilotage — module d'innovation numérique
5 décembre 2026, 10:00 — durée 15 minutes
Participants : Sara, Youssef, Amine

Amine rappelle le calendrier de la démonstration finale et ouvre la discussion.

Sara finalise les maquettes pour le 9 décembre 2026.

Youssef envisage de rédiger les tests du module de validation.

Il faudra vérifier les accès à l'espace de démonstration : la responsabilité est ambiguë.

Nous reportons la démonstration interne à une date ultérieure.

Les participants prennent note du compte rendu et remercient l'équipe.
"""

PARTICIPANTS = ["Sara", "Youssef", "Amine"]

ORGANIZER = {"X-Demo-Role": "organizer"}
COLLABORATOR = {"X-Demo-Role": "collaborator"}
VIEWER = {"X-Demo-Role": "viewer"}


def create_meeting(
    client,
    *,
    title: str = "Réunion de pilotage — module d'innovation numérique",
    transcript: str = DEMO_TRANSCRIPT,
    participants: list[str] | None = None,
    headers: dict | None = None,
):
    return client.post(
        "/api/meetings",
        json={
            "title": title,
            "transcript": transcript,
            "participants": participants if participants is not None else PARTICIPANTS,
        },
        headers=headers,
    )


def extract(client, meeting_id: str, *, headers: dict | None = None):
    return client.post(f"/api/meetings/{meeting_id}/extract", headers=headers)


def extract_proposals(client, meeting_id: str, *, headers: dict | None = None) -> list[dict]:
    response = extract(client, meeting_id, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["proposals"]


def approve(
    client,
    proposal_id: str,
    *,
    reviewer: str = "Amine",
    assignee: str | None = None,
    due_date: str | None = None,
    headers: dict | None = None,
):
    return client.post(
        f"/api/proposals/{proposal_id}/approve",
        json={"reviewer": reviewer, "assignee": assignee, "due_date": due_date},
        headers=headers,
    )


def reject(
    client,
    proposal_id: str,
    *,
    reason: str = "Hors périmètre de la démonstration",
    reviewer: str = "Amine",
    headers: dict | None = None,
):
    return client.post(
        f"/api/proposals/{proposal_id}/reject",
        json={"reviewer": reviewer, "reason": reason},
        headers=headers,
    )


def set_status(
    client,
    action_id: str,
    status: str,
    *,
    actor: str = "Sara",
    comment: str | None = None,
    headers: dict | None = None,
):
    return client.patch(
        f"/api/actions/{action_id}/status",
        json={"actor": actor, "status": status, "comment": comment},
        headers=headers,
    )


def submit(
    client,
    action_id: str,
    *,
    actor: str = "Sara",
    proof_link: str | None = "https://preuve.example.test/lot-1",
    comment: str | None = "Maquettes en ligne, revue demandée",
    headers: dict | None = None,
):
    return client.post(
        f"/api/actions/{action_id}/submit",
        json={"actor": actor, "proof_link": proof_link, "comment": comment},
        headers=headers,
    )


def review(
    client,
    action_id: str,
    decision: str,
    *,
    reviewer: str = "Amine",
    comment: str | None = None,
    headers: dict | None = None,
):
    return client.post(
        f"/api/actions/{action_id}/review",
        json={"reviewer": reviewer, "decision": decision, "comment": comment},
        headers=headers,
    )


def history(client, action_id: str, *, headers: dict | None = None):
    return client.get(f"/api/actions/{action_id}/history", headers=headers)


def action_state(client, action: dict, *, headers: dict | None = None) -> dict:
    """Relit l'état courant d'une action via la réunion qui la contient."""
    response = client.get(f"/api/meetings/{action['meeting_id']}/actions", headers=headers)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    return next(item for item in items if item["id"] == action["id"])


def new_action(
    client,
    *,
    assignee: str | None = "Sara",
    due_date: str | None = None,
    proposal_index: int = 0,
    title: str | None = None,
    headers: dict | None = None,
):
    """Crée une réunion, extrait, approuve → renvoie la réponse Action."""
    meeting = create_meeting(
        client, title=title or f"Réunion {assignee or 'sans responsable'} {due_date or 'sans échéance'}"
    )
    assert meeting.status_code == 200, meeting.text
    proposals = extract_proposals(client, meeting.json()["id"], headers=headers)
    response = approve(
        client,
        proposals[proposal_index]["id"],
        assignee=assignee,
        due_date=due_date,
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response


def parse_timestamp(value: str) -> datetime:
    """Parse un horodatage ISO 8601 normalisé (UTC ``Z`` ou ``+00:00``)."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
