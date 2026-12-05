# MEETING2ACTION AI — Module n8n

Automatisation de suivi et de notification simulée pour **MEETING2ACTION AI**, conforme à [API_CONTRACT.md](../docs/API_CONTRACT.md).

> **Principe métier :** n8n aide uniquement au suivi et à la notification lorsqu'une action a déjà été validée et attribuée par un humain. **n8n ne décide jamais à la place de l'organisateur** et n'envoie **aucun e-mail réel** par défaut.

---

## Contenu du dossier `n8n/`

- `workflows/M2A_ACTION_EVENT.json` — Workflow principal **`M2A_ACTION_EVENT`** :
  1. **Webhook Action Event** (`POST /m2a-action-event`)
  2. **Validate Required Fields** (vérifie que `event_type`, `action_id` et `assignee` sont renseignés, sinon répond HTTP `400`)
  3. **Route Event Type** (`Switch` sur `action.created`, `action.submitted`, `action.approved`, `action.blocked`, sinon fallback HTTP `400`)
  4. **Edit Fields** par type d'événement (normalisation + template et message simulé)
  5. **Simulated Audit Log** (`email_sent: false`, `simulated_dispatch: true`, `log_mode: "simulation_only"`)
  6. **Respond 200 Success**
- `workflows/M2A_ACTION_REMINDER.json` — Second workflow simple **`M2A_ACTION_REMINDER`** (rappel/relance testable sans dépendre d'API backend inexistante) :
  1. **Webhook Reminder Batch** (`POST /m2a-action-reminder`)
  2. **Evaluate Action Reminders** (évalue un lot `{ "reference_date", "items": Action[] }` aligné sur `GET /api/meetings/{id}/actions` : repère les actions `BLOCKED`, `IN_REVIEW` ou en retard `due_date < reference_date`, hors `APPROVED`)
  3. **If Valid Batch** → HTTP `200` (liste de rappels simulés, `email_sent: false`) ou HTTP `400` si `items` est absent/invalide.
- `examples/` — Payloads JSON fictifs (Sara, Youssef, Amine) :
  - `01_action_approved.json`
  - `02_action_blocked.json`
  - `03_action_submitted.json`
  - `04_reminder_batch.json`
  - `05_action_created.json`
- `.env.example` — Modèle de configuration locale sans aucun secret.
- `scripts/validate_workflows.py` — Script local de validation structurelle des workflows, des nœuds, des routes et des payloads.
- `STATUS_N8N.md` — Journal d'état vérifié (local vs distant).

---

## 1. Procédure d'importation manuelle dans n8n (solution de secours universelle)

Sur **n8n Cloud (essai gratuit)**, l'API publique n8n peut être indisponible ou restreinte. L'importation manuelle depuis l'éditeur fonctionne sur **toutes les offres** (n8n Cloud et self-hosted) :

1. Connectez-vous à votre instance n8n dans votre navigateur.
2. Cliquez sur **Workflows** → **Create workflow** (ou **Add workflow**).
3. Dans le menu en haut à droite (`...`), cliquez sur **Import from File...**.
4. Sélectionnez `n8n/workflows/M2A_ACTION_EVENT.json`.
5. Vérifiez que le workflow `M2A_ACTION_EVENT` s'affiche sans erreur ni credential manquant, puis cliquez sur **Save**.
6. Répétez les étapes 2 à 5 pour `n8n/workflows/M2A_ACTION_REMINDER.json` (`M2A_ACTION_REMINDER`).

### Option import via API n8n (uniquement si disponible et autorisé)
- Nécessite une instance **n8n Self-hosted** ou **n8n Cloud** avec **Public API activée**.
- Créez une clé API **à expiration courte et droits minimaux** (création/test d'un workflow de démo uniquement) dans *Settings → n8n API*.
- Ne stockez **jamais** cette clé dans Git, dans un prompt ou dans les fichiers de logs. Utilisez `n8n/.env.example` comme référence locale (en copiant vers un `.env` local ignoré par Git) ou une variable PowerShell temporaire après approbation explicite.

---

## 2. Webhook de test vs Webhook de production

Dans n8n, chaque nœud Webhook expose deux URL distinctes :

| Mode | URL type | Quand l'utiliser | Prérequis |
|---|---|---|---|
| **Test** | `https://<instance>/webhook-test/m2a-action-event` | Tests manuels ponctuels pendant l'édition | Cliquer sur **Execute workflow** (ou **Listen for test event**) dans l'éditeur n8n avant d'envoyer la requête ; valable pour 1 appel. |
| **Production** | `https://<instance>/webhook/m2a-action-event` | Intégration avec le backend FastAPI ou démo continue | Le workflow doit être **sauvegardé et publié / activé** (interrupteur **Active / Published** activé après validation humaine). |

> **Règle de sécurité :** ne publiez/activez le workflow en production qu'après validation humaine et en gardant `email_sent: false` (mode simulation).

---

## 3. Tester avec PowerShell (`Invoke-RestMethod`)

### A. Définir l'URL cible (mode Test par défaut)
Remplacez `<VOTRE-INSTANCE>` par le domaine de votre instance n8n (ex. `mon-espace.app.n8n.cloud` ou `localhost:5678`) :

```powershell
# Mode Test (cliquer d'abord sur "Execute workflow" dans n8n)
$WebhookUrl = "https://<VOTRE-INSTANCE>/webhook-test/m2a-action-event"

# Mode Production (uniquement si le workflow est publié/activé)
# $WebhookUrl = "https://<VOTRE-INSTANCE>/webhook/m2a-action-event"
```

### B. Envoyer les exemples de webhook (`M2A_ACTION_EVENT`)

**1) `action.approved` (Sara) :**
```powershell
$body = Get-Content -Raw -Path ".\n8n\examples\01_action_approved.json"
Invoke-RestMethod -Method Post -Uri $WebhookUrl -ContentType "application/json; charset=utf-8" -Body $body
```

**2) `action.blocked` (Youssef) :**
```powershell
$body = Get-Content -Raw -Path ".\n8n\examples\02_action_blocked.json"
Invoke-RestMethod -Method Post -Uri $WebhookUrl -ContentType "application/json; charset=utf-8" -Body $body
```

**3) `action.submitted` (Amine) :**
```powershell
$body = Get-Content -Raw -Path ".\n8n\examples\03_action_submitted.json"
Invoke-RestMethod -Method Post -Uri $WebhookUrl -ContentType "application/json; charset=utf-8" -Body $body
```

**4) `action.created` (Sara) :**
```powershell
$body = Get-Content -Raw -Path ".\n8n\examples\05_action_created.json"
Invoke-RestMethod -Method Post -Uri $WebhookUrl -ContentType "application/json; charset=utf-8" -Body $body
```

**5) Test négatif attendu (HTTP 400 — champs requis manquants ou `event_type` inconnu) :**
```powershell
$invalidBody = '{"event_type":"action.unknown","action_id":"demo-action-999","assignee":"Sara"}'
try {
    Invoke-RestMethod -Method Post -Uri $WebhookUrl -ContentType "application/json" -Body $invalidBody
} catch {
    $_.Exception.Response.StatusCode.value__
}
```

### C. Tester le second workflow de rappel (`M2A_ACTION_REMINDER`)
```powershell
$ReminderUrl = "https://<VOTRE-INSTANCE>/webhook-test/m2a-action-reminder"
$batchBody = Get-Content -Raw -Path ".\n8n\examples\04_reminder_batch.json"
Invoke-RestMethod -Method Post -Uri $ReminderUrl -ContentType "application/json; charset=utf-8" -Body $batchBody
```

---

## 4. Validation locale (hors ligne)

```powershell
python .\n8n\scripts\validate_workflows.py
```

---

## 5. Améliorations futures (après intégration backend)
- Ajouter un **Schedule Trigger** (ex. quotidien à 09h00) couplé à un nœud **HTTP Request** vers `GET <BACKEND_URL>/api/meetings` puis `GET <BACKEND_URL>/api/meetings/{id}/actions` une fois le backend FastAPI implémenté et démarré.
- Ajouter un nœud de notification réel (e-mail / Slack) uniquement sur validation explicite de l'équipe et avec des destinataires de test dédiés.
