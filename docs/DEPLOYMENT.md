# Déploiement de la démonstration

Les deux projets **existants** du compte sihama sont liés séparément. Déployer depuis chaque dossier lié avec Vercel CLI. Vérifier le nom avec `vercel project inspect` avant toute publication. GitHub ne déclenche pas automatiquement le déploiement du frontend.

| Dossier | Projet | Point de contrôle |
| --- | --- | --- |
| frontend | meeting2action-ai | https://meeting2action-ai.vercel.app/dashboard |
| backend | meeting2action-api | https://meeting2action-api.vercel.app/api/health |

La version historique 5ko8a5v32 appelait localhost. La version intermédiaire utilisait déjà le proxy mais des instances différentes créaient des identifiants différents sur leur disque temporaire. Publier le domaine stable. Les URL de builds historiques ne changent pas.

## Configuration

- Vite utilise uniquement /api en production. Le proxy HTTPS précède la réécriture SPA. En développement, le proxy Vite dessert le serveur FastAPI local sur le port 8000.
- FastAPI détecte VERCEL. M2A_STORE_ID désigne le stockage privé du projet. BLOB_READ_WRITE_TOKEN provient uniquement de la liaison Vercel Blob côté serveur. APP_BASE_URL doit correspondre au domaine HTTPS public pour CORS. SEED_DEMO_DATA=true initialise le modèle fictif. Utiliser DEMO_DEFAULT_ROLE=organizer pour les essais.
- La démo utilise les règles, la saisie manuelle et la simulation. Les actions et notifications sont transmises à n8n Cloud. Ne saisir que des données fictives, y compris les adresses. Les exécutions peuvent conserver des données dans n8n.
- Les fichiers .env, données locales, caches et dépendances générées sont exclus des déploiements. Ne jamais transférer les bases locales vers la démo.

## n8n Cloud

Instance [siham-alyassoul2004](https://siham-alyassoul2004.app.n8n.cloud). Les quatre déclencheurs POST utilisent Header Auth avec X-M2A-Webhook-Token. Le secret partagé est uniquement dans le gestionnaire d’identifiants n8n et dans N8N_WEBHOOK_TOKEN (variable sensible Production du projet backend). Ne jamais le mettre dans le frontend, les captures ou un export JSON. En cas de rotation, mettre à jour les deux côtés puis redéployer le backend.

| Workflow | Chemin de production | Déclenchement |
| --- | --- | --- |
| M2A_ACTION_EVENT | /webhook/m2a-action-event | Création, blocage, soumission, approbation finale |
| M2A_ACTION_EVENT_DEMO | /webhook/m2a-action-event-demo | Test isolé avec M2A_DEMO_WEBHOOK=1 uniquement |
| M2A_ACTION_REMINDER | /webhook/m2a-action-reminder | Un lot lors du blocage ou de la soumission, sans planification périodique |
| M2A_MEETING_NOTIFY | /webhook/m2a-meeting-notify | Revue finale, choix des destinataires et confirmation explicite |

Le serveur autorise uniquement l’instance indiquée par N8N_INSTANCE_URL dans backend/vercel.json et la liste autorisée dans config.py. Sans jeton, les appels sont désactivés. Les variables locales N8N_WEBHOOK_URL et N8N_NOTIFY_WEBHOOK_URL ne remplacent pas cette configuration Vercel. Sur cette instance, le nœud SMTP est désactivé et sans identifiant. Après réimport du modèle de notification, le désactiver avant publication, garder REAL_SEND_ENABLED à false et la liste vide.

Les actions sont enregistrées avant transmission. Contrôler X-M2A-Delivery, les journaux Vercel et l’historique des exécutions n8n. Un échec n’annule pas une action validée. Il n’y a pas de file de rattrapage durable. Le backend réserve la clé de notification dans Blob avant l’appel et refuse un second envoi identique déjà terminé ou en attente. En cas d’interruption après réservation, vérifier les exécutions avant toute reprise manuelle. Le délai réseau est de 18 secondes par opération et les notifications ne sont pas relancées automatiquement en production.

L’accès public et les rôles de démonstration ne protègent pas les quotas. Surveiller le quota et la date de fin d’essai n8n. À expiration, vérifier le compte avant de diagnostiquer les webhooks. Aucun renouvellement payant automatique n’est configuré par le code.

## Persistance et limites

Le navigateur conserve une clé aléatoire UUID v4 dans localStorage et la transmet via X-Workspace. Sans clé, seuls les exemples en lecture sont disponibles. Perdre cette clé fait perdre l'accès au contenu et ne supprime pas le fichier distant. Quiconque possède la clé peut lire et modifier les données. Utiliser uniquement des données fictives. Les rôles de démonstration ne constituent pas une authentification.

Chaque requête charge en mémoire un instantané SQLite compressé, depuis un objet privé dont le chemin dépend du condensat de la clé. Le modèle initial partagé est immuable. Une mutation réussie attend l'écriture conditionnelle de la nouvelle version avant de répondre. Un conflit renvoie 409 et nécessite de recharger puis réessayer. Une indisponibilité du stockage renvoie 503. Aucun disque temporaire ne sert de stockage persistant. La limite applicative est de 4 Mio par base non compressée. Les quotas Hobby et les transferts de fichiers entiers limitent le débit. Les instantanés restent stockés jusqu'au nettoyage administratif. Prévoir des migrations explicites lors des changements de schéma.

Pour une équipe réelle, prévoir authentification, droits par organisation, quotas par utilisateur, politique de suppression, sauvegardes et base transactionnelle gérée. Pour le traitement audio et Qwen, utiliser une machine persistante avec les modèles locaux, voir [le guide live](LIVE_DEMO.md). Le Dockerfile léger nécessite un volume durable et DATABASE_URL pointant vers ce volume.

## Vérification et publication

1. Depuis backend, lancer python -m pytest -ra. Depuis frontend, lancer npm test puis npm run build.
2. Depuis backend, lancer vercel deploy --prod --skip-domain. Vérifier /api/health, /api/dashboard et un parcours avec X-Workspace sur la nouvelle URL. Promouvoir avec vercel promote suivi de cette URL.
3. Depuis frontend, lancer vercel deploy --prod. Vérifier le domaine stable, le rechargement direct de /dashboard, la création, la validation et la persistance après actualisation. En cas de régression, promouvoir la dernière version compatible de chaque projet. Conserver les objets privés.

Voir les [scénarios de contexte et la dictée locale](CONTEXT_QA.md). Les règles sont actives sur Vercel. La dictée française dépend du navigateur et de son module local.
