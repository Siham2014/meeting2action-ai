# Image de production du backend MEETING2ACTION AI (FastAPI + SQLAlchemy).
# Usage : docker build -t meeting2action-api ./backend
#         docker run -p 8000:8000 -e DATABASE_URL=... meeting2action-api
# Les modèles lourds (faster-whisper, Ollama) ne sont PAS embarqués :
# en conteneur, l'extraction déterministe (règles) et le mode saisie manuelle
# restent disponibles ; voir docs/DEPLOYMENT.md pour l'architecture hybride.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv/app

COPY requirements.txt requirements-live.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY demo ./demo

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
