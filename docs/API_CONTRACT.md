# MEETING2ACTION AI — Contrat fonctionnel/API (MVP 15 jours)

**Autorité fonctionnelle :** décisions validées par un humain, jamais automatiquement exécutées. **Une décision peut générer une ou plusieurs actions ; une proposition n'est pas une tâche validée.**

## Acteurs
- Organisateur/chef de projet : valide ou rejette les propositions et les réalisations.
- Collaborateur : consulte ses actions, change leur statut, soumet le résultat.
- Jury : consulte les tableaux de bord et la traçabilité.

## Parcours minimum
1. Importer une transcription textuelle de réunion de 15 minutes.
2. Proposer des décisions/actions avec extraits sources ; marquer les ambiguïtés « à clarifier ».
3. Faire valider/rejeter/corriger les propositions par l'organisateur.
4. Affecter les actions validées, suivre l'avancement.
5. Soumettre une réalisation (commentaire et lien de preuve facultatif).
6. Le responsable approuve ou demande une correction ; journaliser chaque étape.

## API HTTP du backend (JSON)
- `GET /api/health` → `{ "status": "ok" }`.
- `POST /api/meetings` : `{ "title": string, "transcript": string, "participants": string[] }` → `{ "id": string, "title": string }`.
- `GET /api/meetings` → `{ "items": Meeting[] }`.
- `GET /api/meetings/{id}` → `Meeting` (inclut propositions et actions liées).
- `POST /api/meetings/{id}/extract` → `{ "proposals": Proposal[] }`.
- `PATCH /api/proposals/{id}` : champs éditables `text`, `assignee`, `due_date`, `source_quote` → `Proposal`.
- `POST /api/proposals/{id}/approve` : `{ "reviewer": string, "assignee": string, "due_date": string|null }` → `Action`.
- `POST /api/proposals/{id}/reject` : `{ "reviewer": string, "reason": string }` → `Proposal`.
- `GET /api/meetings/{id}/actions` → `{ "items": Action[] }`.
- `PATCH /api/actions/{id}/status` : `{ "actor": string, "status": "TODO"|"IN_PROGRESS"|"BLOCKED", "comment": string|null }` → `Action`.
- `POST /api/actions/{id}/submit` : `{ "actor": string, "proof_link": string|null, "comment": string|null }` → `Action` statut `IN_REVIEW`.
- `POST /api/actions/{id}/review` : `{ "reviewer": string, "decision": "approve"|"request_changes", "comment": string|null }` → `Action` (`APPROVED` ou `IN_PROGRESS`).
- `GET /api/actions/{id}/history` → `{ "items": HistoryEvent[] }`.
- `GET /api/dashboard` → `{ "total_actions": number, "in_review": number, "blocked": number, "approved": number, "overdue": number }`.

**Dates :** ISO 8601 ; **identifiants :** strings UUID ; **erreurs :** codes HTTP appropriés et `{ "detail": "..." }` ; **CORS :** origine front locale/configurée, pas wildcard en production.

### Modèles partagés
- `Proposal`: `id`, `meeting_id`, `text`, `source_quote`, `assignee?`, `due_date?`, `needs_clarification: boolean`, `status: PROPOSED|APPROVED|REJECTED`.
- `Action`: `id`, `meeting_id`, `proposal_id`, `title`, `assignee`, `due_date?`, `status: TODO|IN_PROGRESS|BLOCKED|IN_REVIEW|APPROVED`, `proof_link?`, `updated_at`.
- `HistoryEvent`: `id`, `action_id`, `actor`, `event_type`, `timestamp`, `comment?`.

## Événements n8n (webhook entrant dans n8n Cloud)
Backend → webhook n8n sur événement métier validé, via URL configurée par variable d'environnement :
```json
{
  "event_id": "demo-event-001",
  "event_type": "action.approved",
  "occurred_at": "2026-12-05T10:00:00Z",
  "meeting_id": "demo-meeting-001",
  "action_id": "demo-action-001",
  "title": "Finaliser les maquettes",
  "assignee": "Sara",
  "due_date": "2026-12-09"
}
```
- Types autorisés: `action.created`, `action.submitted`, `action.approved`, `action.blocked`.
- Workflow n8n minimal: Webhook → Filter/IF → Edit Fields → réponse + journal de simulation. Toute notification externe réelle doit être approuvée.
- Ne pas activer de diffusion réelle d'e-mails pendant les tests. Utiliser des exemples fictifs.

## Contraintes de réalisation
- Stack: **FastAPI + SQLite** (`backend/`), **React/Vite/TypeScript** (`frontend/`), **n8n** (`n8n/`).
- Extraction: une version déterministe/simulée et testable est obligatoire. LLM/JEV sont facultatifs et doivent être activables via config ; aucune clé nécessaire pour la démo de base.
- Un jeu de données fictives : Sara, Youssef, Amine ; aucune transcription sensible.
- Permissions réelles sur n8n/GitHub/déploiement : approbation humaine avant écriture distante ou activation.
- Chaque domaine reste dans ses dossiers. Modifications du présent contrat : uniquement par l'intégrateur Copilot après concertation.
