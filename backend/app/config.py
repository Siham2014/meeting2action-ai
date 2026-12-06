"""Configuration de MEETING2ACTION AI (backend).

Toutes les valeurs sont lues depuis l'environnement (ou un fichier ``.env``
local, s'il existe). Aucune clé API externe n'est requise pour démarrer.
"""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


def _load_dotenv(path: Path) -> None:
    """Charge un fichier ``.env`` minimal sans dépendance externe.

    Les variables déjà définies dans l'environnement priment sur le fichier.
    """
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def _csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings:
    """Paramètres d'exécution du backend."""

    def __init__(self) -> None:
        _load_dotenv(BACKEND_DIR / ".env")

        self.app_name = "MEETING2ACTION AI — Backend"
        self.version = "0.1.0"

        # Base SQLite locale (aucune base externe requise).
        default_db = f"sqlite:///{(BACKEND_DIR / 'data' / 'meeting2action-app.db').as_posix()}"
        self.database_url = os.environ.get("DATABASE_URL", default_db)

        # CORS : origines explicites, jamais de wildcard en production.
        raw_origins = os.environ.get("CORS_ORIGINS", "")
        self.cors_origins = _csv(raw_origins) if raw_origins else list(DEFAULT_CORS_ORIGINS)

        # Émission facultative des événements n8n : désactivée par défaut.
        self.n8n_webhook_url = os.environ.get("N8N_WEBHOOK_URL", "").strip() or None
        self.n8n_webhook_token = os.environ.get("N8N_WEBHOOK_TOKEN", "").strip()
        self.n8n_webhook_header_name = (
            os.environ.get(
                "N8N_WEBHOOK_HEADER_NAME", "X-M2A-Webhook-Token"
            ).strip()
            or "X-M2A-Webhook-Token"
        )
        try:
            self.n8n_timeout_seconds = float(os.environ.get("N8N_TIMEOUT_SECONDS", "2"))
        except ValueError:
            self.n8n_timeout_seconds = 2.0

        # Mode démonstration : rôle par défaut si l'en-tête ``X-Demo-Role``
        # est absent. Ce mécanisme ne remplace PAS une authentification de
        # production (voir ``app/roles.py``).
        self.demo_default_role = os.environ.get("DEMO_DEFAULT_ROLE", "organizer").strip() or "organizer"

        # --- Extraction LLM (facultatif) ----------------------------------
        # EXTRACTION_MODE : "rules" (défaut, hors ligne, aucune clé requise)
        #                 : "llm"  (nécessite un fournisseur configuré).
        self.extraction_mode = os.environ.get("EXTRACTION_MODE", "rules").strip().lower()

        # Fournisseur LLM : "stub" (défaut, aucun appel réseau) ou "ollama".
        self.llm_provider = os.environ.get("LLM_PROVIDER", "stub").strip().lower()

        # Modèle Ollama (référence : qwen2.5:1.5b-instruct, adapté aux
        # configurations légères telles que 8 Go de RAM / GPU intégré).
        # Aucun téléchargement automatique : le modèle doit être présent
        # sur l'instance Ollama cible (ex. ``ollama pull qwen2.5:1.5b-instruct``).
        self.llm_model = os.environ.get("LLM_MODEL", "qwen2.5:1.5b-instruct").strip()

        # URL de l'instance Ollama locale (défaut : http://localhost:11434).
        self.llm_base_url = os.environ.get("LLM_BASE_URL", "http://localhost:11434").strip().rstrip("/")

        # Clé API optionnelle (Ollama local n'en nécessite généralement pas).
        self.llm_api_key = os.environ.get("LLM_API_KEY", "").strip() or None

        # Timeout des appels Ollama (secondes).
        try:
            self.llm_timeout_seconds = float(os.environ.get("LLM_TIMEOUT_SECONDS", "30"))
        except ValueError:
            self.llm_timeout_seconds = 30.0


settings = Settings()
