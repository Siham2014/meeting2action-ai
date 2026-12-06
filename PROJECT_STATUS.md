# MEETING2ACTION AI — PROJECT_STATUS

**Dernière mise à jour :** 2026-12-06
**Branche principale :** `main` (base d'intégration : `5b22eee`)

## Objectif
MVP métier : transcription → propositions → validation humaine → attribution et suivi des actions → soumission et validation finale → historique. L'extraction déterministe/simulée est obligatoire ; n8n reste en mode simulation (`email_sent: false`) tant qu'aucune notification réelle n'est explicitement autorisée.

## Historique de l'audit initial — 2026-12-05

Lors du premier audit, les worktrees étaient encore au commit initial `0c074a4` : le backend et le frontend n'avaient pas d'implémentation suivie, les fichiers n8n n'étaient pas encore commités, aucun merge n'avait été fait et les tests backend/frontend/API réelle n'avaient pas été exécutés. La validation locale n8n était le seul contrôle réussi. Les branches ont depuis été livrées puis fusionnées dans l'ordre décrit ci-dessous ; cet état initial est conservé comme historique.

---

## 1. État vérifié des quatre worktrees Git

Constat réel relevé par `git worktree list` et `git log --graph --all` (sans modifier aucune des trois branches de travail) :

| Worktree | Branche | Dernier commit | État du worktree | État par rapport à `main` |
|---|---|---|---|---|
| `C:\Users\pc\Desktop\meeting2action-ai` | `main` | `5b22eee` (`Merge branch 'feature/n8n'`) | Propre avant mise à jour intégration | A déjà intégré `feature/backend` (`5ba3073`), `feature/frontend` (`0ae458b`) et `feature/n8n` (`5b22eee`) au-delà de `a95d0a5` |
| `C:\Users\pc\Desktop\meeting2action-backend` | `feature/backend` | `13707e9` (`docs(backend): final integration bilan with real verification scripts`) | Propre | 0 diff restant par rapport à `main` |
| `C:\Users\pc\Desktop\meeting2action-frontend` | `feature/frontend` | `072a59e` (`fix(frontend): add deterministic demo extraction`) | 4 fichiers générés non suivis (`frontend/tsconfig*.tsbuildinfo`, `frontend/vite.config.d.ts`, `frontend/vite.config.js`) | 0 diff suivi par rapport à `main` |
| `C:\Users\pc\Desktop\meeting2action-n8n` | `feature/n8n` | `3b0ffd4` (`n8n: add M2A_ACTION_EVENT_DEMO workflow with Header Auth for Production URL tests`) | Propre | 0 diff restant par rapport à `main` |

---

## 2. Ordre des merges et risques de conflits Git

### Ordre de fusion recommandé (appliqué sur `main`)
1. `git merge --no-ff feature/backend` (`5ba3073`, depuis `13707e9`)
2. `git merge --no-ff feature/frontend` (`0ae458b`, depuis `072a59e`)
3. `git merge --no-ff feature/n8n` (`5b22eee`, depuis `3b0ffd4`)

### Risques de conflits et points d'attention Git
- **Cloisonnement respecté :** chaque branche ne modifie que son propre dossier (`backend/`, `frontend/`, `n8n/`) → risque de conflit textuel quasi nul lors des merges `--no-ff`.
- **Artefacts non suivis sur `feature/frontend` :** `tsconfig.tsbuildinfo`, `tsconfig.node.tsbuildinfo`, `vite.config.js`, `vite.config.d.ts` (générés par TypeScript/Vite) ne doivent pas être commités par erreur ni bloquer un changement de branche.
- **Fichiers sensibles / locaux :** `.env`, `.env.local`, `*.db`, `node_modules/`, `.venv/` restent ignorés par `.gitignore`.
- **Évolutions futures :** si `n8n/STATUS_N8N.md` ou `backend/app/config.py` reçoivent de nouveaux commits après validation n8n Cloud ou correction CORS, utiliser `git merge --no-ff` et ne pas écraser `PROJECT_STATUS.md` ni `scripts/`.

---

## 3. Examen du contrat API commun (`docs/API_CONTRACT.md`)

Compatibilité vérifiée entre `docs/API_CONTRACT.md`, `backend/app/`, `frontend/src/` et `n8n/` :

| Interface | Compatibilité | Écart / point de vigilance relevé |
|---|---|---|
| Routes FastAPI ↔ Client React (`frontend/src/api/index.ts`, `types/index.ts`) | **Conforme** sur les 14 endpoints, statuts (`TODO`, `IN_PROGRESS`, `BLOCKED`, `IN_REVIEW`, `APPROVED`), schémas `Meeting`, `Proposal`, `Action`, `HistoryEvent`, `DashboardMetrics`. | **Port CORS 3000 manquant par défaut :** `frontend/vite.config.ts` démarre sur le port `3000` alors que `backend/app/config.py` (`DEFAULT_CORS_ORIGINS`) et `backend/.env.example` ne listent que `5173` et `4173`. Sans `CORS_ORIGINS` incluant `http://localhost:3000` (ou passage par le proxy Vite `/api`), les appels directs du navigateur échouent en CORS. Mitigé dans `scripts/start_all.ps1` et `scripts/test_integration.ps1`. |
| Libellés d'historique (`History.tsx` ↔ `backend/app/enums.py`) | **Fonctionnel** (aucun crash) | Le backend journalise `action.created`, `action.status_changed`, etc., tandis que `frontend/src/pages/History.tsx` mappe `CREATED`, `STATUS_CHANGED`, etc. (repli sûr sur l'affichage de la chaîne brute). |
| Backend FastAPI ↔ Webhook n8n (`backend/app/events.py` ↔ `M2A_ACTION_EVENT*.json`) | **Conforme** sur le format JSON (`event_id`, `event_type`, `occurred_at`, `meeting_id`, `action_id`, `title`, `assignee`, `due_date`) et les 4 événements autorisés (`action.created`, `action.submitted`, `action.approved`, `action.blocked`). | `backend/app/events.py` (`HttpTransport.send`) envoie actuellement `httpx.post(url, json=payload)` sans en-tête d'authentification personnalisé (`X-M2A-Webhook-Token`). Compatible avec un webhook non protégé, mais nécessitera l'ajout d'un header configurable si le workflow n8n cible exige `Header Auth`. |
| Rappels n8n (`M2A_ACTION_REMINDER.json`) | **Conforme** | Consomme `{ "reference_date", "items": Action[] }` aligné sur `GET /api/meetings/{id}/actions` sans supposer d'endpoint `/api/actions` absent du contrat. |

---

## 4. Résultats de tests réellement exécutés sur `main` (`5b22eee`)

- **Backend pytest (`backend/tests`) :** `140 passed` (exécuté le 2026-12-06 via le venv backend).
- **Frontend build (`npm --prefix frontend run build`) :** **PASS** (`tsc -b && vite build`, 46 modules, 1,38 s, exécuté le 2026-12-06).
- **Validation n8n hors ligne (`python .\n8n\scripts\validate_workflows.py`) :** **PASS** (`M2A_ACTION_EVENT.json` 13 nœuds, `M2A_ACTION_EVENT_DEMO.json` 13 nœuds, `M2A_ACTION_REMINDER.json` 5 nœuds, exemples `01`–`05`, simulations).
- **Scripts d'intégration présents dans le worktree (non suivis) :**
  - `scripts/start_all.ps1` : lance FastAPI (`:8000`) + Vite (`:5173` par défaut), avec CORS, mode API réelle et rôle configurable.
  - `scripts/start-local.ps1` : alternative minimale sur les mêmes ports ; ne pas lancer les deux simultanément.
  - `scripts/test_integration.ps1` : valide les workflows, pytest, build, CORS `:3000`/`:5173` et le parcours HTTP avec `-RunLiveApi`; conserve sa base SQLite temporaire.
- **Tests n8n Cloud (`https://siham-alyassoul.app.n8n.cloud`) :**
  - `M2A_ACTION_EVENT` : `action.created` et `action.submitted` validés **`HTTP 200`** ; `action.approved`, `action.blocked`, `action.unknown` et `assignee` manquant en **`HTTP 404` (`WEBHOOK_NOT_REGISTERED`)** sur la Test URL.
  - `M2A_ACTION_EVENT_DEMO` (`Header Auth`, `m2a-action-event-demo`) : prêt localement, **non encore importé/testé dans n8n Cloud**.
  - `M2A_ACTION_REMINDER` : **non encore testé dans n8n Cloud**.

---

## 5. Vérifications finales d'intégration locale

- `.\scripts\test_integration.ps1 -RunLiveApi` : **PASS, code de sortie 0** ; validateur n8n, 140 tests pytest, build Vite, health check, preflight CORS pour `:3000` et `:5173`, extraction, approbation, cycle `TODO → IN_PROGRESS → IN_REVIEW → APPROVED`, historique et tableau de bord. La base temporaire est conservée.
- `backend\scripts\verify_api.ps1 -BaseUri http://127.0.0.1:8000` : **27/27 contrôles PASS**. Les cas négatifs attendent 400 (rôle inconnu), 403 (viewer sans droit d'écriture), 404 (réunion inconnue), 409 (transition invalide/état terminal) et 422 (date invalide/commentaire requis).
- `backend\scripts\check_cors.py` : **5/5 PASS**, notamment l'autorisation de `X-Demo-Role` et le refus d'une origine non configurée.
- Chromium réel, mode API : création via le formulaire, extraction de 4 propositions cohérentes, approbation/affectation, avancement, soumission, approbation finale et consultation de l'historique. Réponses API 200, rendu visible, aucune erreur console.
- Après la mise à jour React Router/Vite, Chromium headless a rendu `/dashboard` avec le tableau de bord alimenté par l'API ; aucun événement d'exception JavaScript n'a été observé.
- SQLite après les derniers contrôles live : `integrity_check = ok`, `foreign_key_check` vide ; 13 réunions, 42 propositions, 10 actions et 105 événements, avec séquence d'événements unique.
- Diagnostic `/health` : aucune requête racine n'est construite par un script, une configuration ou un test du dépôt. Le seul code client trouvé est `api.health` dans `frontend/src/api/index.ts`, qui concatène `/health` à une base par défaut/configurée avec le suffixe `/api`; il n'a aucun appelant dans le dépôt. Les deux lanceurs et `.env.example` définissent aussi la base avec `/api`. Aucun argument de processus local Python/Node/Chrome/WebView examiné ne contient `/health`, et aucun script Chromium/Playwright n'est présent dans le dépôt. L'origine exacte des 404 ne peut donc pas être attribuée avec les logs disponibles ; causes possibles restantes : sonde/monitor externe, extension ou action manuelle du navigateur, autre client local ou ancien processus avec une base API sans `/api`. Le 404 est normal et aucune route racine n'est nécessaire ; les logs devraient conserver l'adresse cliente et l'heure pour corréler une future occurrence.
- Une incohérence d'exemple frontend/backend et les libellés bruts des événements d'historique ont été corrigés. Les événements réels sont maintenant affichés avec des libellés français.
- Audit npm initial : quatre entrées vulnérables (2 hautes, 2 modérées) : `react-router`/`react-router-dom` en dépendances d'exécution (redirections ouvertes, injection de constructeur SSR, ReDoS) et `vite`/`esbuild` en dépendances de développement (problèmes du serveur dev, traversal/launch-editor Windows). Corrections vérifiées : `react-router-dom` 7.18.7, Vite 7.3.8 et `@vitejs/plugin-react` 4.7.0 (pair Vite 7 compatible). `npm audit` et `npm audit --omit=dev` après mise à jour : **0 vulnérabilité** ; aucun `npm audit fix --force` exécuté.
- `npm run build` après mise à jour : **PASS**, Vite 7.3.8, 51 modules. Le test d'intégration complet a aussi rebâti le frontend.
- n8n reste désactivé (`N8N_WEBHOOK_URL` vide) ; aucun webhook, workflow Cloud, push ou déploiement n'a été déclenché.

## 6. Lancement local et état des fichiers

`.\scripts\start_all.ps1` est le lanceur principal ; `.\scripts\start-local.ps1` reste conservé comme alternative. Les artefacts TypeScript/Vite (`*.tsbuildinfo`, `vite.config.js`, `vite.config.d.ts`) sont conservés sur disque et exclus de Git via `.gitignore`. Les scripts de démarrage et d'intégration ainsi que les changements de code/docs sont inclus dans la finalisation locale ; aucun push ni déploiement n'est autorisé.
