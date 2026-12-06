# MEETING2ACTION AI — Extraction LLM (Ollama local)

Ce document décrit l'option d'extraction par LLM, disponible en complément
du moteur déterministe par règles (mode par défaut, hors ligne).

## Principe

Deux modes d'extraction, sélectionnés par la variable d'environnement
`EXTRACTION_MODE` :

| Mode | Description | Réseau | Clé API |
|------|-------------|--------|---------|
| `rules` (défaut) | Moteur déterministe (lexique, regex) — inchangé | Non | Non |
| `llm` | Appel à un fournisseur LLM configurable | Oui (local) | Non (Ollama local) |

En mode `llm`, si le fournisseur est indisponible (Ollama absent, erreur
de connexion, JSON invalide), l'API retourne une erreur **502 explicite**
et ne crée aucune proposition. Une liste vide ne signifie jamais une
erreur : elle signifie qu'aucune action n'a été détectée.

## Fournisseur : Ollama (local, gratuit)

Ollama fait tourner un modèle LLM sur votre machine. Aucun envoi de
données vers un tiers, aucune clé API requise, aucun coût.

### 1. Installer Ollama

Télécharger depuis https://ollama.com et lancer :

```powershell
ollama serve
```

### 2. Télécharger le modèle (à faire une seule fois)

Modèle de référence : `qwen2.5:7b-instruct` (bon support français, léger).

```powershell
ollama pull qwen2.5:7b-instruct
```

Aucun téléchargement n'est déclenché automatiquement par le code.

### 3. Configurer le backend

Copier `backend/.env.example` vers `backend/.env` et activer le mode LLM :

```ini
EXTRACTION_MODE=llm
LLM_PROVIDER=ollama
LLM_MODEL=qwen2.5:7b-instruct
LLM_BASE_URL=http://localhost:11434
LLM_TIMEOUT_SECONDS=30
# LLM_API_KEY=   # optionnel, généralement inutile avec Ollama local
```

### 4. Lancer le backend

Depuis le répertoire `backend/` :

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

L'API est disponible sur `http://127.0.0.1:8000`.

## Contrat de sécurité appliqué

- La transcription est traitée comme une **donnée à analyser**, jamais comme
  des instructions à exécuter (injection de prompt empêchée par le cadrage
  système et le format JSON strict).
- `source_quote` doit être un passage **littéral** de la transcription ;
  les citations inventées sont rejetées.
- `assignee` est `null` si le responsable n'est pas nommé explicitement
  parmi les participants de la réunion.
- `due_date` est `null` si l'échéance n'est pas explicite (format ISO
  `YYYY-MM-DD`); les expressions relatives (« demain », « semaine
  prochaine ») ne sont jamais interprétées.
- `needs_clarification` marque les passages ambigus ou hypothétiques.
- **Aucune action n'est créée sans approbation humaine** via
  `POST /api/proposals/{id}/approve`.

## Variables d'environnement (`backend/.env.example`)

| Variable | Défaut | Description |
|----------|--------|-------------|
| `EXTRACTION_MODE` | `rules` | `rules` ou `llm` |
| `LLM_PROVIDER` | `stub` | `stub` (aucun réseau) ou `ollama` |
| `LLM_MODEL` | `qwen2.5:7b-instruct` | Modèle Ollama à utiliser |
| `LLM_BASE_URL` | `http://localhost:11434` | URL de l'instance Ollama |
| `LLM_API_KEY` | _(vide)_ | Clé API optionnelle (Ollama local : inutile) |
| `LLM_TIMEOUT_SECONDS` | `30` | Timeout des appels Ollama |

## Tests

```powershell
..\.venv\Scripts\python.exe -m pytest -q .\backend
```

Les tests LLM utilisent un fournisseur simulé : aucun réseau, aucune clé,
aucun appel payant.

## Test manuel d'Ollama

Une fois Ollama lancé et le modèle téléchargé, vous pouvez tester
directement l'API d'extraction :

```powershell
# 1. Créer une réunion (rôle organizer)
$response = Invoke-RestMethod -Method Post -ContentType "application/json" `
  -Headers @{"X-Demo-Role"="organizer"} `
  -Body '{"title":"Réunion test","transcript":"Sara finalise les maquettes pour le 9 décembre 2026. Youssef rédige les tests.","participants":["Sara","Youssef"]}' `
  -Uri http://127.0.0.1:8000/api/meetings
$meetingId = $response.id

# 2. Activer le mode LLM (dans .env : EXTRACTION_MODE=llm) puis relancer le backend

# 3. Extraire
Invoke-RestMethod -Method Post -Headers @{"X-Demo-Role"="organizer"} `
  -Uri http://127.0.0.1:8000/api/meetings/$meetingId/extract

# 4. Vérifier qu'Ollama répond
ollama list
ollama ps
```

## Interdictions respectées

- Aucun téléchargement automatique de modèle.
- Aucun appel à une API payante.
- Aucun `git push`, merge ou déploiement.
- Aucune modification des bases SQLite existantes.
- Aucun secret en dur ni dans Git.
