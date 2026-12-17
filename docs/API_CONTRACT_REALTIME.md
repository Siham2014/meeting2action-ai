# API additionnelle — réunion en temps réel (hors contrat de base)

Ces routes **complètent** `API_CONTRACT.md` sans le modifier : aucune route du contrat de base n'est changée.
Les tests (`test_contract_compliance.py`) exigent que chaque route listée ici existe et qu'aucune route `/api` non listée (ici ou dans le contrat) n'apparaisse.

Rôles : lecture = tous ; écriture = `organizer` (`X-Demo-Role`). Le jeton n8n n'est jamais exposé au navigateur.

| Route | Rôle |
|---|---|
| `POST /api/actions/{action_id}/review` | Revue finale : approve → APPROVED, request_changes → IN_PROGRESS |
| `GET /api/meetings/{meeting_id}/live` | État complet de la réunion en direct (reprise de session) |
| `POST /api/meetings/{meeting_id}/live/analyze` | Analyse incrémentale (anti-rebond) + question éventuelle de l'agent |
| `POST /api/meetings/{meeting_id}/live/audio` | Transcrire un segment audio WAV 16 kHz mono (en mémoire) |
| `POST /api/meetings/{meeting_id}/live/pause` | Mettre en pause |
| `POST /api/meetings/{meeting_id}/live/questions/{question_id}/answer` | Répondre à l'agent |
| `POST /api/meetings/{meeting_id}/live/questions/{question_id}/dismiss` | Ignorer la question |
| `POST /api/meetings/{meeting_id}/live/resume` | Reprendre |
| `POST /api/meetings/{meeting_id}/live/segments` | Ajouter un segment saisi manuellement |
| `PATCH /api/meetings/{meeting_id}/live/segments/{segment_id}` | Corriger le texte ou le locuteur |
| `PATCH /api/meetings/{meeting_id}/live/settings` | Agent : activer/couper, mode, fréquence |
| `POST /api/meetings/{meeting_id}/live/start` | Démarrer (ou reprendre) la session — consentement requis |
| `POST /api/meetings/{meeting_id}/live/stop` | Arrêter |
| `GET /api/meetings/{meeting_id}/notifications` | Historique auditable des notifications |
| `GET /api/meetings/{meeting_id}/notifications/preview` | Aperçu par participant (aucun envoi) |
| `POST /api/meetings/{meeting_id}/notifications/send` | Envoyer les notifications après confirmation explicite |
| `GET /api/meetings/{meeting_id}/participants` | Participants (nom, e-mail, rôle, présence) |
| `POST /api/meetings/{meeting_id}/participants` | Ajouter un participant |
| `DELETE /api/meetings/{meeting_id}/participants/{participant_id}` | Retirer un participant |
| `PATCH /api/meetings/{meeting_id}/participants/{participant_id}` | Modifier un participant |
| `GET /api/meetings/{meeting_id}/review` | Revue finale : tâches approuvées groupées par responsable |
| `GET /api/notifications/config` | Configuration des notifications (sans secret) |
