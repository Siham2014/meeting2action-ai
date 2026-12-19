# MEETING2ACTION AI

MVP local : transcription → propositions → validation humaine → attribution et suivi des actions → contrôle final et historique. Voir `docs/API_CONTRACT.md` pour le contrat fonctionnel et HTTP.

## Prérequis et installation

Depuis la racine du dépôt, dans PowerShell :

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
Push-Location .\frontend
npm ci
Pop-Location
```

## Lancement local

```powershell
.\scripts\start_all.ps1
```

Le script principal démarre FastAPI sur `http://127.0.0.1:8000` et Vite sur `http://127.0.0.1:5173`, attend le health check du backend, configure l'API réelle (`VITE_API_BASE_URL`, `VITE_USE_MOCK=false`), le rôle `organizer` et laisse `N8N_WEBHOOK_URL` vide. Appuyez sur Entrée dans la fenêtre PowerShell qui lance les services pour les arrêter. Pour tester un autre rôle : `.\scripts\start_all.ps1 -DemoRole collaborator` (ou `viewer`). Les rôles illustrent les permissions et ne constituent pas une authentification.

`.\scripts\start-local.ps1` est conservé comme lanceur minimal alternatif ; il ouvre deux fenêtres de service indépendantes sur les mêmes ports. N'utilisez qu'un seul lanceur à la fois. Le lanceur principal peut aussi choisir d'autres ports (`-BackendPort`, `-FrontendPort`), activer le mode mock (`-UseMock`) ou initialiser le jeu de démo (`-DataProfile demo -SeedDemo`).

## Bases SQLite

- Le lancement normal utilise `backend\data\meeting2action-app.db`, initialisée vide si elle n'existe pas.
- Pour la démonstration : `.\scripts\start_all.ps1 -DataProfile demo -SeedDemo`. Le seed et le serveur utilisent `backend\data\meeting2action-demo.db`.
- Le fichier historique `backend\data\meeting2action.db` est conservé intact comme archive ; les lanceurs ne l'utilisent plus.
- Les profils sélectionnables sont `application` (par défaut) et `demo` ; `archive` désigne uniquement le fichier historique conservé, jamais une cible des lanceurs.
- `pytest` utilise une base temporaire par test. `.\scripts\test_integration.ps1 -RunLiveApi` et `.\scripts\verify_api_isolated.ps1` démarrent un backend avec une base isolée sous `%TEMP%`. Les fichiers de test sont conservés pour inspection.
- Les scripts de test refusent par défaut de cibler un backend partagé ; une cible existante nécessite l'option explicite `-AllowWritesToTarget`.

## Démonstration au jury

1. Ouvrir `http://127.0.0.1:5173` et importer la transcription fictive `backend\demo\transcription_demo.txt` (Sara, Youssef et Amine).
2. Lancer l'extraction déterministe ; examiner les propositions et leurs citations, puis approuver ou rejeter explicitement.
3. Affecter une proposition approuvée ; faire passer l'action de `TODO` à `IN_PROGRESS`, puis soumettre sa réalisation.
4. Depuis le rôle organisateur, demander une correction ou approuver le résultat ; consulter l'historique et le tableau de bord.

Pour rejouer automatiquement le parcours API sans écrire dans une base de l'application, dans une autre fenêtre PowerShell :

```powershell
.\scripts\verify_api_isolated.ps1
```

Le parcours API vérifie aussi les transitions interdites et les erreurs métier. Le script bas niveau `backend\scripts\verify_api.ps1` écrit dans l'URL fournie et exige maintenant `-AllowWritesToTarget`.

## Vérifications

```powershell
.\.venv\Scripts\python.exe -m pytest -q .\backend
.\.venv\Scripts\python.exe .\backend\scripts\check_cors.py http://127.0.0.1:8000
.\.venv\Scripts\python.exe .\n8n\scripts\validate_workflows.py
.\scripts\test_integration.ps1 -RunLiveApi
Push-Location .\frontend
$env:VITE_API_BASE_URL = 'http://localhost:8000/api'
$env:VITE_USE_MOCK = 'false'
npm run build
Pop-Location
```

## n8n et accès distants

n8n reste désactivé tant que `N8N_WEBHOOK_URL` est vide ; les workflows locaux sont validables sans compte distant ni notifications. Ne pas renseigner d'URL de production, publier, activer un workflow distant ou envoyer des notifications sans validation humaine explicite. Ne jamais committer de secrets.

---

## Réunion en direct (branche `feature/realtime-meeting-assistant`)

Écran **Réunion en direct** : transcription locale incrémentale (faster-whisper, optionnelle) ou saisie manuelle, détection
d'actions non confirmées (Ollama Qwen + repli règles), agent de clarification (chat/voix), gestion des participants, revue finale
et notifications e-mail via n8n (**simulation par défaut**). Le flux humain d'approbation est inchangé.

- Démo pas à pas, tests, limites : [`docs/LIVE_DEMO.md`](docs/LIVE_DEMO.md)
- Conception et migration (additive) : [`docs/REALTIME_DESIGN.md`](docs/REALTIME_DESIGN.md) · routes : [`docs/API_CONTRACT_REALTIME.md`](docs/API_CONTRACT_REALTIME.md)
- E-mails réels de test via n8n : [`n8n/REAL_EMAIL_SETUP.md`](n8n/REAL_EMAIL_SETUP.md)
- Démarrage : `.\scripts\start_live.ps1`

