# STATUS_BACKEND — MEETING2ACTION AI (agent OpenCode, branche `feature/backend`)

**Date :** 2026-12-06 · **Périmètre :** uniquement `backend/` · **État :** livré, revérifié et corrigé (140 tests verts + API testée en réel le 2026-12-06).

---

## 1. Ce qui a été livré

```
backend/
├── app/
│   ├── main.py              # app FastAPI, CORS, lifespan, /docs OpenAPI
│   ├── config.py            # env (.env facultatif), aucun secret requis
│   ├── database.py          # SQLAlchemy 2.0 + SQLite locale, session par requête
│   ├── models.py            # Meeting, Proposal, Action, HistoryEvent
│   ├── schemas.py           # Pydantic : validation + dates/horodatages normalisés
│   ├── enums.py             # statuts, rôles, types d'événements
│   ├── transitions.py       # machine à états des actions (409 sinon)
│   ├── roles.py             # rôles du mode démonstration (X-Demo-Role)
│   ├── extraction.py        # extraction DÉTERMINISTE simulée (sans LLM)
│   ├── services.py          # cycle métier + journalisation + émission n8n
│   ├── events.py            # webhook n8n facultatif + faux transport de test
│   ├── errors.py            # handlers HTTP → {"detail": "..."}
│   ├── deps.py              # chargement entité ou 404
│   └── routers/             # health, meetings, proposals, actions, dashboard
├── tests/                   # 140 tests pytest (13 fichiers + helpers/conftest)
├── demo/
│   ├── transcription_demo.txt   # transcription fictive 15 minutes
│   └── seed_demo.py             # jeu de démo complet, idempotent
├── scripts/
│   ├── verify_api.ps1       # vérification HTTP réelle (27 contrôles)
│   ├── check_db.py          # contrôle de la base SQLite réelle
│   └── check_cors.py        # contrôle CORS réel (preflight + origines)
├── .env.example             # variables d'environnement documentées
├── requirements.txt         # fastapi, uvicorn, sqlalchemy, pydantic, httpx, pytest
└── pytest.ini
```

Aucun fichier hors `backend/` n'a été modifié (contrat, frontend, n8n et statut central intacts).

---

## 2. Commandes PowerShell (exécutées telles quelles, depuis `backend/`)

```powershell
# 1) Environnement virtuel + dépendances
cd C:\Users\pc\Desktop\meeting2action-backend\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2) Tests
.\.venv\Scripts\python.exe -m pytest            # ou : .\.venv\Scripts\python.exe -m pytest -v

# 3) Serveur
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
#    documentation : http://127.0.0.1:8000/docs

# 4) Jeu de démonstration (base locale, idempotent)
.\.venv\Scripts\python.exe .\demo\seed_demo.py

# 5) Vérification HTTP réelle (27 contrôles) — dans un 2e terminal
.\scripts\verify_api.ps1 -BaseUri http://127.0.0.1:8000

# 6) Contrôles ciblés (serveur lancé pour CORS, base fermée sinon)
.\.venv\Scripts\python.exe .\scripts\check_db.py
.\.venv\Scripts\python.exe .\scripts\check_cors.py http://127.0.0.1:8000
```

Copier `.env.example` vers `.env` est **facultatif** : le backend démarre sans lui.

---

## 3. Résultats réellement exécutés

### 3.1 Tests pytest — `140 passed` (aucun échec, relevé du 2026-12-06)

| Fichier | Tests | Couvre |
|---|---:|---|
| `test_health.py` | 5 | `/api/health`, `/docs`, OpenAPI (14 routes), CORS (origine acceptée/refusée), 404 |
| `test_meetings.py` | 7 | création, normalisation participants, listing, détail, 404, viewer |
| `test_extraction.py` | 11 | 4 propositions, extraits sources, aucun responsable/échéance inventé, ambiguïtés, idempotence, déterminisme |
| `test_proposals.py` | 16 | édition, approbation → action `TODO`, rejet motivé, 409 (double approbation, rejet après approbation…), 403 |
| `test_action_lifecycle.py` | 15 | transitions valides/invalides, soumission, rejet pour correction, approbation finale, état terminal, rôles |
| `test_history.py` | 8 | acteurs, anciens/nouveaux statuts, motifs, ordre, UTC, filtres |
| `test_dashboard.py` | 3 | compteurs et retards |
| `test_roles.py` | 8 | organizer/collaborator/viewer, défaut, en-tête, 400 rôle inconnu |
| `test_events.py` | 7 | désactivé par défaut, forme du payload, types autorisés, panne n8n non bloquante |
| `test_acceptance_cycle.py` | 2 | **critère d'acceptation : cycle complet proposition → validation → tâche → réalisation → validation finale** |
| `test_contract_compliance.py` | 19 | **conformité au contrat lue depuis `docs/API_CONTRACT.md`** : 14 routes présentes, aucune route non déclarée, champs des modèles partagés, énumérations, corps de requête, `{"status":"ok"}` |
| `test_schema_sqlite.py` | 8 | **schéma SQLite réel** : tables/colonnes, PK, FK, NOT NULL, index, `integrity_check`, suppression en cascade |
| `test_transition_matrix.py` | 31 | **matrice exhaustive 5 statuts × 6 opérations = 30 cas** : 7 transitions autorisées (200 + statut attendu), 23 refusées (409 + détail + état inchangé) |
| **Total** | **140** | |

Commande réelle : `.\.venv\Scripts\python.exe -m pytest` → `140 passed, 1 warning in 22.53s`.
Le warning est une dépréciation amont (`starlette.testclient` suggère `httpx2`) : sans impact.

### 3.2 API réelle (uvicorn + `scripts/verify_api.ps1`) — **27/27 OK** (relancé le 2026-12-06)

```
[OK] GET /api/health, /docs, /openapi.json (14 routes dont /api/history)
[OK] POST /api/meetings, GET /api/meetings, GET /api/meetings/{id}   (UTF-8 vérifié octet par octet)
[OK] POST .../extract → 4 propositions, 2 « à clarifier », extract idempotent
[OK] POST .../approve → action TODO (Sara, échéance 2026-12-09)
[OK] POST .../reject  → REJECTED
[OK] TODO → IN_PROGRESS ; transition interdite → 409 avec message clair
[OK] submit → IN_REVIEW ; request_changes sans commentaire → 422 ; request_changes → IN_PROGRESS
[OK] resoumission → IN_REVIEW ; approve → APPROVED ; APPROVED → 409 « terminal »
[OK] GET .../history → 6 événements (created > status_changed > submitted >
    changes_requested > submitted > approved), horodatages UTC « Z »
[OK] GET /api/history, GET /api/dashboard
[OK] viewer → 403 ; rôle inconnu → 400 ; date invalide → 422 ; inconnu → 404 avec detail
RESULTAT: toutes les verifications HTTP sont OK
```

### 3.3 Jeu de démonstration (`demo/seed_demo.py`)

```
1. Réunion créée            : f0eb90cb-…
2. Propositions extraites   : 4
   - Finaliser les maquettes pour le 9 décembre 2026
   - Envisager de rédiger les tests du module de validation [À CLARIFIER]
   - Vérifier les accès à l'espace de démonstration [À CLARIFIER]
   - Reporter la démonstration interne à une date ultérieure
3. Proposition approuvée    : action … (TODO)
4. Proposition ambiguë rejetée avec motif
5. Cycle TODO → IN_PROGRESS → IN_REVIEW → APPROVED
6. Deuxième action en BLOCKED (pour le tableau de bord)
7. Tableau de bord          : {'total_actions': 2, 'in_review': 0, 'blocked': 1, 'approved': 1, 'overdue': 0}
8. Historique de l'action   : 4 événements
--- relance ---  « Jeu de démonstration déjà présent — rien à faire. » (idempotent)
```

### 3.4 Revérification du 2026-12-06 (contrôle croisé contrat / schéma / transitions)

**Contrôle croisé contrat ↔ OpenAPI** (`tests/test_contract_compliance.py`, 19 tests) : le fichier
`docs/API_CONTRACT.md` est lu pendant les tests — les 14 routes y sont toutes implémentées, aucune route
`/api/*` non déclarée n'existe (hors `GET /api/history`, addition assumée), les champs de `Proposal`,
`Action` et `HistoryEvent`, les énumérations (résolution des `$ref` OpenAPI) et tous les corps de requête
du contrat sont vérifiés.

**Schéma SQLite réel** (`tests/test_schema_sqlite.py`, 8 tests) : 4 tables, colonnes et types, clés
primaires (`history_events.seq` pour l'ordre), 5 clés étrangères, contraintes `NOT NULL` (aucun
responsable/échéance obligatoire inventé), index de lookup, `PRAGMA integrity_check = ok`,
`foreign_key_check` vide.

**Matrice de transitions exhaustive** (`tests/test_transition_matrix.py`, 31 tests) : les 30 combinaisons
état × opération sont testées — 7 autorisées vérifient le statut final, 23 refusées vérifient le `409`,
son détail et le fait que l'état soit **strictement inchangé**.

**Erreur réelle trouvée et corrigée :** supprimer une réunion laissait un événement d'historique orphelin
(`meeting_created`, qui ne porte ni `action_id` ni `proposal_id`) : `history_events.meeting_id` n'a pas de
clé étrangère en base. Corrigé côté ORM dans `app/models.py` par la relation
`Meeting.history` (`cascade="all, delete-orphan"`) ; le test `test_deleting_a_meeting_cascades` le verrouille.

---

## 4. Contrat API couvert

| Route | Statut |
|---|---|
| `GET /api/health` | ✅ `{ "status": "ok" }` |
| `POST /api/meetings`, `GET /api/meetings`, `GET /api/meetings/{id}` | ✅ (`{ "items": [...] }` pour le listing) |
| `POST /api/meetings/{id}/extract` | ✅ déterministe, idempotent |
| `PATCH /api/proposals/{id}` | ✅ `text`, `assignee`, `due_date`, `source_quote` |
| `POST /api/proposals/{id}/approve` / `/reject` | ✅ approbation **explicite** obligatoire |
| `GET /api/meetings/{id}/actions` | ✅ |
| `PATCH /api/actions/{id}/status`, `POST .../submit`, `POST .../review` | ✅ |
| `GET /api/actions/{id}/history` | ✅ |
| `GET /api/dashboard` | ✅ `total_actions, in_review, blocked, approved, overdue` |
| `GET /api/history` | ➕ **addition non contractuelle** : journal global filtrable (`meeting_id`, `action_id`, `proposal_id`, `limit`) — le contrat n'a pas été modifié |

Erreurs : `403` (droits), `404` / `409` / `422` avec `{ "detail": "…" }`, `500` journalisé.
Dates : échéances en `YYYY-MM-DD`, horodatages ISO 8601 **UTC** (`…Z`), jamais d'heure locale naïve.

### 4.1 Points d'intégration React

- **CORS** : origines lues dans `CORS_ORIGINS` (aucun wildcard) ; le preflight `OPTIONS` est géré par FastAPI — testé (`test_health.py`).
- **Listes** : `GET /api/meetings`, `GET /api/meetings/{id}/actions`, `GET /api/actions/{id}/history`, `GET /api/history` renvoient tous `{ "items": [...] }` (jamais un tableau brut).
- **Pas de `GET /api/actions/{id}`** : l'état courant d'une action se lit via `GET /api/meetings/{id}/actions` (voir limite 6).
- **Rôles démo** : en-tête `X-Demo-Role: organizer | collaborator | viewer` sur chaque appel (défaut `organizer`) ; rôle inconnu → `400`, rôle insuffisant → `403`.
- **Dates** : échéances `YYYY-MM-DD` (à traiter comme une date locale), horodatages ISO 8601 terminés par `Z` (déjà UTC — ne pas re-localiser).
- **Erreurs** : lire `detail` de la réponse ; `409` = transition interdite (ne pas réessayer), `422` = champ invalide (dont `request_changes` sans commentaire), `404` = ressource inconnue.

### 4.2 Points d'intégration n8n

- `N8N_WEBHOOK_URL` **vide par défaut** : aucun appel réseau tant qu'elle n'est pas renseignée ; aucune clé nécessaire pour la démo.
- Authentification Header Auth facultative : `N8N_WEBHOOK_TOKEN` (vide par défaut) est envoyé dans `N8N_WEBHOOK_HEADER_NAME` (`X-M2A-Webhook-Token` par défaut) uniquement si le jeton est renseigné. Le jeton ne figure ni dans le payload ni dans les journaux ; le conserver dans la configuration locale/secrète, jamais dans Git.
- Payload conforme au contrat : `event_id` (UUID), `event_type` ∈ `action.created | action.submitted | action.approved | action.blocked`, `occurred_at` (UTC `…Z`), `meeting_id`, `action_id`, `title`, `assignee`, `due_date` (`events.build_payload`).
- Émission **asynchrone et jamais bloquante** : fil détaché, timeout 2 s, échec journalisé en `WARNING` (`test_events.py`).
- L'import du workflow dans `n8n/workflows/` et l'activation du webhook restent soumis à validation humaine — **aucun déploiement distant effectué**.

---

## 5. Règles métier

- **Une proposition n'est pas une tâche** : elle ne devient action qu'après `POST /approve` (et un assigné doit être connu ou fourni — sinon `422`, on n'invente jamais de responsable).
- Transitions : `TODO → IN_PROGRESS|BLOCKED`, `IN_PROGRESS → BLOCKED`, `BLOCKED → IN_PROGRESS` ;
  `IN_PROGRESS → IN_REVIEW` uniquement via `/submit` ; `IN_REVIEW → APPROVED|IN_PROGRESS` uniquement via `/review` ;
  `APPROVED` **terminal**. Toute autre tentative → `409`.
- `request_changes` **exige un commentaire** (`422`) et renvoie en `IN_PROGRESS`.
- Chaque changement journalise : `actor`, `timestamp`, `old_status`, `new_status`, `comment` (motif), + `meeting_id`/`proposal_id`.

---

## 6. Extraction déterministe (sans LLM, sans clé)

Règles : lexique de verbes d'action + amorces impersonnelles, participants nommés dans la phrase,
dates **explicites uniquement** (ISO, `9 décembre 2026`, `09/12/2026`).

- Jamais de responsable inventé : assigné = participant nommé dans la phrase (sinon `null`).
- Jamais d'échéance inventée : « vendredi », « semaine prochaine », « date ultérieure » → `null`.
- `needs_clarification` : marqueurs d'ambiguïté (« ambiguë », « à confirmer »…) ou ton hypothétique (« envisage »), ou plusieurs personnes nommées.
- Idempotent : relancer `/extract` ne crée pas de doublon. Déterministe : même texte → mêmes propositions.

Un LLM/JEV pourra être ajouté **plus tard en connecteur facultatif** via configuration ; aucune dépendance aujourd'hui.

---

## 7. ⚠️ Limites connues (à ne pas masquer)

1. **Rôles = démonstration, pas de l'authentification.** En-tête `X-Demo-Role: organizer|collaborator|viewer`
   (défaut `organizer`, variable `DEMO_DEFAULT_ROLE`). Ni mot de passe, ni jeton, ni session :
   **à remplacer par une vraie authentification en production** (documenté dans l'OpenAPI, `app/roles.py`, `.env.example`).
2. **n8n désactivé par défaut** (`N8N_WEBHOOK_URL` vide) : aucun appel réseau. Authentification Header Auth facultative
   (`N8N_WEBHOOK_TOKEN`, `N8N_WEBHOOK_HEADER_NAME`) ; le jeton n'est jamais journalisé. Émission asynchrone (fil détaché,
   timeout 2 s), échec journalisé en `WARNING` et **jamais bloquant** ; faux transport `FakeTransport` pour les tests.
   Aucun workflow n8n n'a été activé — déploiement distant soumis à validation humaine.
3. **SQLite locale** (`backend/data/meeting2action.db`, ignorée par git) : un seul processus d'écriture ;
   pas de concurrence multi-serveurs, pas de migration Alembic (schéma créé au démarrage).
4. **Dates relatives non interprétées** (volontairement) : seules les dates explicites deviennent des échéances.
5. **Extraction par règles** : elle vise la démo de 15 minutes ; un vocabulaire hors lexique ne serait pas détecté
   (borné à 10 propositions par transcription).
6. **Pas de `GET /api/actions/{id}`** dans le contrat : l'état courant se lit via
   `GET /api/meetings/{id}/actions` (le front doit s'appuyer là-dessus).
7. **Pas d'authentification de session** : chaque appel porte son rôle/acteur dans l'en-tête ou le corps.
8. Windows : console en cp1252 — les accents s'affichent mal dans PowerShell, mais les données sont en UTF-8
   (vérifié octet par octet par `verify_api.ps1` et par les tests pytest).

---

## 8. Bilan d'intégration finale (2026-12-06)

Contrôle des 9 points demandé pour l'intégration, exécuté sur `feature/backend`
(aucune modification hors `backend/`, aucun merge, aucun push, aucun déploiement) :

| # | Point | Vérification exécutée | Résultat |
|---|---|---|---|
| 1 | Routes FastAPI du contrat | `test_contract_compliance.py` (lit `docs/API_CONTRACT.md`) + dump OpenAPI | ✅ 14/14 routes du contrat + `GET /api/history` = 15 routes, aucune route non déclarée |
| 2 | Persistance SQLite et modèles | `test_schema_sqlite.py` + `scripts/check_db.py` sur la base réelle | ✅ 4 tables, `integrity_check=ok`, `foreign_key_check` vide, `seq` unique, données de démo présentes (2 réunions, 8 propositions, 2 actions, 26 événements) |
| 3 | Cycle métier et validation humaine | `test_action_lifecycle.py`, `test_acceptance_cycle.py`, `test_transition_matrix.py` (30 cas) | ✅ proposition → **approbation humaine** → tâche → réalisation → revue ; `409` sur toute transition hors graphe ; `APPROVED` terminal ; `request_changes` exige un commentaire |
| 4 | Tests pytest | `.\.venv\Scripts\python.exe -m pytest` | ✅ **140 passed, 0 échec** (1 warning de dépréciation amont sans impact) |
| 5 | Démarrage réel du serveur | uvicorn `app.main:app` sur le port 8010 | ✅ démarrage propre, `/docs` et `/openapi.json` servis, `n8n webhook disabled` journalisé |
| 6 | Comportement de l'API en HTTP | `scripts/verify_api.ps1` | ✅ **27/27 contrôles** (CRUD, extraction, transitions, rôles, erreurs 400/403/404/409/422, UTF-8, horodatages UTC) |
| 7 | CORS pour le front React | `scripts/check_cors.py` + `test_health.py` | ✅ preflight `OPTIONS` → 200, `access-control-allow-origin` = origine Vite, `X-Demo-Role` accepté en préflight, origine inconnue **refusée** (aucun wildcard) |
| 8 | Événements n8n sans notification réelle | `test_events.py` + log du serveur | ✅ `N8N_WEBHOOK_URL` vide par défaut → **aucun appel réseau** ; payload conforme au contrat (`event_type` parmi les 4 autorisés) ; échec non bloquant ; aucun workflow activé |
| 9 | Documentation et commandes | ce fichier `STATUS_BACKEND.md` | ✅ commandes de démarrage, résultats réels, limites connues et points d'intégration React/n8n documentés |

**Échecs : aucun** sur les 9 points.

### Reste pour l'intégration (hors périmètre backend)

1. **Frontend** : pointer Vite sur l'URL du backend (`uvicorn … --port 8000`), conserver l'en-tête
   `X-Demo-Role` par appel, lire les listes sous forme `{ "items": [...] }` et l'état des actions via
   `GET /api/meetings/{id}/actions` (pas de `GET /api/actions/{id}`).
2. **n8n** : importer le workflow sur `feature/n8n` (3b0ffd4) dans n8n Cloud/local, puis renseigner
   `N8N_WEBHOOK_URL` en environnement de démonstration — **activation soumise à validation humaine** ;
   tant que la variable est vide, zéro notification.
3. **Production** : remplacer les rôles démo `X-Demo-Role` par une vraie authentification (voir limites 1 et 7).

---

## 9. Journal

| Date | Agent | Action | Résultat vérifié |
|---|---|---|---|
| 2026-12-05 | OpenCode | Implémentation complète du backend (routes, règles, extraction, historique, n8n, rôles) | `pytest` → **82 passed** |
| 2026-12-05 | OpenCode | Création `.venv`, installation `requirements.txt` | FastAPI 0.165.2, SQLAlchemy 2.1.10, pydantic 2.14.4, pytest 9.2.0 |
| 2026-12-05 | OpenCode | Lancement uvicorn + `scripts/verify_api.ps1` | **27/27 contrôles HTTP OK** |
| 2026-12-05 | OpenCode | `demo/seed_demo.py` exécuté puis relancé | cycle complet + idempotence OK |
| 2026-12-05 | OpenCode | Commit `backend/` uniquement | `feat(backend): add meeting action lifecycle API` |
| 2026-12-06 | OpenCode | Revérification : conformité au contrat, schéma SQLite, matrice exhaustive des transitions (3 fichiers, 58 tests ajoutés) | `pytest` → **140 passed** |
| 2026-12-06 | OpenCode | Correction : événement d'historique orphelin après suppression d'une réunion (relation `Meeting.history` en cascade) | `test_deleting_a_meeting_cascades` vert |
| 2026-12-06 | OpenCode | Relance uvicorn + `scripts/verify_api.ps1` | **27/27 contrôles HTTP OK** |
| 2026-12-06 | OpenCode | Mise à jour `STATUS_BACKEND.md` + commit de revérification sur `feature/backend` | working tree propre après commit |
| 2026-12-06 | OpenCode | Bilan d'intégration finale : 9 points (routes, SQLite, cycle, tests, serveur HTTP, CORS, n8n, doc) | 140 passed, 27/27 HTTP, 5/5 CORS, 0 échec — `scripts/check_db.py` et `check_cors.py` ajoutés |
| 2026-12-06 | Copilot | Fiabilisation extraction LLM sur `feature/llm-reliability` | `pytest` : 178 passed ; Ollama Qwen 2.5 1.5B : 8 répétitions, précision 1.000, rappel 1.000 |
| 2026-12-06 | Antigravity | Support Header Auth n8n (`N8N_WEBHOOK_TOKEN`, `N8N_WEBHOOK_HEADER_NAME`) sur `feature/n8n-auth` | `pytest` : 184 passed (dont 13 tests `test_events.py` avec transport HTTP simulé) ; aucun secret commité ; bases SQLite préservées |

**Blocages rencontrés et corrigés :** insertions d'historique avant leurs entités (ordre des `INSERT` réglé par `flush`) ;
`GET /api/meetings` renvoyait une liste au lieu de `{ "items": [...] }` ; `ConflictError`/`RoleError` sans signature propre ;
encodage console du script de seed (UTF-8 reconfiguré) ; décodage Latin-1 de PowerShell 5.1 sur les réponses JSON (UTF-8 explicite) ;
événements d'historique orphelins après suppression d'une réunion (cascade `Meeting.history`, 2026-12-06).

**Intégration Copilot locale (2026-12-06) :** frontend React connecté et validé sur FastAPI ; `pytest` 140 passed, vérifications HTTP 27/27, CORS 5/5 et scénario Chromium terminé. Les codes négatifs vérifiés sont 400, 403, 404, 409 et 422. `GET /health` n'est pas une route contractuelle ; tous les contrôles utilisent `GET /api/health`. n8n reste désactivé et aucune URL distante n'est configurée.

**Fiabilité LLM (2026-12-06, `feature/llm-reliability`) :** génération Ollama fixée à `temperature=0` et `seed=42` ; prompt exhaustif illustré ; fusion avec l'extracteur à règles, avec `needs_clarification=true` pour toute proposition détectée uniquement par règles. Les citations, négations et responsables sont validés, et les propositions sont dédoublonnées. Validation sur bases SQLite temporaires : `pytest` **178 passed** (un avertissement de dépréciation amont) ; test réel Ollama/Qwen répété **8 fois**, **16/16** actions attendues retrouvées sans faux positif (précision **1.000**, rappel **1.000**). Le mode `rules` par défaut, le schéma SQLite, React et n8n n'ont pas été modifiés.
