# MEETING2ACTION AI — PROJECT_STATUS

**Dernière mise à jour :** 2026-12-19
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
- `scripts\verify_api_isolated.ps1` : **27/27 contrôles PASS** sur une base SQLite temporaire. Les cas négatifs attendent 400 (rôle inconnu), 403 (viewer sans droit d'écriture), 404 (réunion inconnue), 409 (transition invalide/état terminal) et 422 (date invalide/commentaire requis). Le script bas niveau `backend\scripts\verify_api.ps1` requiert désormais un `-BaseUri` et `-AllowWritesToTarget` explicites.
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

## 7. Provenance des données et séparation SQLite

### État avant séparation (lecture seule, 2026-12-06)

- `backend/data/meeting2action.db` contenait 13 réunions, 42 propositions, 10 actions et 105 événements. Les titres se répartissaient en 4 « Verification API - reunion 15 minutes », 4 « Réunion projet Alpha - Lancement (15 min) », 4 variantes « Réunion de pilotage - module d’innovation (15 min) » et 1 réunion de l'exemple courant.
- Les quatre réunions « Verification API » correspondent au titre codé dans `backend/scripts/verify_api.ps1`; elles ont chacune 4 propositions et 1 action. Le script ne nettoie pas sa cible après exécution. La réunion Alpha la plus avancée contient l'action « Sara », liée à une proposition « Sara » provenant de la phrase d'exemple ; les titres répétés sont des lignes distinctes avec UUID différents.
- Le titre exact constant de `backend/demo/seed_demo.py` était absent de cette base. Les quatre titres Alpha correspondent à l'ancien exemple frontend. Les autres provenances sont attribuables aux scénarios de démo/tests par leurs titres et leurs événements, mais le schéma ne stocke aucun champ d'origine : une attribution individuelle certaine n'est pas possible pour toutes les lignes.
- Le dashboard affichait l'API réelle : les 13 réunions, 10 actions et 6 actions approuvées concordaient avec `GET /api/meetings`, `GET /api/dashboard` et SQLite. Les mocks restent dans `frontend/src/api/index.ts` (2 réunions, 4 actions, 1 validée), activables par `VITE_USE_MOCK=true`; ils ne produisaient pas ces valeurs.
- `scripts/test_integration.ps1 -RunLiveApi` isolait déjà sa base dans `%TEMP%` tant que `-BackendUri` n'était pas fourni. À l'inverse, `backend/scripts/verify_api.ps1` écrivait dans le service ciblé, et `start-local.ps1` utilisait le chemin SQLite par défaut. Les tests pytest sont déjà isolés par `backend/tests/conftest.py`.

### Profilage sans toucher aux données historiques

- `backend/data/meeting2action.db` est conservée comme archive historique. Son SHA-256 avant séparation était `925DA092776CA623183CD34569752F70425CCE84597E7C8450CAC9CF8A80F558`.
- `backend/data/meeting2action-app.db` est la nouvelle base utilisateur, vide à sa création. Les lanceurs choisissent explicitement `application` par défaut ou `demo`.
- `backend/data/meeting2action-demo.db` est réservée au seed fictif ; `seed_demo.py` cible cette base et désactive n8n avant d'importer l'application.
- Par défaut, `scripts/test_integration.ps1 -RunLiveApi`, `scripts/verify_api_isolated.ps1` et pytest écrivent uniquement dans des bases temporaires. Cibler un backend existant exige désormais le paramètre explicite `-AllowWritesToTarget`.
- Validation de la séparation : base archive conservée avec 13/42/10/105 lignes ; base application neuve avec 0/0/0/0 ; base demo seedée avec 1 réunion, 4 propositions, 2 actions et 14 événements. `integrity_check=ok` et `foreign_key_check` vide pour les trois bases ; le SHA-256 de l'archive est inchangé.
- Le seed demo relancé une seconde fois n'a pas créé de doublon. Le parcours d'intégration et le vérificateur API isolé ont réussi après création des profils ; les compteurs application et demo n'ont pas changé. Les deux scripts refusent une cible API partagée sans opt-in explicite.
- Aucun schéma de l'archive n'a été migré et aucune réunion ou donnée n'a été supprimée.
- Les seuls profils sélectionnables sont `application` et `demo` ; `archive` désigne la base historique, exclue des lanceurs. Revalidation avant commit : `test_integration.ps1 -RunLiveApi` et `verify_api_isolated.ps1` terminés avec code 0, 140 tests pytest réussis, build Vite réussi, CORS et parcours HTTP métier valides (y compris les cas négatifs 400/403/404/409/422). Les bases SQLite sont ignorées et aucune base n'est suivie par Git.

## Checkpoint - 06/12/2026

- Main : bb91ccc (integration n8n Header Auth)
- Backend : 184 tests reussis
- IA Ollama Qwen 2.5 1.5B : operationnelle
- M2A_ACTION_EVENT : FastAPI vers n8n Cloud valide
- action.created : recu, simulation_only, email_sent=false
- M2A_ACTION_REMINDER : HTTP 200, autres controles restants
- SQLite : application, demo, archive preservees
- Demain : verification complete des reunions, actions, validations et rappels
- Aucun push ni deploiement public


---

## Extension « réunion en temps réel » — branche `feature/realtime-meeting-assistant` (2026-12-17)

Non fusionnée dans `main`, non poussée. Conception : `docs/REALTIME_DESIGN.md` ; démo/limites : `docs/LIVE_DEMO.md`.

### Résultats de vérification (exécutés réellement)

| Contrôle | Résultat |
|---|---|
| Baseline avant modification (`.venv`) | 180 tests backend OK ; `tsc -b` OK ; `validate_workflows.py` PASS |
| Suite backend complète après extension | **242 passed** (180 existants + 62 nouveaux) |
| `n8n/scripts/validate_workflows.py` (workflows existants, inchangés) | PASS |
| `n8n/scripts/validate_real_email_workflow.py` | PASS (graphe, défauts sûrs, 7 scénarios de décision exécutés sous Node) |
| `npx tsc -b` / `vite build` | OK / OK |
| Serveur réel (base temporaire) + `scripts/demo_live_replay.py` | OK : 6 segments, 3 propositions non confirmées, 2 insights, question de l'agent |
| Captures Chrome headless des écrans Live et Revue sur données réelles | rendu conforme au design existant |

### Vérifications réelles complémentaires (2026-12-17, soir)

- **faster-whisper installé et exécuté pour de vrai** : parole française synthétisée (voix Windows Hortense) → transcription correcte
  avec indice de noms ; un bug réel a été trouvé et corrigé (incompatibilité faster-whisper 1.2.1 / PyAV 19 → décodage WAV par numpy).
- **Ollama Qwen 2.5 1.5B exécuté pour de vrai** : 39 s/phrase sur ce poste ; dépassement de délai → repli règles vérifié ; nouveau
  réglage `LIVE_LLM_TIMEOUT_SECONDS`. Mesures dans `docs/LIVE_DEMO.md` §5 bis.
- `npm test` : 5 tests des utilitaires audio (rééchantillonnage, WAV, messages d'erreur micro).

### Non vérifié (nécessite votre machine / vos accès)

- Micro physique dans le navigateur (permissions, niveau, découpage sur silences) : la logique n'a pas pu être exercée sans interaction humaine.
- Envoi d'e-mail réel via n8n Cloud/SMTP : aucun credential disponible, **aucun envoi externe effectué**. Workflow validé localement seulement.
- Synthèse vocale du navigateur (mode voix) : code écrit, non exercé en navigateur automatisé.

### Garanties conservées

Migration additive (aucune table existante modifiée, aucune base supprimée) ; approbation humaine obligatoire ; `simulation_only` par défaut ;
workflows `M2A_ACTION_EVENT*` / `M2A_ACTION_REMINDER` inchangés ; extraction `rules`/`llm` inchangée.

---

## Checkpoint — 2026-12-19 (reprise après limite d'usage de l'agent précédent)

Branche inchangée : `feature/realtime-meeting-assistant` (non fusionnée dans `main`, non poussée). Aucune architecture,
base SQLite, workflow n8n ou design frontend existant n'a été modifié structurellement.

### Vérifications ré-exécutées ce jour (toutes réelles)

| Contrôle | Résultat |
|---|---|
| Backend pytest complet (`.venv`) | **243 passed** (242 existants + 1 nouveau test de non-régression) |
| Frontend `npm test` | **5 passed** (utilitaires audio) |
| Frontend `npm run build` (`tsc -b && vite build`) | **PASS** (57 modules, gzip JS 87,17 ko) |
| `n8n/scripts/validate_workflows.py` | **PASS** (3 workflows existants inchangés) |
| `n8n/scripts/validate_real_email_workflow.py` | **PASS** (graphe, défauts sûrs, 7 scénarios) |

### Deux défauts réels trouvés et corrigés

1. **Mode voix de l'agent coupé net (frontend).** `useAgentVoice` renvoyait un objet recréé à chaque rendu, et le
   nettoyage d'effet de `LiveRoom` dépendait de cet objet : `speechSynthesis.cancel()` s'exécutait donc à chaque
   re-rendu — or l'indicateur de niveau micro re-rend la salle plusieurs fois par seconde. Résultat : la question de
   l'agent lue à voix haute était annulée dès son début. Correctifs : objet du hook mémoïsé (`useMemo`, `isSpeaking`
   stable via `useCallback`) et annulation uniquement au démontage via une référence.
2. **Perte d'extraits audio par jokers SQL (backend).** Le dédoublonnage des chunks `/live/audio` interpolait le
   `client_id` brut dans un motif `LIKE "<id>%"` : un identifiant contenant `%` ou `_` faisait traiter tout extrait
   au préfixe similaire comme un doublon, en perdant silencieusement la transcription. Correctif : échappement des
   jokers (`escape="\\"`) + test de non-régression
   (`test_audio_client_id_sql_wildcards_do_not_swallow_other_chunks`), qui échoue sur le code antérieur.

### Suivi Git et livrables

- Les correctifs ci-dessus sont commités avec leurs tests ; l'historique existant est conservé.
- Les livrables académiques (`deliverables/` : rapport, présentation, scripts de génération reproductibles) et les
  consignes `prompts/` sont désormais suivis par Git après vérification (aucun secret détecté).
- `references/` (PDF de cours externes, ~8,6 Mo, sous droits tiers) est ignoré par `.gitignore` mais **conservé sur
  disque** ; il alimente les citations du rapport via `deliverables/SOURCES_ET_VALIDATION.md`.

### Reste à faire — nécessite votre décision ou vos accès (non actionnable seul)

- **Micro physique + synthèse vocale dans le navigateur** : validation interactive humaine (déroulé §2 de
  `docs/LIVE_DEMO.md`). La chaîne audio→Whisper et la logique voix (corrigée ce jour) sont couvertes autrement.
- **Envoi d'e-mails réels via n8n** : workflow validé hors ligne ; l'envoi exige vos credentials n8n Cloud/SMTP,
  `M2A_WEBHOOK_TOKEN`, l'interrupteur `REAL_SEND_ENABLED` et votre accord explicite (aucun envoi effectué).
- **Déploiement public / CI** : non demandé, non réalisé ; aucune poussée, aucun déploiement.
- **Placeholders académiques** : noms des membres 2 et 3, encadrant à confirmer, remerciements et logos HD
  (`deliverables/SOURCES_ET_VALIDATION.md` §4).
