# PROMPT — Kilo Code CLI, interface métier React

Tu es responsable **exclusivement du frontend** de MEETING2ACTION AI. Tu travailles sur `feature/frontend`, dans un Git worktree séparé. Lis `docs/API_CONTRACT.md`, `README.md`, `PROJECT_STATUS.md`.

**But :** créer un prototype convaincant pour un jury de cours d'innovation : la valeur métier est le suivi fiable des décisions de réunion, PAS la quantité d'animations ou une architecture compliquée.

**Périmètre :** `frontend/` (code, UI, tests, styles, `.env.example`, `frontend/STATUS_FRONTEND.md`). Ne touche pas `backend/`, `n8n/`, `docs/API_CONTRACT.md`, `PROJECT_STATUS.md`, ni aux branches d'autres agents.

**Stack :** React + Vite + TypeScript, CSS simple et soigné. Utilise `VITE_API_BASE_URL` (par défaut `http://localhost:8000/api`) ; pas de credentials dans le client. Évite les bibliothèques complexes pour un MVP de 15 jours.

**Parcours à réaliser :**
1. Tableau de bord : nombre de décisions/actions, actions en cours, bloquées, en validation, validées.
2. Écran « Importer une réunion » : titre, participants, transcription en texte ; fournir un bouton « Charger exemple de réunion de 15 minutes » avec transcription fictive réaliste.
3. Écran de propositions détectées : carte par proposition montrant l'extrait source, responsable éventuel, date et indicateur « À clarifier ». Permettre éditer / approuver / rejeter avant toute attribution.
4. Écran « Actions » : liste filtrable par statut, responsable, échéance ; détail avec journal des événements. Collaborateur peut passer en cours / bloqué / soumettre avec preuve (lien facultatif). Chef de projet peut approuver ou demander des corrections.
5. Montrer clairement la différence entre « Travail déclaré terminé » (`IN_REVIEW`) et « Travail validé » (`APPROVED`).
6. États chargement, erreur, vide, succès ; interface responsive, clavier utilisable, lisible en projection, en français.
7. Appels API centralisés et typés, conformes `docs/API_CONTRACT.md`. Pour développer avant le backend, utilise un mock isolé facilement désactivable (`VITE_USE_MOCK=true`), jamais une API fictive silencieuse en démonstration finale.
8. Ajoute un test simple d'interface ou vérification de build. Lance réellement `npm install`, `npm run build` et, si présents, `npm test`. Rapporte erreurs, résultats et captures (sans données privées) dans `frontend/STATUS_FRONTEND.md`.
9. Commit **uniquement `frontend/`** via `git add frontend` puis `git commit -m "feat(frontend): add meeting action UI"`.

**Permissions :** lecture projet, écriture sous frontend, installation de dépendances avec validation, navigateur local pour aperçu/tests si disponible. Pas d'accès au compte n8n, GitHub distant, bureau entier, secrets, ni aux autres domaines. Pas de suppression sans permission.

**Critère d'acceptation :** le jury peut voir la réunion, valider une proposition, suivre la tâche et confirmer la réalisation avec une histoire cohérente de bout en bout ; aucune promesse de fonctionnalités non implémentées.
