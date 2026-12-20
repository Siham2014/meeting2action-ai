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
- La démo impose les règles déterministes, STT désactivé et simulation des notifications. Aucun envoi n8n depuis le déploiement public. En environnement local contrôlé, utiliser un webhook HTTPS de simulation avec Header Auth, N8N_WEBHOOK_TOKEN côté serveur et NOTIFICATIONS_MODE=simulation_only. Laisser N8N_NOTIFY_WEBHOOK_URL vide. Ne jamais mettre de jeton dans VITE_*.
- Les fichiers .env, données locales, caches et dépendances générées sont exclus des déploiements. Ne jamais transférer les bases locales vers la démo.

## Persistance et limites

Le navigateur conserve une clé aléatoire UUID v4 dans localStorage et la transmet via X-Workspace. Sans clé, seuls les exemples en lecture sont disponibles. Perdre cette clé fait perdre l'accès au contenu et ne supprime pas le fichier distant. Quiconque possède la clé peut lire et modifier les données. Utiliser uniquement des données fictives. Les rôles de démonstration ne constituent pas une authentification.

Chaque requête charge en mémoire un instantané SQLite compressé, depuis un objet privé dont le chemin dépend du condensat de la clé. Le modèle initial partagé est immuable. Une mutation réussie attend l'écriture conditionnelle de la nouvelle version avant de répondre. Un conflit renvoie 409 et nécessite de recharger puis réessayer. Une indisponibilité du stockage renvoie 503. Aucun disque temporaire ne sert de stockage persistant. La limite applicative est de 4 Mio par base non compressée. Les quotas Hobby et les transferts de fichiers entiers limitent le débit. Les instantanés restent stockés jusqu'au nettoyage administratif. Prévoir des migrations explicites lors des changements de schéma.

Pour une équipe réelle, prévoir authentification, droits par organisation, quotas par utilisateur, politique de suppression, sauvegardes et base transactionnelle gérée. Pour le traitement audio et Qwen, utiliser une machine persistante avec les modèles locaux, voir [le guide live](LIVE_DEMO.md). Le Dockerfile léger nécessite un volume durable et DATABASE_URL pointant vers ce volume.

## Vérification et publication

1. Depuis backend, lancer python -m pytest -ra. Depuis frontend, lancer npm test puis npm run build.
2. Depuis backend, lancer vercel deploy --prod --skip-domain. Vérifier /api/health, /api/dashboard et un parcours avec X-Workspace sur la nouvelle URL. Promouvoir avec vercel promote suivi de cette URL.
3. Depuis frontend, lancer vercel deploy --prod. Vérifier le domaine stable, le rechargement direct de /dashboard, la création, la validation et la persistance après actualisation. En cas de régression, promouvoir la dernière version compatible de chaque projet. Conserver les objets privés.
