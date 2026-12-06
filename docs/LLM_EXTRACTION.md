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

Ollama fait tourner un modèle LLM sur votre machine. Les transcriptions
restent locales et aucune clé API n'est requise. Le téléchargement initial
du modèle nécessite une connexion Internet.

### 1. Installer Ollama

Installer Ollama depuis https://ollama.com. S'il n'est pas déjà actif,
lancer dans un terminal :

```powershell
ollama serve
```

### 2. Télécharger le modèle (à faire une seule fois)

Modèle testé pour cette intégration : `qwen2.5:1.5b-instruct`.

```powershell
ollama pull qwen2.5:1.5b-instruct
ollama list
```

Aucun téléchargement n'est déclenché automatiquement par le code. Ollama
écoute par défaut sur `http://localhost:11434`.

### 3. Configurer et démarrer l'application

Depuis la racine du dépôt, dans le terminal qui démarrera l'application,
configurer le mode LLM puis lancer le backend et le frontend :

```powershell
$env:EXTRACTION_MODE = "llm"
$env:LLM_PROVIDER = "ollama"
$env:LLM_MODEL = "qwen2.5:1.5b-instruct"
$env:LLM_BASE_URL = "http://127.0.0.1:11434"
$env:LLM_TIMEOUT_SECONDS = "30"
.\scripts\start_all.ps1 -BackendPort 8001 -DataProfile application
```

Le frontend est disponible sur `http://127.0.0.1:5173` et l'API sur
`http://127.0.0.1:8001`. Le script utilise la base application
`backend\data\meeting2action-app.db`; choisissez `-DataProfile demo` pour
la base de démonstration. Appuyez sur Entrée dans le terminal du lanceur
pour arrêter les services.

Pour démarrer uniquement l'API, depuis `backend/` :

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

L'API est alors disponible sur `http://127.0.0.1:8000`. Les variables
d'environnement LLM doivent être définies dans ce même terminal ou dans
`backend/.env`.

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
| `LLM_MODEL` | `qwen2.5:1.5b-instruct` | Modèle Ollama à utiliser |
| `LLM_BASE_URL` | `http://localhost:11434` | URL de l'instance Ollama |
| `LLM_API_KEY` | _(vide)_ | Clé API optionnelle (Ollama local : inutile) |
| `LLM_TIMEOUT_SECONDS` | `30` | Timeout des appels Ollama |

## Tests

```powershell
..\.venv\Scripts\python.exe -m pytest -q .\backend
```

Les tests LLM utilisent un fournisseur simulé : aucun réseau, aucune clé,
aucun appel payant.

Le parcours d'intégration réel a également été vérifié avec Ollama local,
`qwen2.5:1.5b-instruct` et une base SQLite temporaire. Une petite variation
de sortie reste possible selon le modèle : les citations qui ne sont pas
littérales sont rejetées, et toute proposition doit être vérifiée par une
personne avant approbation.

Lors d'un test manuel sous Windows, fournir le texte de la transcription
comme JSON UTF-8 (ou le lire depuis un fichier UTF-8). Selon la page de code
de la console, un texte accentué transmis par un pipeline PowerShell peut
être remplacé avant même son envoi à l'API. La réponse HTTP de l'API est du
JSON UTF-8 ; la console peut elle aussi nécessiter un encodage UTF-8 pour
l'afficher correctement.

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
