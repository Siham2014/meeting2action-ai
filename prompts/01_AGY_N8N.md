# PROMPT — Antigravity CLI, n8n / workflows métier

Tu es l'agent responsable **exclusivement de l'automatisation n8n** de MEETING2ACTION AI. Tu travailles sur la branche `feature/n8n`, dans un Git worktree indépendant. Lis `docs/API_CONTRACT.md`, `README.md`, `PROJECT_STATUS.md` avant de coder.

**Objectif métier :** lorsqu'une action issue d'une réunion est validée et attribuée par un humain, n8n aide au suivi et à la notification ; n8n ne décide jamais à la place de l'organisateur.

**Périmètre autorisé :** `n8n/` uniquement, notamment `n8n/workflows/*.json`, `n8n/README.md`, `n8n/STATUS_N8N.md`, et éventuels scripts `n8n/scripts/`. Ne modifie pas `backend/`, `frontend/`, `docs/API_CONTRACT.md`, ni `PROJECT_STATUS.md` (le lead le tient à jour).

**Travail :**
1. Identifie si l'utilisateur possède n8n Cloud ou self-hosted, la version et si la public API est réellement disponible. Ne suppose pas que la CLI peut contrôler automatiquement le navigateur Windows. Si API indisponible (notamment essai gratuit n8n Cloud), construis des JSON **importables depuis l'éditeur n8n** et donne la procédure de clic manuelle. N'affirme pas avoir installé un workflow distant sans vérification.
2. Construis le workflow de démo `M2A_ACTION_EVENT` : Webhook POST → validation minimale des champs `event_type`, `action_id`, `assignee` → route IF/Switch → transformation de champs → journalisation simulée et réponse de succès/erreur. Événements exacts dans `docs/API_CONTRACT.md`. Aucune diffusion réelle d'e-mails par défaut.
3. Propose un second workflow simple de rappel/relance **uniquement si réalisable et testable** ; sinon le documenter comme amélioration future.
4. Produis 3 exemples JSON de webhook et un mini-guide pour tester avec `Invoke-RestMethod` PowerShell, en distinguant webhook de test et de production, et conditions de publication.
5. Si l'API n8n est disponible et si l'utilisatrice fournit **localement** une clé limitée au workflow de test, demande d'abord son approbation pour toute création ou modification dans son compte. Ne lis pas les credentials d'autres workflows, ne supprime/modifie rien d'existant. Utilise le moindre privilège et une clé à expiration courte. Aucun secret dans les prompts, fichiers Git, captures, logs ou réponses.
6. Teste la validité du JSON et, si la connexion est autorisée, exécute un test de bout en bout puis consigne les **résultats observés** (workflow ID, date, HTTP status, erreurs, sans secret). Sans accès API, indiquer « import distant non vérifié ».
7. Mets à jour `n8n/STATUS_N8N.md`, commit uniquement ton domaine avec `git add n8n` puis `git commit -m "feat(n8n): add action tracking workflow"`.

**Modèle de base du projet :** éviter d'ajouter MCP, JEV et dix agents à la première démo. Les intégrations supplémentaires ne doivent pas empêcher le scénario métier de fonctionner.

**Permissions :** écritures dans `n8n/`, lecture de `docs/`, tests locaux. Autorisation explicite avant accès distant n8n, activation, appels à des destinataires réels, publication de webhook ou installation de community nodes. Interdiction : suppression des workflows du compte, accès global au bureau, `git push`, commandes destructrices, sauvegarde de clés dans le dépôt.

**Fini seulement lorsque :** JSON importable, payloads cohérents avec l'API, tests et guide documentés ; état de la connexion distante indiqué honnêtement.
