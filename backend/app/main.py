"""Application FastAPI du backend MEETING2ACTION AI.

- documentation OpenAPI auto-générée sur ``/docs`` et ``/openapi.json`` ;
- CORS limité aux origines front configurées (jamais de wildcard) ;
- démarrage sans clé API externe ni service tiers (SQLite locale).

⚠️ Les rôles utilisés ici (``X-Demo-Role``) sont un dispositif de
**démonstration** : ils illustrent la séparation des droits mais ne
remplacent pas une authentification de production.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .errors import register_exception_handlers
from .routers import actions, dashboard, health, live, meetings, proposals, team

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("meeting2action")
logging.getLogger("httpx").setLevel(logging.WARNING)

DESCRIPTION = """
MEETING2ACTION AI — API du MVP « réunion → propositions → validation humaine
→ actions → suivi → contrôle final ».

**Autorité fonctionnelle :** une décision n'est jamais exécutée
automatiquement ; une proposition n'est validée qu'après approbation
explicite d'un organisateur, et une réalisation qu'après revue finale.

### Rôles du mode démonstration
Passez l'en-tête `X-Demo-Role: organizer | collaborator | viewer`
(défaut `organizer`, configurable via `DEMO_DEFAULT_ROLE`) :

* `organizer` — crée les réunions, extrait, édite/approuve/rejette les
  propositions, effectue la revue finale ;
* `collaborator` — fait avancer ses actions et soumet ses réalisations ;
* `viewer` — lecture seule (jury).

**Ce mécanisme ne remplace PAS une authentification de production** : ni
mot de passe, ni jeton, ni session. En production, le remplacer par une
vraie authentification (OIDC/JWT) en conservant les mêmes dépendances de
route.
"""

TAGS_METADATA = [
    {"name": "system", "description": "Sonde de santé."},
    {"name": "meetings", "description": "Réunions et extraction de propositions."},
    {"name": "proposals", "description": "Validation humaine des propositions."},
    {"name": "actions", "description": "Cycle de vie des actions et historique."},
    {"name": "dashboard", "description": "Synthèse et traçabilité (jury)."},
    {"name": "live", "description": "Réunion en direct : transcription, détection, agent."},
    {"name": "team", "description": "Participants, revue finale, notifications e-mail (n8n)."},
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.serverless:
        yield
        return
    init_db()
    if settings.seed_demo_data:
        # Déploiement public : base vide → jeu de démonstration fictif
        # (idempotent ; aucune base locale n'est concernée).
        from .database import SessionLocal
        from .seed import seed_demo_if_needed

        with SessionLocal() as session:
            seed_demo_if_needed(session)
    if settings.n8n_webhook_url:
        logger.info("n8n webhook enabled")
    else:
        logger.info("n8n webhook disabled (N8N_WEBHOOK_URL not set)")
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description=DESCRIPTION,
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
)

if settings.serverless:
    from .workspace import workspace_request

    app.middleware("http")(workspace_request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
)

register_exception_handlers(app)

for router_module in (health, meetings, proposals, actions, dashboard, live, team):
    app.include_router(router_module.router)
