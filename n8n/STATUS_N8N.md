# MEETING2ACTION AI — STATUS_N8N

**Branche :** `feature/n8n` (worktree `C:\Users\pc\Desktop\meeting2action-n8n`)
**Dernière mise à jour :** 2026-12-05

## 1. Audit initial vérifié
- **État Git observé :** branche `feature/n8n` active, dépôt initial sans implémentation dans `backend/` ni `frontend/` (`.gitkeep` uniquement).
- **Contrat API vérifié (`docs/API_CONTRACT.md`) :**
  - Événements webhook autorisés : `action.created`, `action.submitted`, `action.approved`, `action.blocked`.
  - Endpoints backend prévus pour les actions : `GET /api/meetings/{id}/actions` (`{ "items": Action[] }`) et `GET /api/dashboard`. Aucun endpoint global `/api/actions` n'existe dans le contrat ; le workflow de rappel s'aligne donc sur le format `{ "items": Action[] }` sans dépendre d'API inexistante.
- **Environnement local observé :** `Python 3.14.0` disponible ; `n8n` CLI absent localement ; aucun contrôle automatique du navigateur Windows supposé.
- **Connexion distante n8n :** aucune URL d'instance, type d'hébergement ni clé API fournis à ce stade. **Import distant non vérifié.**

## 2. Livrables produits dans `n8n/`
- `n8n/workflows/M2A_ACTION_EVENT.json` (13 nœuds) :
  - `Webhook Action Event` (`POST /m2a-action-event`, `responseMode: "responseNode"`)
  - `Validate Required Fields` (`IF` sur `event_type`, `action_id`, `assignee`) → HTTP `400` (`MISSING_REQUIRED_FIELDS`) si incomplet
  - `Route Event Type` (`Switch` sur les 4 événements du contrat + sortie fallback HTTP `400` `UNSUPPORTED_EVENT_TYPE`)
  - `Edit Fields - Created / Submitted / Approved / Blocked` → `Simulated Audit Log` (`email_sent: false`, `simulated_dispatch: true`, `log_mode: "simulation_only"`) → `Respond 200 Success`
- `n8n/workflows/M2A_ACTION_REMINDER.json` (5 nœuds) :
  - `Webhook Reminder Batch` (`POST /m2a-action-reminder`, `responseMode: "responseNode"`)
  - `Evaluate Action Reminders` (évalue `{ "reference_date", "items": Action[] }` pour repérer `BLOCKED`, `IN_REVIEW` et échéances dépassées hors `APPROVED`, sans envoi réel d'e-mail)
  - `If Valid Batch` → HTTP `200` ou HTTP `400` (`INVALID_ITEMS_PAYLOAD`)
- `n8n/examples/` :
  - `01_action_approved.json` (Sara)
  - `02_action_blocked.json` (Youssef)
  - `03_action_submitted.json` (Amine)
  - `04_reminder_batch.json` (lot de 4 actions fictives)
  - `05_action_created.json` (Sara)
- `n8n/.env.example` : modèle sans secret.
- `n8n/README.md` : procédure d'importation manuelle, différence webhook test/production, commandes `Invoke-RestMethod` PowerShell.
- `n8n/scripts/validate_workflows.py` : validation JSON, structurelle et simulation des routes.

## 3. Résultats des vérifications réellement exécutées

### Tests locaux (exécutés)
- **Commande :** `python .\n8n\scripts\validate_workflows.py`
- **Résultat :** code de sortie `0` (`PASS`)
  - `M2A_ACTION_EVENT.json` (13 nœuds) : syntaxe JSON valide, IDs/noms uniques, connexions valides, aucun nœud d'envoi d'e-mail actif, aucun credential ni secret, `responseMode="responseNode"`, 4 routes d'événements + fallback `extra` + codes HTTP `200`/`400` vérifiés.
  - `M2A_ACTION_REMINDER.json` (5 nœuds) : syntaxe JSON valide, connexions valides, aucun envoi d'e-mail, codes HTTP `200`/`400` vérifiés.
  - Exemples `01` à `05` et simulation logique (cas positifs + cas négatifs `400`) : validés.

### Tests distants sur compte n8n (non exécutés)
- **Statut :** **import distant non vérifié** (aucune connexion n8n autorisée ni configurée).
- Aucun workflow distant créé, modifié, activé ou supprimé ; aucune exécution réelle HTTP vers une instance n8n effectuée.

## 4. Prochaines étapes (après réponse de l'utilisatrice)
1. Confirmer le type d'hébergement (**n8n Cloud essai gratuit**, **n8n Cloud payant** ou **self-hosted**) et l'**URL de l'instance n8n** (sans mot de passe).
2. Choisir entre :
   - **Option A (universelle, sans API) :** importer manuellement `M2A_ACTION_EVENT.json` et `M2A_ACTION_REMINDER.json` dans l'éditeur n8n (procédure dans `n8n/README.md`), puis tester avec les commandes `Invoke-RestMethod` sur l'URL `/webhook-test/...`.
   - **Option B (si Public API disponible et autorisée) :** fournir localement via `$env:N8N_API_KEY` une clé API limitée et à expiration courte après approbation explicite pour créer uniquement le workflow de démonstration et exécuter un test HTTP bout en bout.
