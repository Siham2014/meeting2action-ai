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


def _float_env(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


class Settings:
    """Paramètres d'exécution du backend."""

    def __init__(self) -> None:
        _load_dotenv(BACKEND_DIR / ".env")

        self.app_name = "MEETING2ACTION AI — Backend"
        self.version = "0.1.0"

        self.serverless = bool(os.environ.get("VERCEL"))
        default_db = f"sqlite:///{(BACKEND_DIR / 'data' / 'meeting2action-app.db').as_posix()}"
        self.database_url = "sqlite://" if self.serverless else os.environ.get("DATABASE_URL", default_db)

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

        # --- Réunion en direct (STT local, agent, notifications) -----------
        # STT_PROVIDER : "faster-whisper" (local, optionnel) ou "none".
        self.stt_provider = os.environ.get("STT_PROVIDER", "faster-whisper").strip().lower()
        self.stt_model = os.environ.get("STT_MODEL", "base").strip() or "base"
        self.stt_device = os.environ.get("STT_DEVICE", "cpu").strip() or "cpu"
        self.stt_compute_type = os.environ.get("STT_COMPUTE_TYPE", "int8").strip() or "int8"
        self.stt_language = os.environ.get("STT_LANGUAGE", "fr").strip() or "fr"

        # Analyse incrémentale : anti-rebond et volume minimal de texte neuf.
        self.live_analysis_debounce_seconds = _float_env("LIVE_ANALYSIS_DEBOUNCE_SECONDS", 8.0)
        # Délai LLM propre au direct : au-delà, repli immédiat sur les règles.
        self.live_llm_timeout_seconds = _float_env("LIVE_LLM_TIMEOUT_SECONDS", 60.0)
        self.live_analysis_min_chars = int(_float_env("LIVE_ANALYSIS_MIN_CHARS", 60))

        # Notifications : "simulation_only" (défaut) ou "real_email".
        self.notifications_mode = (
            os.environ.get("NOTIFICATIONS_MODE", "simulation_only").strip().lower()
        )
        if self.notifications_mode not in {"simulation_only", "real_email"}:
            self.notifications_mode = "simulation_only"
        # Webhook n8n dédié aux e-mails de réunion (vide = aucun appel réseau).
        self.n8n_notify_webhook_url = os.environ.get("N8N_NOTIFY_WEBHOOK_URL", "").strip() or None
        # Liste blanche (CSV) des destinataires autorisés en mode real_email.
        self.notify_allowed_recipients = [
            item.lower() for item in _csv(os.environ.get("NOTIFY_ALLOWED_RECIPIENTS", ""))
        ]
        self.notify_max_attempts = max(1, int(_float_env("NOTIFY_MAX_ATTEMPTS", 3)))
        self.notify_backoff_seconds = _float_env("NOTIFY_BACKOFF_SECONDS", 1.0)
        self.notify_timeout_seconds = _float_env("NOTIFY_TIMEOUT_SECONDS", 15.0)
        # URL publique du front (liens « voir mes tâches » dans les e-mails).
        self.app_base_url = (
            os.environ.get("APP_BASE_URL", "http://localhost:5173").strip().rstrip("/")
        )

        # Déploiement de démonstration en ligne : si la base est vide au
        # démarrage, un jeu fictif idempotent est créé (voir app/seed.py).
        # Uniquement destiné au runtime serverless ; jamais actif en local.
        self.seed_demo_data = (
            os.environ.get("SEED_DEMO_DATA", "").strip().lower() in {"1", "true", "yes"}
        )

        self.n8n_reminder_url = None
        if self.serverless:
            self.cors_origins = [self.app_base_url] if self.app_base_url.startswith("https://") else []
            self.notifications_mode = "simulation_only"
            self.n8n_notify_webhook_url = None
            self.n8n_webhook_url = None
            # No arbitrary destinations, redirects or unauthenticated fallback.
            instance = os.environ.get("N8N_INSTANCE_URL", "").strip().rstrip("/")
            if instance == "https://siham-alyassoul2004.app.n8n.cloud" and self.n8n_webhook_token:
                self.n8n_webhook_header_name = "X-M2A-Webhook-Token"
                self.n8n_webhook_url = instance + "/webhook/m2a-action-event"
                if os.environ.get("M2A_DEMO_WEBHOOK") == "1":
                    self.n8n_webhook_url += "-demo"
                self.n8n_reminder_url = instance + "/webhook/m2a-action-reminder"
                self.n8n_notify_webhook_url = instance + "/webhook/m2a-meeting-notify"
                self.notify_max_attempts = 1
                self.notify_timeout_seconds = 18
                self.n8n_timeout_seconds = 18
            self.stt_provider = "none"
            self.extraction_mode = "rules"
            self.llm_provider = "stub"


settings = Settings()
