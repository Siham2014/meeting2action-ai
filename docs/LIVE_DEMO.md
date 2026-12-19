# Démo « réunion en direct » — Sara, Youssef, Fatima

Scénario : **Sara** prépare un rapport, **Youssef** relit le tableau de bord, **Fatima** valide les résultats.
Tout se lance en local, gratuitement, depuis **Windows PowerShell** (5.1 ou 7+). Aucun e-mail réel n'est envoyé par défaut.

## 0. Prérequis (une fois)

```powershell
cd C:\Users\pc\Desktop\meeting2action-ai
# Backend : le venv existant (.venv) suffit pour tout sauf la voix.
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
# Transcription vocale locale (facultatif, ~150 Mo de modèle téléchargé au 1er usage) :
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-live.txt
# Frontend :
cd frontend; npm install; cd ..
# IA locale (facultatif ; sinon repli automatique sur le moteur de règles) :
ollama pull qwen2.5:1.5b-instruct
```

## 1. Démarrer tout (Ollama + FastAPI + frontend)

```powershell
ollama serve                      # terminal 1 (laisser ouvert) si Ollama n'est pas déjà un service
.\scripts\start_live.ps1          # terminal 2 : détecte Ollama/Qwen/faster-whisper, lance API + Vite
# Variantes :
.\scripts\start_live.ps1 -Rules                    # sans Ollama (règles déterministes)
.\scripts\start_live.ps1 -DataProfile demo         # base de démo séparée (rien n'est écrasé)
```

Ouvrez <http://localhost:5173/meetings/live>. Le script affiche l'état de chaque brique (modèle présent ? STT installé ?).
Les bases SQLite existantes ne sont ni supprimées ni modifiées : seules des **nouvelles tables** sont ajoutées.

## 2. Déroulé (≈ 5 minutes)

1. **Préparer** : cliquez « Charger le scénario de démo » (adresses `…@example.invalid`, impossibles à joindre) → « Créer et ouvrir la salle ».
2. **Consentement micro** : cochez la case, choisissez le mode de l'agent (chat ou voix) → « Démarrer la réunion ».
   Le navigateur demande l'autorisation micro. Refus/absence de micro → message explicite, la **saisie manuelle** reste disponible.
   Indicateur rouge pulsé « ENREGISTREMENT EN COURS » tant que le micro est actif ; « EN PAUSE » en jaune.
3. **Parler** (ou saisir) ces phrases, en associant le locuteur dans la liste déroulante de chaque segment si besoin :
   - Sara : « Je prépare le rapport mensuel pour le 20 décembre 2026. »
   - Youssef : « Youssef vérifie le tableau de bord avant la réunion de vendredi. »
   - Fatima : « Il faudra valider les résultats finaux. »
   - « On part sur une publication en janvier. » · « Le tableau de bord est bloqué, on attend l'accès aux données. »
4. **Détection** (toutes les ~5 s, anti-rebond serveur) : propositions **« Non confirmée »** avec citation, confiance heuristique,
   incertitude. Décision/blocage apparaissent comme informations, jamais comme tâches.
5. **Agent** : « Qui est responsable de « Valider les résultats finaux » ? » → répondez « Fatima » (clavier, ou à voix haute en mode voix).
   Puis, après le délai de cadence : « Quelle est l'échéance pour « Vérifier le tableau de bord… » (Youssef) ? » → « Pour le 22 décembre 2026 ».
   Les réponses complètent la proposition ; elle reste **non confirmée**.
6. **Revue humaine** : renseignez « Approuvé par », vérifiez responsable/échéance (modifiables), cliquez **Approuver** (ou Rejeter avec motif).
7. **Arrêter la réunion** → « Revue finale et notifications » : participants (e-mail validé, rôle, présence), tâches par responsable,
   **aperçu par destinataire**, puis « Envoyer les notifications » → fenêtre de confirmation → envoi.
   En mode par défaut : statut **« simulé (aucun e-mail) »** dans l'historique ; un 2e clic n'envoie rien (idempotence).

### Sans micro / sans interface : rejeu scripté

```powershell
.\.venv\Scripts\python.exe scripts\demo_live_replay.py --base http://127.0.0.1:8000
# options de TEST explicites : --approve-as "Testeur"   et   --send --confirm-send
```

## 3. Vrais e-mails de test via n8n (uniquement après votre accord)

Suivez `n8n/REAL_EMAIL_SETUP.md` (import de `n8n/workflows-real-email/M2A_MEETING_NOTIFY.json`, credentials Header Auth + SMTP,
interrupteur `REAL_SEND_ENABLED` et liste `TEST_RECIPIENTS` dans n8n), puis :

```powershell
$env:M2A_WEBHOOK_TOKEN = "<jeton généré par vous, jamais commité>"
.\scripts\start_live.ps1 -N8nNotifyUrl "https://<instance>.app.n8n.cloud/webhook/m2a-meeting-notify" `
    -RealEmail -AllowedRecipients "votre.boite.test@exemple.com"
```
Le jeton reste dans le backend ; le navigateur n'appelle jamais n8n.

## 4. Tests

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q          # tests backend (180 existants + nouveaux) + `npm test` (utilitaires audio)
cd ..\n8n
python scripts\validate_workflows.py              # workflows de simulation existants
python scripts\validate_real_email_workflow.py    # M2A_MEETING_NOTIFY (graphe, défauts sûrs, logique sous Node)
cd ..\frontend; npx tsc -b; npm run build         # typage + build
```

Nouveaux fichiers de test : `test_live.py` (session, consentement, segments, STT simulé, analyse, repli règles),
`test_agent.py` (cadence, boucles, réponses), `test_team_notifications.py` (participants, revue, simulation/réel, retries,
idempotence, liste blanche, jeton), `test_e2e_live_demo.py` (parcours complet à 3 participants), `test_n8n_real_email_workflow.py`.

## 5. Ce qui est implémenté

- Salle live : démarrer/pause/reprendre/arrêter, consentement explicite, indicateur d'enregistrement, niveau micro,
  capture 16 kHz → WAV découpé sur les silences, envoi séquentiel avec relances et file hors-ligne (20 extraits),
  reprise de session (état rechargé depuis le serveur), segments horodatés éditables, locuteur choisi à la main.
- STT local faster-whisper (optionnel) ; **jamais d'audio sur disque** (traité en mémoire).
- Analyse incrémentale anti-rebond mono-vol, pipeline existant (Ollama Qwen + validation + repli règles), dédoublonnage,
  propositions jamais re-créées si rejetées, preuve + confiance heuristique + incertitude.
- Agent : questions responsable / échéance / confirmation, 1 en attente max, cadence faible/normale/élevée, 2 tentatives max
  par cible, plafond par session, mute, chat ou voix (synthèse vocale du navigateur), micro ignoré pendant que l'agent parle,
  écho de l'agent filtré côté serveur, réponses jamais approuvantes.
- Participants (nom, e-mail validé, rôle, présence), revue par responsable, aperçu, confirmation, historique d'audit.
- n8n : `M2A_MEETING_NOTIFY` (Header Auth, idempotence, simulation par défaut, envoi réel soumis à 3 verrous).

## 5 bis. Mesures réelles sur cette machine (CPU, ~1,3 Go de RAM libre)

| Brique | Mesure |
|---|---|
| faster-whisper `base` (fr), phrase de 4,4 s | ≈ 8 s après chargement (≈ 29 s au premier appel : chargement du modèle) |
| Sans indice de vocabulaire | « Il ousaif vérifie… » ; **avec** les noms des participants en indice : « Youssef vérifie… » (activé automatiquement) |
| Ollama `qwen2.5:1.5b-instruct`, 1 phrase | ≈ 39 s ; 4 phrases ≈ 88 s |
| Analyse en direct avec délai `LIVE_LLM_TIMEOUT_SECONDS=120` dépassé | repli règles automatique, propositions créées quand même (testé en réel) |

Conséquences : sur un poste modeste, utilisez `-Rules` pour un retour immédiat, ou gardez Qwen en acceptant ~1 min de délai
(le délai de l'IA en direct se règle avec `LIVE_LLM_TIMEOUT_SECONDS`, 60 s par défaut). Prenez `STT_MODEL=tiny` si la voix est trop lente.
Qwen 1.5B propose parfois un faux positif (ex. « Partir sur une publication en janvier ») : c'est pourquoi tout reste « non confirmé ».

## 6. Limites connues (à connaître avant la démo)

- **Pas de diarisation automatique** : la voix est transcrite sans identité ; le locuteur est choisi manuellement. Le « je » n'est
  attribué à un participant que si le locuteur du segment a été confirmé à la main.
- **Pas de streaming mot à mot** : la transcription arrive par phrases (après ~0,8 s de silence), latence = durée de la phrase + temps Whisper (CPU).
- Whisper « base » sur CPU est approximatif sur le bruit/les accents ; corrigez les segments (bouton « Modifier »). Les corrections
  d'un segment déjà analysé ne retirent pas une proposition existante (la rejeter à la main).
- Sur la voix de l'agent : l'anti-écho repose sur la coupure du micro pendant la synthèse + un filtre de similarité ; un haut-parleur
  très bruyant ou une voix qui traîne peut encore passer — utiliser un casque en mode voix. Aucune reconnaissance vocale n'est faite par le navigateur.
- Le moteur de règles ne détecte qu'une liste limitée de verbes (« prépare », « vérifie », « il faudra »…) ; Qwen 1.5B en détecte davantage
  mais reste faillible : toute proposition est **à vérifier**.
- Les rôles (`X-Demo-Role`) restent un dispositif de démonstration, pas une authentification.
- Relances d'échéance déclenchées depuis l'application (pas de planificateur n8n). Aucun e-mail réel n'a été envoyé pendant le développement.
- Non vérifié ici : le **micro physique dans le navigateur** (la chaîne audio → Whisper a été testée avec de la parole française synthétisée) et la synthèse vocale du navigateur.
