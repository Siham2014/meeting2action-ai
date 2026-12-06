"""Jeu de démonstration : construit un cycle complet dans la base locale.

Usage (depuis le dossier ``backend/``) :

    .\\.venv\\Scripts\\python.exe .\\demo\\seed_demo.py

Le script est idempotent : il ne recrée pas la réunion si elle existe déjà.
Aucune donnée réelle n'est utilisée (Sara, Youssef, Amine sont fictifs).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

# The demo seed must never target the application database or send n8n events.
os.environ["DATABASE_URL"] = f"sqlite:///{(BACKEND_DIR / 'data' / 'meeting2action-demo.db').as_posix()}"
os.environ["N8N_WEBHOOK_URL"] = ""

# Console Windows : afficher UTF-8 (accents, flèches) sans erreur d'encodage.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):  # pragma: no cover
        pass

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

TRANSCRIPT = (Path(__file__).parent / "transcription_demo.txt").read_text(encoding="utf-8")
TITLE = "Réunion de pilotage — module d'innovation numérique"
PARTICIPANTS = ["Sara", "Youssef", "Amine"]


def _check(response, expected: int = 200) -> dict:
    if response.status_code != expected:
        raise SystemExit(f"HTTP {response.status_code} (attendu {expected}) : {response.text}")
    return response.json()


def main() -> int:
    with TestClient(app) as client:
        existing = _check(client.get("/api/meetings"))["items"]
        if any(meeting["title"] == TITLE for meeting in existing):
            print("Jeu de démonstration déjà présent — rien à faire.")
            return 0

        meeting = _check(
            client.post(
                "/api/meetings",
                json={"title": TITLE, "transcript": TRANSCRIPT, "participants": PARTICIPANTS},
            )
        )
        print(f"1. Réunion créée            : {meeting['id']}")

        proposals = _check(client.post(f"/api/meetings/{meeting['id']}/extract"))["proposals"]
        print(f"2. Propositions extraites   : {len(proposals)}")
        for proposal in proposals:
            flag = " [À CLARIFIER]" if proposal["needs_clarification"] else ""
            print(f"   - {proposal['text']}{flag}")

        maquettes = proposals[0]
        action = _check(
            client.post(
                f"/api/proposals/{maquettes['id']}/approve",
                json={"reviewer": "Amine", "assignee": None, "due_date": None},
            )
        )
        print(f"3. Proposition approuvée    : action {action['id']} ({action['status']})")

        acces = proposals[2]
        _check(
            client.post(
                f"/api/proposals/{acces['id']}/reject",
                json={"reviewer": "Amine", "reason": "Responsable ambiguë : à clarifier avant."},
            )
        )
        print("4. Proposition ambiguë rejetée avec motif")

        _check(
            client.patch(
                f"/api/actions/{action['id']}/status",
                json={"actor": "Sara", "status": "IN_PROGRESS", "comment": "Démarrage"},
            )
        )
        _check(
            client.post(
                f"/api/actions/{action['id']}/submit",
                json={
                    "actor": "Sara",
                    "proof_link": "https://preuve.example.test/maquettes-v1",
                    "comment": "Maquettes prêtes",
                },
            )
        )
        _check(
            client.post(
                f"/api/actions/{action['id']}/review",
                json={"reviewer": "Amine", "decision": "approve", "comment": "Conforme"},
            )
        )
        print("5. Cycle TODO → IN_PROGRESS → IN_REVIEW → APPROVED")

        blocked = _check(
            client.post(
                f"/api/proposals/{proposals[1]['id']}/approve",
                json={"reviewer": "Amine", "assignee": "Youssef", "due_date": None},
            )
        )
        _check(
            client.patch(
                f"/api/actions/{blocked['id']}/status",
                json={"actor": "Youssef", "status": "BLOCKED", "comment": "Environnement de test absent"},
            )
        )
        print("6. Deuxième action en BLOCKED (pour le tableau de bord)")

        dashboard = _check(client.get("/api/dashboard"))
        print(f"7. Tableau de bord          : {dashboard}")
        history = _check(client.get(f"/api/actions/{action['id']}/history"))["items"]
        print(f"8. Historique de l'action   : {len(history)} événements")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
