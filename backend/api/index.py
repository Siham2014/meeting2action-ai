"""Point d'entrée serverless Vercel (runtime Python) pour l'API FastAPI.

Le projet est déployé depuis ``backend/`` : ce fichier place la racine du
backend sur ``sys.path`` puis expose ``app`` — le runtime Vercel détecte
l'application ASGI (FastAPI) et route toutes les requêtes du domaine vers
``/api/*`` du contrat existant, inchangé.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app  # noqa: E402
