# STATUS_BACKEND — MEETING2ACTION AI (agent OpenCode, branche `feature/backend`)

**Date :** 2026-12-05 · **Périmètre :** uniquement `backend/` · **État :** livré et vérifié (tests verts + API testée en réel).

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
├── tests/                   # 82 tests pytest (10 fichiers)
├── demo/
│   ├── transcription_demo.txt   # transcription fictive 15 minutes
│   └── seed_demo.py             # jeu de démo complet, idempotent
├── scripts/verify_api.ps1   # vérification HTTP réelle (27 contrôles)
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
```

Copier `.env.example` vers `.env` est **facultatif** : le backend démarre sans lui.

---

## 3. Résultats réellement exécutés

### 3.1 Tests pytest — `82 passed` (aucun échec)

| Fichier | Tests | Couvre |
|---|---:|---|
| `test_health.py` | 5 | `/api/health`, `/docs`, OpenAPI (13 routes contrat), CORS, 404 |
| `test_meetings.py` | 7 | création, normalisation participants, listing, détail, 404, viewer |
| `test_extraction.py` | 11 | 4 propositions, extraits sources, aucun responsable/échéance inventé, ambiguïtés, idempotence, déterminisme |
| `test_proposals.py` | 16 | édition, approbation → action `TODO`, rejet motivé, 409 (double approbation, rejet après approbation…), 403 |
| `test_action_lifecycle.py` | 15 | transitions valides/invalides, soumission, rejet pour correction, approbation finale, état terminal, rôles |
| `test_history.py` | 8 | acteurs, anciens/nouveaux statuts, motifs, ordre, UTC, filtres |
| `test_dashboard.py` | 3 | compteurs et retards |
| `test_roles.py` | 8 | organizer/collaborator/viewer, défaut, en-tête, 400 rôle inconnu |
| `test_events.py` | 7 | désactivé par défaut, forme du payload, types autorisés, panne n8n non bloquante |
| `test_acceptance_cycle.py` | 2 | **critère d'acceptation : cycle complet proposition → validation → tâche → réalisation → validation finale** |
| **Total** | **82** | |

Commande réelle : `.\.venv\Scripts\python.exe -m pytest` → `82 passed, 1 warning in 21.11s`.
Le warning est une dépréciation amont (`starlette.testclient` suggère `httpx2`) : sans impact.

### 3.2 API réelle (uvicorn + `scripts/verify_api.ps1`) — **27/27 OK**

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
2. **n8n désactivé par défaut** (`N8N_WEBHOOK_URL` vide) : aucun appel réseau. Émission asynchrone (fil détaché,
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

## 8. Journal

| Date | Agent | Action | Résultat vérifié |
|---|---|---|---|
| 2026-12-05 | OpenCode | Implémentation complète du backend (routes, règles, extraction, historique, n8n, rôles) | `pytest` → **82 passed** |
| 2026-12-05 | OpenCode | Création `.venv`, installation `requirements.txt` | FastAPI 0.165.2, SQLAlchemy 2.1.10, pydantic 2.14.4, pytest 9.2.0 |
| 2026-12-05 | OpenCode | Lancement uvicorn + `scripts/verify_api.ps1` | **27/27 contrôles HTTP OK** |
| 2026-12-05 | OpenCode | `demo/seed_demo.py` exécuté puis relancé | cycle complet + idempotence OK |
| 2026-12-05 | OpenCode | Commit `backend/` uniquement | `feat(backend): add meeting action lifecycle API` |

**Blocages rencontrés et corrigés :** insertions d'historique avant leurs entités (ordre des `INSERT` réglé par `flush`) ;
`GET /api/meetings` renvoyait une liste au lieu de `{ "items": [...] }` ; `ConflictError`/`RoleError` sans signature propre ;
encodage console du script de seed (UTF-8 reconfiguré) ; décodage Latin-1 de PowerShell 5.1 sur les réponses JSON (UTF-8 explicite).

**Prochain pas (hors périmètre backend) :** intégration par Copilot — brancher le frontend sur ce contrat, puis importer le
workflow n8n (après validation humaine) avec `N8N_WEBHOOK_URL` renseigné en environnement de démonstration.
