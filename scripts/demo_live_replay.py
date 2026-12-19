"""Rejoue la réunion de démo (Sara, Youssef, Fatima) contre un backend en marche.

Sert de repli si le micro est indisponible : les phrases sont envoyées comme
saisie manuelle, exactement comme dans l'écran « Réunion en direct ».

Sécurité : par défaut le script N'APPROUVE RIEN et N'ENVOIE RIEN.
  --approve-as NOM   approuve les propositions au nom de NOM (test uniquement)
  --send             envoie les notifications (nécessite --confirm-send)
  --confirm-send     confirmation explicite ; le mode reste celui du backend
                     (simulation_only par défaut). Aucun e-mail réel n'est envoyé
                     sauf si le backend est lancé en NOTIFICATIONS_MODE=real_email.

Usage (PowerShell, depuis la racine du dépôt, venv actif) :
  python scripts\\demo_live_replay.py --base http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

SCRIPT = Path(__file__).resolve().parents[1] / "backend" / "demo" / "live_meeting_script.json"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--approve-as", default=None)
    parser.add_argument("--send", action="store_true")
    parser.add_argument("--confirm-send", action="store_true")
    args = parser.parse_args()
    data = json.loads(SCRIPT.read_text(encoding="utf-8"))
    http = httpx.Client(base_url=args.base.rstrip("/") + "/api", timeout=120, headers={"X-Demo-Role": "organizer"})

    def call(method: str, path: str, **kwargs):
        response = http.request(method, path, **kwargs)
        if response.status_code >= 400:
            print(f"ERREUR {method} {path}: {response.status_code} {response.text}")
            sys.exit(1)
        return response.json()

    meeting = call("POST", "/meetings", json={"title": data["title"], "transcript": "",
                                              "participants": [p["name"] for p in data["participants"]]})
    mid = meeting["id"]
    roster = {p["full_name"]: p["id"] for p in call("GET", f"/meetings/{mid}/participants")["items"]}
    for person in data["participants"]:
        call("PATCH", f"/meetings/{mid}/participants/{roster[person['name']]}",
             json={"email": person["email"], "role": person["role"], "attendance": "present"})
    call("POST", f"/meetings/{mid}/live/start", json={"mic_consent": True, "agent_mode": "chat",
                                                       "agent_frequency": "normal", "agent_enabled": True})
    print(f"Réunion {mid} démarrée (consentement enregistré, aucun audio).")

    for index, line in enumerate(data["lines"], start=1):
        call("POST", f"/meetings/{mid}/live/segments",
             json={"client_id": f"replay-{index}", "text": line["text"], "speaker": line["speaker"]})
        print(f"  [{line['speaker']}] {line['text']}")
    result = call("POST", f"/meetings/{mid}/live/analyze", json={"force": True})
    print("Analyse :", result["analysis"])
    if result["question"]:
        print("Question de l'agent :", result["question"]["text"])

    state = call("GET", f"/meetings/{mid}/live")
    print("\nPropositions NON CONFIRMÉES :")
    for proposal in state["proposals"]:
        print(f"  - {proposal['text']} | responsable={proposal['assignee']} | échéance={proposal['due_date']} "
              f"| confiance={proposal['confidence']}")
    for insight in state["insights"]:
        print(f"  * {insight['kind']}: {insight['text']}")

    if args.approve_as:
        for proposal in state["proposals"]:
            if proposal["assignee"]:
                call("POST", f"/proposals/{proposal['id']}/approve",
                     json={"reviewer": args.approve_as, "assignee": proposal["assignee"], "due_date": proposal["due_date"]})
                print(f"  approuvée par {args.approve_as}: {proposal['text']}")
    else:
        print("\nAucune approbation faite : ouvrez l'application pour décider (responsable humain requis).")

    if args.send:
        if not args.confirm_send:
            print("--send exige --confirm-send ; rien n'a été envoyé.")
            return 2
        sent = call("POST", f"/meetings/{mid}/notifications/send", json={"confirm": True})
        print(f"Notifications (mode {sent['mode']}) :")
        for item in sent["results"]:
            print(f"  - {item['recipient_name']} <{item['recipient_email']}> : {item['status']} {item.get('error') or ''}")
    print(f"\nSalle : http://localhost:5173/meetings/{mid}/live   Revue : http://localhost:5173/meetings/{mid}/review")
    return 0


if __name__ == "__main__":
    sys.exit(main())
