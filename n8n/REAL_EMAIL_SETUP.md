# M2A_MEETING_NOTIFY — envoi d'e-mails réels contrôlé (n8n Cloud + SMTP)

> **État par défaut : simulation uniquement.** Rien n'est envoyé tant que vous n'avez pas, **vous-même**,
> (1) importé le workflow, (2) créé les credentials, (3) mis `REAL_SEND_ENABLED = true` dans le nœud
> `Validate and Plan`, (4) renseigné `TEST_RECIPIENTS`, et (5) lancé le backend avec `NOTIFICATIONS_MODE=real_email`.
> Les workflows existants `M2A_ACTION_EVENT` et `M2A_ACTION_REMINDER` ne sont **pas modifiés** (toujours `email_sent:false`).

## Ce que contient le dossier

- `workflows-real-email/M2A_MEETING_NOTIFY.json` — workflow exporté (12 nœuds).
- `examples/06_meeting_notify_simulation.json`, `07_meeting_notify_real_email_test.json` — payloads de test.
- `scripts/validate_real_email_workflow.py` — validation locale (graphe, défauts sûrs, absence de secret, exécution
  de la logique de décision sous Node.js sur 7 scénarios). Aucun appel réseau.

## Fonctionnement

```
Webhook (Header Auth X-M2A-Webhook-Token)
 -> Validate and Plan (Code) : valide le payload, détecte les doublons (idempotency_key), décide realSend
 -> Valid Payload? --non--> 400 {errors}
 -> Duplicate?     --oui--> 200 {duplicate:true, email_sent:false}
 -> Real Send Allowed? --non--> 200 {simulated:true, email_sent:false, reason}
                       --oui--> Send Email (SMTP) --ok--> Mark Sent --> 200 {email_sent:true}
                                                   --erreur--> 502 {error}
```

`realSend` n'est vrai que si **les trois** conditions sont réunies : le backend envoie `mode=real_email`
(`simulation_only=false`), `REAL_SEND_ENABLED` vaut `true` **dans n8n**, et le destinataire figure dans `TEST_RECIPIENTS`
**dans n8n**. Le backend applique en plus sa propre liste blanche `NOTIFY_ALLOWED_RECIPIENTS` (défense en profondeur).
La clé d'idempotence n'est enregistrée (static data) qu'**après** l'envoi réussi ; le nœud SMTP réessaie 3 fois (2 s),
puis le backend relance avec backoff exponentiel (1 s, 2 s, 4 s) sur 5xx/429/réseau, jamais sur 4xx.

## Étapes (n8n Cloud, essai gratuit)

1. **Credential webhook** : *Credentials → Create → Header Auth* — nom `M2A Webhook Header Auth`, header
   `X-M2A-Webhook-Token`, valeur = un jeton aléatoire **que vous générez** (ex. PowerShell :
   `[Convert]::ToBase64String((1..32 | % { Get-Random -Max 256 }) -as [byte[]])`). Ne le commitez jamais.
2. **Credential SMTP** (au choix) :
   - fournisseur SMTP de test (Mailtrap, Brevo, Mailjet…) ; ou
   - Gmail avec *mot de passe d'application* (SMTP `smtp.gmail.com`, port 465, SSL) ; ou nœud Gmail OAuth2 si vous préférez
     remplacer le nœud `Send Email (SMTP)` (le reste du flux est inchangé).
   Nommez-le `M2A SMTP (test)`.
3. **Importer** : *Workflows → Add → Import from File* → `workflows-real-email/M2A_MEETING_NOTIFY.json`.
   Rattachez les deux credentials aux nœuds `Webhook Meeting Notify` et `Send Email (SMTP)` (les `id` du fichier sont des
   placeholders `REPLACE_IN_N8N`). Dans `Send Email (SMTP)`, remplacez `fromEmail` par une adresse autorisée par votre fournisseur.
4. **Test en simulation** : *Publish* le workflow, copiez l'URL **Production** (`.../webhook/m2a-meeting-notify`), puis :
   ```powershell
   $h = @{ 'X-M2A-Webhook-Token' = $env:M2A_TOKEN; 'Content-Type' = 'application/json' }
   Invoke-RestMethod -Method Post -Uri $env:N8N_NOTIFY_WEBHOOK_URL -Headers $h `
     -Body (Get-Content .\n8n\examples\06_meeting_notify_simulation.json -Raw)
   ```
   Attendu : `{"ok":true,"email_sent":false,"simulated":true,"reason":"simulation_only",...}`. Sans jeton : HTTP 403.
5. **Activer l'envoi de test** (uniquement après votre accord) : dans `Validate and Plan`, mettez
   `REAL_SEND_ENABLED = true` et `TEST_RECIPIENTS = ['votre.boite.test@exemple.com']` (minuscules). Enregistrez/publiez.
6. **Backend** (PowerShell, même session que `uvicorn`) :
   ```powershell
   $env:NOTIFICATIONS_MODE = 'real_email'
   $env:N8N_NOTIFY_WEBHOOK_URL = 'https://<instance>.app.n8n.cloud/webhook/m2a-meeting-notify'
   $env:N8N_WEBHOOK_TOKEN = '<le même jeton>'
   $env:NOTIFY_ALLOWED_RECIPIENTS = 'votre.boite.test@exemple.com'
   ```
   Dans l'application : *Revue finale → Aperçu → Envoyer les notifications* (confirmation explicite).
7. Vérifiez l'historique (écran Revue finale ou `GET /api/meetings/{id}/notifications`) : statut `sent` seulement si n8n a
   répondu `email_sent:true` ; sinon `simulated` ou `failed` avec l'erreur — jamais de succès inventé.

## Retour à la sécurité

`NOTIFICATIONS_MODE=simulation_only` (ou variable absente) suffit à tout désactiver côté backend ; remettre
`REAL_SEND_ENABLED = false` côté n8n ; dépublier le workflow.

## Limites connues

- Les relances d'échéance sont **déclenchées depuis l'application** (événement `action.reminder`), pas par un planificateur n8n.
- Le dossier `workflows-real-email/` est séparé de `workflows/` car `validate_workflows.py` interdit volontairement
  tout nœud e-mail dans les workflows de simulation.
- Le format exact du nœud SMTP peut varier selon la version de n8n : si l'import signale une différence, rouvrez le nœud et
  ré-enregistrez-le ; la logique ne dépend pas de ces paramètres.
- Aucun envoi réel n'a été effectué pendant le développement (aucun credential disponible) : la validation est locale.
