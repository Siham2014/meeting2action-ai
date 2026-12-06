# MEETING2ACTION AI — STATUS_N8N

**Branche :** `feature/n8n` (worktree `C:\Users\pc\Desktop\meeting2action-n8n`)
**Dernière mise à jour :** 2026-12-05

## 1. Audit initial vérifié
- **État Git observé :** branche `feature/n8n` active, dépôt initial sans implémentation dans `backend/` ni `frontend/` (`.gitkeep` uniquement).
- **Contrat API vérifié (`docs/API_CONTRACT.md`) :**
  - Événements webhook autorisés : `action.created`, `action.submitted`, `action.approved`, `action.blocked`.
  - Endpoints backend prévus pour les actions : `GET /api/meetings/{id}/actions` (`{ "items": Action[] }`) et `GET /api/dashboard`. Aucun endpoint global `/api/actions` n'existe dans le contrat ; le workflow de rappel s'aligne donc sur le format `{ "items": Action[] }` sans dépendre d'API inexistante.
- **Environnement local observé :** `Python 3.14.0` disponible ; `n8n` CLI absent localement ; aucun contrôle automatique du navigateur Windows supposé.
- **Connexion distante n8n :** instance n8n Cloud fournie (`https://siham-alyassoul.app.n8n.cloud`, projet `projectId=KluBdluM2MwE01W1`). Le contrôle automatique du navigateur Chrome (`/browser`) n'a pas pu s'attacher (débogage distant non activé / `DevToolsActivePort` absent) ; l'importation et l'activation manuelle des tests sont effectuées directement par l'utilisatrice.

## 2. Livrables produits dans `n8n/`
- `n8n/workflows/M2A_ACTION_EVENT.json` (13 nœuds) :
  - `Webhook Action Event` (`POST /m2a-action-event`, `responseMode: "responseNode"`)
  - `Validate Required Fields` (`IF` sur `event_type`, `action_id`, `assignee`) → HTTP `400` (`MISSING_REQUIRED_FIELDS`) si incomplet
  - `Route Event Type` (`Switch` sur les 4 événements du contrat + sortie fallback HTTP `400` `UNSUPPORTED_EVENT_TYPE`)
  - `Edit Fields - Created / Submitted / Approved / Blocked` → `Simulated Audit Log` (`email_sent: false`, `simulated_dispatch: true`, `log_mode: "simulation_only"`) → `Respond 200 Success`
- `n8n/workflows/M2A_ACTION_EVENT_DEMO.json` (13 nœuds, copie temporaire indépendante pour tests Production URL) :
  - Même logique et mêmes nœuds de simulation que `M2A_ACTION_EVENT.json` (`email_sent: false`, aucun credential applicatif)
  - Webhook dédié `POST /m2a-action-event-demo` préconfiguré avec `authentication: "headerAuth"` (en-tête attendu `X-M2A-Webhook-Token`, sans aucun secret ni ID de credential stocké dans Git)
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
- `n8n/.env.example` : modèle sans secret (inclut `M2A_WEBHOOK_TOKEN=` vide pour Header Auth optionnelle).
- `n8n/README.md` : procédure d'importation manuelle, diagnostic Test URL vs Production URL sécurisée par `Header Auth`, et utilisation de `test_action_event_webhook.ps1`.
- `n8n/scripts/validate_workflows.py` : validation JSON, structurelle et simulation des routes.
- `n8n/scripts/test_action_event_webhook.ps1` : script compatible Windows PowerShell 5.1 pour tester séquentiellement les cas restants (`action.approved`, `action.blocked`, `action.unknown`, champ `assignee` manquant), avec confirmation avant chaque requête, support `Header Auth` via `$env:M2A_WEBHOOK_TOKEN`, et distinction des verdicts `PASS`, `FAIL` et `WEBHOOK_NOT_REGISTERED`.

## 3. Résultats des vérifications réellement exécutées

### Tests locaux (exécutés)
- **Commande :** `python .\n8n\scripts\validate_workflows.py`
- **Résultat :** code de sortie `0` (`PASS`)
  - `M2A_ACTION_EVENT.json` (13 nœuds) : syntaxe JSON valide, IDs/noms uniques, connexions valides, aucun nœud d'envoi d'e-mail actif, aucun credential ni secret, `responseMode="responseNode"`, 4 routes d'événements + fallback `extra` + codes HTTP `200`/`400` vérifiés.
  - `M2A_ACTION_REMINDER.json` (5 nœuds) : syntaxe JSON valide, connexions valides, aucun envoi d'e-mail, codes HTTP `200`/`400` vérifiés.
  - Exemples `01` à `05` et simulation logique (cas positifs + cas négatifs `400`) : validés.
- **Vérification PowerShell :** parseur AST et tests unitaires locaux de `Get-M2ATestVerdict` (`PASS`, `FAIL`, `WEBHOOK_NOT_REGISTERED`) validés hors ligne.

### Tests distants sur n8n Cloud (`https://siham-alyassoul.app.n8n.cloud`)
- **Importation :** importation manuelle par l'utilisatrice (workflows conservés en mode test / non publiés ; identifiant et lien exact de chaque workflow importé à renseigner après validation).
- **`M2A_ACTION_EVENT` (`/webhook-test/m2a-action-event`) :**
  - `action.created` (`05_action_created.json`) : **HTTP 200 confirmé** sur n8n Cloud.
  - `action.submitted` (`03_action_submitted.json`) : **HTTP 200 confirmé** sur n8n Cloud (`notification_template = review_requested`, parcours des nœuds confirmé).
  - `action.approved` (`01_action_approved.json`) : **non validé** (`HTTP 404 — The requested webhook "m2a-action-event" is not registered`, verdict `WEBHOOK_NOT_REGISTERED`, échec d'enregistrement de la Test URL et non du routage).
  - `action.blocked` (`02_action_blocked.json`) : **non validé** (`HTTP 404` `WEBHOOK_NOT_REGISTERED`).
  - Événement inconnu (`action.unknown`, HTTP 400 attendu) : **non validé** (`HTTP 404` `WEBHOOK_NOT_REGISTERED`).
  - Champ obligatoire manquant (`assignee` absent, HTTP 400 attendu) : **non validé** (`HTTP 404` `WEBHOOK_NOT_REGISTERED`).
- **`M2A_ACTION_REMINDER` (`/webhook-test/m2a-action-reminder`) :**
  - Lot fictif (`04_reminder_batch.json`) et cas invalide HTTP 400 : **non encore exécutés** (prévus après validation de `M2A_ACTION_EVENT`).

### Audit technique local et diagnostic du `HTTP 404`
- **Diagnostic `HTTP 404` :** les Test URLs (`/webhook-test/...`) dans n8n Cloud sont à usage unique (1 requête par clic sur *Listen for test event* / *Execute workflow*) et expirent rapidement (~120 s). Les deux premiers tests (`action.created`, `action.submitted`) ont consommé/validé la route et le traitement réel du workflow ; les appels suivants sans ré-écoute active ont reçu `HTTP 404 webhook not registered` avant toute exécution du workflow.
- **Audit des nœuds `M2A_ACTION_EVENT.json` :** vérification complète des expressions (`$json.body?.<champ> ?? $json.<champ>`), routage `Switch v3`, conservation des champs (`Simulated Audit Log` avec `includeOtherFields: true`) et unicité des nœuds `Respond to Webhook`. Correction locale appliquée sur `due_date` (`?? null` → `?? ''`) dans les 4 nœuds `Edit Fields - *` pour rester strictement cohérent avec `"type": "string"`.

### Préparation locale de `M2A_ACTION_EVENT_DEMO.json` (étape 1)
- Copie indépendante créée dans `n8n/workflows/M2A_ACTION_EVENT_DEMO.json` (UUIDs distincts, nom `M2A_ACTION_EVENT_DEMO`, chemin `m2a-action-event-demo`, `authentication: "headerAuth"` pour l'en-tête `X-M2A-Webhook-Token`, aucun secret ni credential distant enregistré dans Git).
- Validateur `n8n/scripts/validate_workflows.py` étendu pour vérifier `M2A_ACTION_EVENT_DEMO.json` (13 nœuds, connexions, chemin `m2a-action-event-demo`, `headerAuth`, absence d'e-mail actif et absence de secrets).
- Aucun workflow distant créé, modifié, publié ou activé automatiquement sur n8n Cloud.

## 4. Prochaines étapes
1. **Configuration manuelle par l'utilisatrice sur n8n Cloud :** importer `n8n/workflows/M2A_ACTION_EVENT_DEMO.json` dans un nouveau workflow, créer un credential temporaire **Header Auth** (`Name: X-M2A-Webhook-Token`, `Value:` jeton temporaire local non commité), le rattacher au nœud `Webhook Action Event`, enregistrer et publier/activer temporairement `M2A_ACTION_EVENT_DEMO`.
2. **Tests séquentiels sur `https://siham-alyassoul.app.n8n.cloud/webhook/m2a-action-event-demo` :** exécuter `.\n8n\scripts\test_action_event_webhook.ps1` avec `$env:M2A_WEBHOOK_TOKEN` pour valider :
   - `action.approved` (`01_action_approved.json`) : HTTP `200` attendu
   - `action.blocked` (`02_action_blocked.json`) : HTTP `200` attendu
   - `action.unknown` : HTTP `400` (`UNSUPPORTED_EVENT_TYPE`) attendu
   - `assignee` manquant : HTTP `400` (`MISSING_REQUIRED_FIELDS`) attendu
3. **Nettoyage après tests :** désactiver/dépublier `M2A_ACTION_EVENT_DEMO`, documenter les résultats réels dans `n8n/STATUS_N8N.md`, puis tester `M2A_ACTION_REMINDER` (`04_reminder_batch.json` + cas HTTP `400`) avant de préparer l'intégration FastAPI.

## Validation locale après intégration — 2026-12-06
- `python .\n8n\scripts\validate_workflows.py` : **PASS**, les trois workflows (`M2A_ACTION_EVENT`, `M2A_ACTION_EVENT_DEMO`, `M2A_ACTION_REMINDER`), exemples et simulations positives/négatives sont validés.
- Aucun workflow Cloud n'a été modifié, publié ou activé. `N8N_WEBHOOK_URL` est restée vide ; aucune notification réelle n'a été envoyée.
