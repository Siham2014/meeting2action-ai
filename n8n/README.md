# MEETING2ACTION AI — Module n8n

Automatisation de suivi et de notification simulée pour **MEETING2ACTION AI**, conforme à [API_CONTRACT.md](../docs/API_CONTRACT.md).

> **Principe métier :** n8n aide uniquement au suivi et à la notification lorsqu'une action a déjà été validée et attribuée par un humain. **n8n ne décide jamais à la place de l'organisateur** et n'envoie **aucun e-mail réel** par défaut.

---

## Instance Cloud actuelle

Les quatre workflows nécessitent le même identifiant Header Auth avant publication. Voir [la configuration de production](../docs/DEPLOYMENT.md#n8n-cloud) pour les chemins, les essais, les limites et la désactivation SMTP. Les exemples de requêtes sans authentification doivent recevoir un refus sur cette instance.

## Contenu du dossier `n8n/`

- `workflows/M2A_ACTION_EVENT.json` — Workflow principal **`M2A_ACTION_EVENT`** :
  1. **Webhook Action Event** (`POST /m2a-action-event`)
  2. **Validate Required Fields** (vérifie que `event_type`, `action_id` et `assignee` sont renseignés, sinon répond HTTP `400`)
  3. **Route Event Type** (`Switch` sur `action.created`, `action.submitted`, `action.approved`, `action.blocked`, sinon fallback HTTP `400`)
  4. **Edit Fields** par type d'événement (normalisation + template et message simulé)
  5. **Simulated Audit Log** (`email_sent: false`, `simulated_dispatch: true`, `log_mode: "simulation_only"`)
  6. **Respond 200 Success**
- `workflows/M2A_ACTION_EVENT_DEMO.json` — Copie temporaire indépendante **`M2A_ACTION_EVENT_DEMO`** dédiée aux tests en Production URL (`POST /m2a-action-event-demo`), préconfigurée avec `authentication: "headerAuth"` (en-tête `X-M2A-Webhook-Token`, credential temporaire à créer dans n8n sans jamais l'enregistrer dans Git).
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

## 2. Webhook de test vs Webhook de production (pourquoi le HTTP 404 survient)

Dans n8n, chaque nœud Webhook expose deux URL distinctes :

| Mode | URL type | Comportement exact | Prérequis |
|---|---|---|---|
| **Test** | `https://<instance>/webhook-test/m2a-action-event` | **Écoute éphémère à usage unique** : n8n n'enregistre l'URL en mémoire que pour **1 seule requête** et pendant un délai court (~120 s) tant que l'éditeur écoute. Dès que la requête arrive ou que le délai expire, n8n désenregistre l'URL et retourne **`HTTP 404 — The requested webhook "..." is not registered`**. Ce 404 n'est **pas** une erreur de routage interne du workflow. | Cliquer sur **Execute workflow** (ou **Listen for test event**) dans l'éditeur n8n **avant chaque requête** et attendre l'état d'écoute active. |
| **Production** | `https://<instance>/webhook/m2a-action-event` | **Écoute persistante** : permet d'enchaîner plusieurs requêtes de test sans re-cliquer sur *Execute workflow*. Les exécutions sont visibles dans l'onglet **Executions** (pas sur le canevas en direct). | Workflow **sauvegardé et publié / activé**, idéalement sur un workflow de démonstration dédié et **sécurisé par authentification**. |

> **Règle de sécurité avant toute activation d'une Production URL :**
> 1. Ne publiez/activez un endpoint de production qu'après **autorisation humaine explicite**.
> 2. Vérifiez que le workflow reste en mode simulation uniquement (`email_sent: false`, aucun credential applicatif, aucune modification de données personnelles, aucune action irréversible).
> 3. Activez **`Authentication: Header Auth`** sur le nœud `Webhook` (par exemple avec le header `X-M2A-Webhook-Token` et un jeton temporaire créé dans n8n Cloud, jamais commité dans Git) pour rejeter tout appel public non autorisé (`HTTP 403`).
> 4. Désactivez/dépubliez le workflow de démonstration dès la fin des tests si le backend FastAPI n'y est pas encore connecté.

---

## 3. Tester avec PowerShell (Windows PowerShell 5.1+)

### A. Script dédié `test_action_event_webhook.ps1` (recommandé)

Le script `n8n/scripts/test_action_event_webhook.ps1` fonctionne en Windows PowerShell 5.1 et PowerShell 7+. Il demande une confirmation avant **chaque** requête (aucun appel non confirmé) et distingue les verdicts `PASS`, `FAIL` et `WEBHOOK_NOT_REGISTERED` (`HTTP 404`).

```powershell
Set-Location "C:\Users\pc\Desktop\meeting2action-n8n"

# Option 1 : URL de test (cliquer sur Execute workflow / Listen for test event avant chaque cas)
.\n8n\scripts\test_action_event_webhook.ps1 `
  -WebhookUrl "https://siham-alyassoul.app.n8n.cloud/webhook-test/m2a-action-event"

# Option 2 : URL de production sur M2A_ACTION_EVENT_DEMO securise par Header Auth (apres autorisation et creation du credential dans n8n)
$env:M2A_WEBHOOK_TOKEN = "VOTRE_JETON_TEMPORAIRE"
.\n8n\scripts\test_action_event_webhook.ps1 `
  -WebhookUrl "https://siham-alyassoul.app.n8n.cloud/webhook/m2a-action-event-demo"
```

*(Par défaut, le script teste les 4 cas restants : `action.approved`, `action.blocked`, `action.unknown`, et champ `assignee` manquant. Ajoutez `-AllCases` ou `-IncludeCreated` / `-IncludeSubmitted` pour rejouer tous les cas.)*

### B. Commandes manuelles ponctuelles (`Invoke-RestMethod`)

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
