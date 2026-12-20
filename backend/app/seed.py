"""Jeu de démonstration en ligne : seed idempotent d'une base vide.

Objectif : offrir un tableau de bord et un cycle complet immédiatement
consultables sur le déploiement public, **sans** toucher aux bases locales
(développement / démo / archive) et **sans** émettre d'événement n8n
(``N8N_WEBHOOK_URL`` reste vide côté serveur).

Toutes les écritures passent par les services métier existants : le seed ne
contourne ni la validation applicative, ni la journalisation, ni l'approbation
humaine explicite (le « reviewer » fictif `Amine` joue l'humain qui approuve).
"""

from __future__ import annotations

import logging

from sqlalchemy import select

from . import services
from .models import Action, Meeting
from .schemas import ApproveIn, MeetingCreate, RejectIn, ReviewIn, StatusUpdateIn, SubmitIn

logger = logging.getLogger("meeting2action.seed")

TITLE = "Réunion de pilotage — module d'innovation numérique"
PARTICIPANTS = ["Sara", "Youssef", "Amine"]
TRANSCRIPT = """Réunion de pilotage — module d'innovation numérique
5 décembre 2026, 10:00 — durée 15 minutes
Participants : Sara, Youssef, Amine

Amine rappelle le calendrier de la démonstration finale et ouvre la discussion.

Sara finalise les maquettes pour le 9 décembre 2026.

Youssef envisage de rédiger les tests du module de validation.

Il faudra vérifier les accès à l'espace de démonstration : la responsabilité est ambiguë.

Nous reportons la démonstration interne à une date ultérieure.

Les participants prennent note du compte rendu et remercient l'équipe."""


def seed_demo_if_needed(session) -> bool:
    """Crée le jeu de démonstration si aucune réunion n'existe ; jamais sinon."""
    if session.scalar(select(Meeting.id).limit(1)) is not None:
        return False
    try:
        meeting = services.create_meeting(
            session, MeetingCreate(title=TITLE, transcript=TRANSCRIPT, participants=PARTICIPANTS)
        )
        proposals = services.extract_proposals(session, meeting)

        approved: list[Action] = []
        rejected_done = False
        for proposal in proposals:
            if len(approved) < 2 and proposal.assignee:
                approved.append(
                    services.approve_proposal(session, proposal, ApproveIn(reviewer="Amine"))
                )
            elif not rejected_done and proposal.needs_clarification:
                services.reject_proposal(
                    session,
                    proposal,
                    RejectIn(reviewer="Amine", reason="Responsable ambigu : à clarifier avant."),
                )
                rejected_done = True

        if approved:
            first = approved[0]
            services.change_action_status(
                session, first,
                StatusUpdateIn(actor="Sara", status="IN_PROGRESS", comment="Démarrage"),
            )
            services.submit_action(
                session, first,
                SubmitIn(actor="Sara", proof_link="https://preuve.example.test/maquettes-v1",
                         comment="Maquettes prêtes"),
            )
            services.review_action(
                session, first,
                ReviewIn(reviewer="Amine", decision="approve", comment="Conforme"),
            )
        if len(approved) > 1:
            services.change_action_status(
                session, approved[1],
                StatusUpdateIn(actor="Youssef", status="BLOCKED",
                               comment="Environnement de test absent"),
            )
        logger.info("demo dataset seeded (%s proposals)", len(proposals))
        return True
    except Exception:  # noqa: BLE001 - un échec de seed ne doit jamais casser l'API
        session.rollback()
        logger.exception("demo seeding failed; starting with an empty database")
        return False
