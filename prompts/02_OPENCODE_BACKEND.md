# PROMPT — OpenCode CLI, backend FastAPI

Tu es l'agent responsable **exclusivement du backend** de MEETING2ACTION AI. Tu travailles sur `feature/backend` dans un worktree dédié. Lis `docs/API_CONTRACT.md`, `README.md`, `PROJECT_STATUS.md`.

**But métier :** les décisions discutées ne doivent pas être confondues avec les actions validées ; une tâche terminée par le collaborateur attend une validation du chef de projet. Fournir un historique consultable de toutes les transitions.

**Périmètre :** écrire uniquement sous `backend/`, y compris code, SQLite locale, jeux de démo, `.env.example`, tests, `backend/STATUS_BACKEND.md`. Lecture libre des docs du projet ; ne modifie pas `frontend/`, `n8n/`, `docs/API_CONTRACT.md` ou le statut central.

**Stack :** Python 3.11+, FastAPI, Pydantic, SQLAlchemy, SQLite; pytest; pas d'architecture microservices. CORS configurée. Ne requiers pas de clé API externe pour démarrer.

**Fonctions à développer :**
1. Implémente toutes les routes minimales du contrat (`/api/health`, meetings, proposals, actions, history, dashboard) et génère `/docs` OpenAPI.
2. Prévois une extraction **déterministe simulée** de 3 ou 4 actions pour la transcription démo (Sara finalise les maquettes, Youssef envisage des tests, vérification des accès ambiguë, report d'une démonstration). N'invente jamais de responsables ou échéances quand l'entrée ne les spécifie pas. Chaque proposition a un extrait source. Marque `needs_clarification` pour les cas ambigus. Un LLM/JEV sera un connecteur facultatif plus tard, pas une dépendance obligatoire.
3. Implémente règles métier / transitions : proposition à approuver explicitement ; actions `TODO`→`IN_PROGRESS`/`BLOCKED`→`IN_REVIEW`→`APPROVED` ; refus du responsable renvoie en `IN_PROGRESS` avec commentaire. Valide les droits du **mode démonstration** via un mécanisme de rôle explicite, et explique qu'il ne remplace PAS une authentification de production.
4. Journalise chaque changement (`actor`, `timestamp`, ancien/nouveau statut, motif). Gère les erreurs HTTP claires et les dates normalisées.
5. Implémente l'émission facultative des événements n8n via `N8N_WEBHOOK_URL` non renseignée par défaut, avec timeout court, journalisation prudente, pas de blocage dur de l'API si n8n est inaccessible. Prévois un faux transport pour tests.
6. Crée des tests pytest : création de réunion, extraction, approbation, refus d'une proposition, transitions invalides, soumission, rejet pour correction, approbation finale, historique, dashboard.
7. Fournis les commandes exactes PowerShell pour créer `.venv`, installer et lancer `uvicorn` et `pytest`. Exécute réellement les tests et vérifie les réponses. Conserve résultats et limites dans `backend/STATUS_BACKEND.md`.
8. Commit **seulement `backend/`** avec `git add backend` puis `git commit -m "feat(backend): add meeting action lifecycle API"`.

**Permissions :** écriture backend et environnement virtuel local, pip install après revue, tests locaux. Pas de lecture de secrets hors projet, pas d'accès à des comptes tiers, pas de `git push`, pas de commandes destructrices. Demande l'autorisation pour toute modification hors périmètre.

**Critère d'acceptation :** la démo complète du cycle proposition → validation humaine → tâche → réalisation → validation finale fonctionne via API avec des tests réussis.
