"""Chapitres 3 et 4."""
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx_helpers import *
import analysis as A


def ch3(R, F):
    R.h1("Chapitre 3 — Méthodologie d'innovation et conception de la solution")
    R.p("Ce chapitre applique les étapes du processus d'innovation du cours [3] : exploration, idéation, convergence, prototypage, expérimentation, implémentation {{fig:process}}. Les objets intermédiaires de conception (OIC) produits sont signalés ; ceux reconstitués a posteriori sont distingués de ceux réellement présents dans le dépôt.")
    R.fig(F + "/f_process.png", "process", "Étapes du processus d'innovation et état de réalisation dans MEETING2ACTION AI", width_cm=14.8)
    R.h2("3.1 Classification et mode de développement")
    R.p("La classification de l'innovation est donnée au § 1.5 (produit, procédé, organisation ; degré adjacent). Quant au **mode de développement** [3], le projet relève du **mode par chevauchements** : trois branches Git parallèles (`backend`, `frontend`, `n8n`) ont avancé simultanément autour d'un contrat d'interface commun avant d'être fusionnées dans `main` ({{fig:timeline}}). Le cours précise que ce mode raccourcit les délais mais complique la synchronisation ; le contrat `docs/API_CONTRACT.md` joue ici le rôle d'**OIC** de coordination et la vérification de conformité du contrat est automatisée (`test_contract_compliance.py`).")
    R.fig(F + "/f_timeline.png", "timeline", "Chronologie réelle du développement (commits clés du dépôt Git)", width_cm=14.5, source="git log, dépôt du projet [22]")
    R.h2("3.2 Exploration et définition du problème")
    R.p("L'étape d'exploration a produit la carte des acteurs, la carte d'empathie, le benchmark et l'analyse PESTEL (chapitre 2). **Constat documenté** : le dépôt contient un contrat fonctionnel qui énonce le parcours minimal en six étapes (import, proposition avec extraits sources, validation humaine, affectation et suivi, soumission de réalisation, revue et journalisation). **Limite** : l'observation de terrain et les entretiens recommandés par le cours n'ont pas été réalisés ; la définition du problème repose sur l'expérience de l'équipe.")
    R.h2("3.3 Idéation : analyse SCAMPER (reconstitution)")
    R.p("Le dépôt ne conserve pas de trace d'une séance d'idéation. L'analyse SCAMPER [9] ci-dessous est donc une **reconstitution a posteriori** : elle explicite, pour chacune des sept questions, l'idée correspondante dans la solution actuelle, à partir de la situation de départ « compte rendu manuel et liste de tâches dans un tableur ».")
    R.table("scamper", "Analyse SCAMPER reconstituée (situation de départ : compte rendu manuel + tableur)",
            ["Question", "Idée générée", "Présente dans le prototype ?"],
            [("Substituer", "Remplacer la rédaction manuelle du compte rendu par une extraction automatique de propositions", "Oui — extraction règles / LLM"),
             ("Combiner", "Réunir extraction, attribution, validation, suivi et historique en un seul flux", "Oui — cycle complet"),
             ("Adapter", "Reprendre le principe de la revue de code (soumission → relecture) pour la réalisation des tâches", "Oui — IN_REVIEW → APPROVED"),
             ("Modifier / magnifier", "Rendre chaque proposition vérifiable : citation littérale et indicateur de doute", "Oui — `source_quote`, `needs_clarification`"),
             ("Autre usage", "Utiliser la même chaîne pendant la réunion plutôt qu'après", "Prototype — réunion en direct"),
             ("Éliminer", "Supprimer la ressaisie des actions dans un tableur et les relances manuelles", "Partiel — rappels n8n simulés"),
             ("Réorganiser / inverser", "Faire poser la question manquante par l'assistant au lieu de découvrir l'ambiguïté après coup", "Prototype — agent de clarification")],
            widths=[3.0, 8.6, 4.8], size=8.8, first_col_bold=True)
    R.h2("3.4 Alternatives et matrice de priorisation pondérée")
    R.p("Le cours [3] recommande une **matrice pondérée** : poids fixés avant notation, un score total par idée. Cinq alternatives de solution ont été formulées ; les critères et poids du tableau {{tab:matrice}} sont des choix de l'équipe, justifiés ci-après.")
    R.bullets(["**Impact client (35 %)** : réponse au besoin central (ne rien perdre, garder le contrôle) ;",
               "**Faisabilité (25 %)** : réalisable par une équipe étudiante en quinze jours avec des outils gratuits ;",
               "**Confidentialité (20 %)** : maîtrise de la circulation des données de réunion ;",
               "**Coût (10 %)** et **Différenciation (10 %)** : poids plus faibles, car secondaires dans un cadre pédagogique."])
    res = A.matrix_scores()
    rows = [(n, *map(str, sc), f"**{tot:.2f}**") for n, sc, tot in res]
    R.table("matrice", "Matrice de priorisation pondérée (notes 1 à 5 = jugements de l'équipe, non issus d'enquête)",
            ["Alternative"] + [f"{c}\n({w} %)" for c, w in A.CRITERIA] + ["Score /5"], rows,
            widths=[5.6, 1.9, 2.0, 2.0, 1.4, 1.9, 1.6], size=8.3, align_center_cols=(1, 2, 3, 4, 5, 6))
    R.p("**Lecture critique.** L'alternative **S4** (propositions IA + validation humaine + suivi) obtient le meilleur score ; la solution retenue est effectivement S4. Il faut toutefois reconnaître le **biais de confirmation** : la matrice a été remplie après le choix. Elle documente un raisonnement, elle ne le prouve pas. Une variation de ±1 point sur la confidentialité ou la différenciation ne change pas le classement, ce qui donne une certaine robustesse, mais la matrice devrait être refaite avec des scores indépendants (séance de groupe nominal [3]).")
    R.h2("3.5 Analyse de faisabilité")
    R.table("faisa", "Faisabilité technique, économique et organisationnelle",
            ["Dimension", "Constat factuel", "Évaluation"],
            [("Technique", "Pile libre (FastAPI, React, SQLite, Ollama, n8n) ; 240 tests réussis ; LLM 1,5 B exécuté sur CPU", "Démontrée pour le MVP ; latence élevée (§ 5.4)"),
             ("Économique", "Aucun coût de licence ; coût matériel = poste de développement ; n8n Cloud en offre d'essai / gratuite à vérifier", "Favorable au prototype ; coûts d'exploitation non chiffrés"),
             ("Organisationnelle", "Équipe réduite, trois branches parallèles, contrat commun, intégration assurée par un rôle dédié (prompts 00 à 03)", "Adéquate à l'échelle du projet ; passage à l'échelle non étudié"),
             ("Juridique", "Consentement explicite au micro, audio non conservé, liste blanche des destinataires", "Mesures de principe ; avis juridique non demandé")],
            widths=[3.0, 8.6, 4.8], size=8.8, first_col_bold=True)
    R.h2("3.6 Prototype et développement itératif")
    R.p("Le prototype s'est construit par incréments successifs visibles dans l'historique Git ({{fig:timeline}}) : (1) contrat et squelette, (2) backend avec cycle de vie, (3) frontend, (4) workflows n8n, (5) extraction par LLM local et sa fiabilisation, (6) authentification par jeton des webhooks n8n, (7) réunion en direct. Chaque incrément a été suivi d'une fusion et d'un test d'intégration (`scripts/test_integration.ps1`). Les rapports d'état (`PROJECT_STATUS.md`, `STATUS_*.md`) constituent des OIC de capitalisation conformes à l'idée de « garder une trace des choix » du cours [3].")
    R.h2("3.7 Modèle de Kano")
    R.p("Le modèle de Kano [8], présenté dans le cours [4], classe les exigences en base, performance et attractives. Le classement ci-dessous ({{fig:kano}}) est **a priori** : un questionnaire de Kano (paires de questions fonctionnelle / dysfonctionnelle) n'a pas été administré ; il est proposé comme protocole au chapitre 6.")
    R.fig(F + "/f_kano.png", "kano", "Classement de Kano des fonctions de MEETING2ACTION AI (a priori)", width_cm=12.2)
    R.h2("3.8 Maison de la Qualité (QFD)")
    R.p("La méthode QFD [4][7] traduit la voix du client (**QUOI**) en exigences de conception mesurables (**COMMENT**), relie les deux par des poids 1 / 3 / 9, calcule l'importance de chaque exigence (somme de l'importance du besoin × poids de la relation) et analyse le toit des corrélations. La figure {{fig:hoq}} présente la maison de la qualité du projet ; elle est calculée par programme à partir d'une matrice versionnée (`deliverables/_build/analysis.py`), de sorte que chaque total est reproductible.")
    R.fig(F + "/f_hoq.png", "hoq", "Maison de la Qualité de MEETING2ACTION AI (importances 1–5 et poids 1/3/9 : jugements de l'équipe)", width_cm=15.2)
    scores, pct = A.qfd_scores()
    rank = sorted(A.HOWS, key=lambda h: -scores[h[0]])
    rows = [(f"{i+1}", h[0], h[1], f"{scores[h[0]]}", f"{pct[h[0]]} %", f"{h[3]} {h[2]}") for i, h in enumerate(rank)]
    R.table("qfdprio", "Priorités de conception issues de la QFD (classement par importance)", ["Rang", "Code", "Exigence de conception mesurable", "Importance", "Part", "Cible"], rows,
            widths=[1.3, 1.3, 7.2, 2.2, 1.7, 2.7], size=8.6, align_center_cols=(0, 1, 3, 4, 5))
    t1, t2, t3 = rank[0], rank[1], rank[2]
    R.p(f"**Interprétation.** Les trois exigences prioritaires sont **{t1[1].lower()}** ({t1[0]}, {scores[t1[0]]} points), **{t2[1].lower()}** ({t2[0]}, {scores[t2[0]]}) et **{t3[1].lower()}** ({t3[0]}, {scores[t3[0]]}). Les exigences d'extraction (rappel, précision, citation) concentrent ainsi 44 % de l'importance totale : l'effort de conception doit porter sur la qualité des propositions. Le point de contrôle du cours [4] est satisfait : aucune colonne ni ligne de la matrice n'est vide.")
    R.p("**Compromis techniques (toit).** Cinq corrélations négatives méritent arbitrage : (i) rappel / précision (T1–T2), dilemme classique que la validation humaine atténue ; (ii) rappel / durée (T1–T5) ; (iii) approbation humaine / nombre de clics (T4–T8), compromis **assumé** car la maîtrise de l'organisateur prime ; (iv) traitement local / rappel (T7–T1) et (v) traitement local / durée (T7–T5), qui traduisent le prix d'un petit modèle sur CPU. La synergie T2–T3 est confirmée par le code : la citation littérale filtre les faux positifs.")


# ============================== CHAPITRE 4 ==============================
def ch4(R, F):
    R.h1("Chapitre 4 — Architecture et implémentation technique")
    R.p("Ce chapitre décrit l'architecture **effectivement présente** dans le dépôt (branche `feature/realtime-meeting-assistant`, état du 17 décembre 2026). Les références au code sont données sous la forme `fichier:ligne`. Un tableau de synthèse du statut de chaque composant clôt le chapitre.")
    R.h2("4.1 Vue d'ensemble")
    R.fig(F + "/f_arch.png", "arch", "Architecture logique de MEETING2ACTION AI", width_cm=15.2)
    R.p("L'application est une architecture **trois niveaux** : un frontend React communique en HTTP/JSON avec un backend FastAPI [13] qui persiste dans SQLite via SQLAlchemy 2 [14], appelle un LLM local par Ollama [12] et émet des événements vers n8n [15]. Le backend expose une documentation OpenAPI et applique un CORS restreint aux origines configurées (jamais de caractère générique, `backend/app/main.py`).")
    R.h2("4.2 Frontend React")
    R.p("Le frontend (React 18, Vite 7, TypeScript, react-router 7) comprend neuf écrans : tableau de bord, import de réunion, détail de réunion, analyse des propositions, suivi des actions, validation des réalisations, historique et, ajoutés en fin de projet, la **salle de réunion en direct** (`LiveMeeting.tsx`, 632 lignes) et la **revue finale** (`MeetingReview.tsx`). Le client API (`frontend/src/api/index.ts`) isole les appels et propose un **mode mock** (`VITE_USE_MOCK`) pour le développement sans backend. Le rôle de démonstration est transmis par l'en-tête `X-Demo-Role`. Le build de production (`tsc -b && vite build`) a réussi le 17/12/2026 (bundle JavaScript de 309 ko, 87 ko compressés). Aucun test frontend automatisé n'existe dans le dépôt et le lint n'est pas configuré : c'est une limite de qualité.")
    R.h2("4.3 Backend FastAPI et API REST")
    R.p("Le backend est organisé en routeurs (`meetings`, `proposals`, `actions`, `dashboard`, `health`, `live`, `team`), en services métier (`services.py`), en moteur de transitions (`transitions.py`) et en gestion d'erreurs homogène (`errors.py`) : 400 (rôle inconnu), 403 (droit insuffisant), 404, 409 (transition invalide), 422 (validation), 502 (échec du LLM). Les routes du contrat de base sont au nombre de quatorze ; des routes complémentaires (réunion en direct, participants, revue, notifications) sont documentées à part (`docs/API_CONTRACT_REALTIME.md`) et un test de conformité exige qu'aucune route non documentée n'apparaisse.")
    R.table("routes", "Principales routes REST (extrait du contrat, `docs/API_CONTRACT.md`)",
            ["Méthode et route", "Rôle", "Droit requis"],
            [("`POST /api/meetings`", "Créer une réunion (titre, transcription, participants)", "organizer"),
             ("`POST /api/meetings/{id}/extract`", "Extraire des propositions (règles ou LLM)", "organizer"),
             ("`PATCH /api/proposals/{id}`", "Corriger texte, responsable, échéance, citation", "organizer"),
             ("`POST /api/proposals/{id}/approve`", "Approuver → crée l'action (TODO)", "organizer"),
             ("`POST /api/proposals/{id}/reject`", "Rejeter avec motif obligatoire", "organizer"),
             ("`PATCH /api/actions/{id}/status`", "TODO / IN_PROGRESS / BLOCKED uniquement", "organizer, collaborator"),
             ("`POST /api/actions/{id}/submit`", "Soumettre la réalisation (preuve optionnelle) → IN_REVIEW", "organizer, collaborator"),
             ("`POST /api/actions/{id}/review`", "Approuver ou demander des corrections", "organizer"),
             ("`GET /api/actions/{id}/history`", "Journal des événements", "tous"),
             ("`GET /api/dashboard`", "Synthèse : total, en validation, bloquées, validées, en retard", "tous"),
             ("`/api/meetings/{id}/live/*`", "Session directe, segments, audio, analyse, questions de l'agent", "organizer (écriture)")],
            widths=[6.2, 7.0, 3.2], size=8.6)
    R.h2("4.4 Persistance SQLite et structure de la base")
    R.p("Le schéma initial comporte quatre tables (`meetings`, `proposals`, `actions`, `history_events`) ; la migration « réunion en direct » ajoute sept tables **de façon strictement additive** (`create_all` ne modifie aucune table existante, `docs/REALTIME_DESIGN.md`). Les bases application, démonstration et archive sont séparées ; l'archive historique (13 réunions, 42 propositions, 10 actions, 105 événements) est conservée sans migration et son empreinte SHA-256 est restée inchangée selon `PROJECT_STATUS.md` [23]. Les clés étrangères sont activées et la suppression d'une réunion se propage en cascade.")
    R.fig(F + "/f_er.png", "er", "Modèle de données SQLite (11 tables)", width_cm=14.2, source="backend/app/models.py, live_models.py")
    R.h2("4.5 Pipeline d'extraction par IA")
    R.p("Deux modes sont sélectionnés par `EXTRACTION_MODE` : `rules` (défaut, déterministe, hors ligne) et `llm`. En mode `llm`, le fournisseur `ollama` appelle le modèle **qwen2.5:1.5b-instruct** [11] via l'API `/api/chat` d'Ollama avec un prompt qui impose une sortie JSON stricte et traite la transcription comme une donnée, non comme des instructions (`llm_extraction.py:160`, classe `OllamaProvider`). La sortie du modèle n'est jamais acceptée telle quelle : elle traverse deux « lignes de défense » {{fig:pipeline}}.")
    R.fig(F + "/f_pipeline.png", "pipeline", "Pipeline d'extraction et garde-fous (mode llm)", width_cm=15.0)
    R.bullets(["**Validation applicative** (`llm_extraction.py:340`) : rejet des éléments sans texte, dont la citation n'est pas un passage littéral de la transcription, ou dont le passage exprime une discussion sans décision ; le **responsable est déduit des participants nommés dans la citation**, jamais de la seule réponse du modèle ; les marqueurs d'ambiguïté forcent `needs_clarification` ;",
               "**Filet de sécurité par règles** (`llm_extraction.py:447`) : les propositions détectées uniquement par les règles sont ajoutées avec `needs_clarification = true`, puis dédoublonnées par citation ;",
               "**Erreurs explicites** : si Ollama est injoignable ou renvoie un JSON invalide, l'API retourne HTTP 502 et ne crée aucune proposition (une liste vide ne signifie jamais « erreur masquée »)."])
    R.code("""# backend/app/llm_extraction.py (extrait, l. 340-356) — seconde ligne de défense
def _apply_application_validation(items, transcript, participants=None):
    \"\"\"Valide applicativement les items retournés par le LLM.
    - rejet des items dont source_quote n'est pas un passage littéral ;
    - rejet des passages indiquant une discussion sans décision ;
    - responsable dérivé des participants explicitement nommés dans la citation ;
    - needs_clarification forcé à true en cas d'ambiguïté.\"\"\"""", "Extrait 4.1 — Validation applicative des sorties du LLM")
    R.h2("4.6 Transcription et réunion en direct")
    R.p("Le module de réunion en direct {{fig:live}} est un **prototype** ajouté après le MVP. Le parcours implémenté dans `live.py` est le suivant : (1) la session ne démarre qu'avec un **consentement explicite** au micro (`start_session`, `live.py:99`) ; (2) le navigateur capture le micro, rééchantillonne en WAV PCM 16 bits mono 16 kHz et découpe sur les silences (`useMicCapture.ts`, `lib/audio.ts`) ; (3) le backend valide le WAV (4 Mo et 30 s maximum, `stt.py:25-26`), le transcrit **en mémoire** avec faster-whisper [10] — l'audio n'est jamais écrit sur disque (`audio_persisted` reste faux) — et filtre les phrases fantômes que Whisper produit sur le silence (`stt.py:84`) ; (4) les segments sont dédoublonnés (identifiant client et similarité de texte) ; (5) l'analyse incrémentale (`live.py:399`), à anti-rebond de 8 s et en vol unique, relance l'extraction sur les segments nouveaux.")
    R.fig(F + "/f_live.png", "live", "Flux de la réunion en direct", width_cm=14.8)
    R.callout("Statut vérifié", "faster-whisper est une dépendance **optionnelle** (`requirements-live.txt`) ; elle n'est **pas installée** sur le poste de démonstration. L'interface l'affiche explicitement (« Reconnaissance vocale locale indisponible ») et bascule sur la **saisie manuelle** des segments. La reconnaissance vocale en conditions réelles n'a donc **pas été testée** dans ce rapport.", fill="FEF3C7", edge="D97706")
    R.h2("4.7 Agent interactif et validation humaine")
    R.p("L'agent (`agent.py`) pose des questions de clarification **sobres et bornées** : une seule question en attente, cadence réglable (`low` : 90 s / 4 questions maximum ; `normal` : 45 s / 8 ; `high` : 20 s / 15, `agent.py:31`), au plus deux questions par proposition et par type, jamais de boucle. Ses réponses complètent une proposition (responsable, échéance, confirmation) mais **ne l'approuvent jamais** ; il n'affirme pas qu'une information incertaine est confirmée. Côté frontend, l'agent peut lire ses questions à voix haute par la synthèse vocale du navigateur (`useAgentVoice.ts`) ; la réponse par la voix n'est pas implémentée comme canal distinct : la réponse se saisit au clavier ou via la transcription.")
    R.p("**Principe de validation humaine.** Toutes les propositions, qu'elles viennent de l'import ou du direct, sont des lignes `Proposal` au statut `PROPOSED`. La seule voie vers une action est `POST /proposals/{id}/approve`, réservée à l'organisateur (`services.py:195`). Les tests d'acceptation (`test_acceptance_cycle.py`) parcourent ce cycle de bout en bout.")
    R.h2("4.8 Machine à états des actions, rôles et sécurité")
    R.fig(F + "/f_state.png", "state", "Machine à états des actions (transitions.py)", width_cm=14.6)
    R.code("""# backend/app/transitions.py (l. 21-27)
ALLOWED_TRANSITIONS = {
    ActionStatus.TODO:        {IN_PROGRESS, BLOCKED},
    ActionStatus.IN_PROGRESS: {BLOCKED},          # IN_REVIEW : via /submit uniquement
    ActionStatus.BLOCKED:     {IN_PROGRESS},
    ActionStatus.IN_REVIEW:   set(),              # APPROVED / IN_PROGRESS : via /review
    ActionStatus.APPROVED:    set(),              # état terminal
}""", "Extrait 4.2 — Graphe de transitions (forme simplifiée)")
    R.p("La soumission n'est possible que depuis `IN_PROGRESS`, la revue que depuis `IN_REVIEW`, et `APPROVED` est **terminal** : une tâche validée ne peut pas être rouverte. Chaque transition est journalisée avec acteur, ancien et nouveau statut, commentaire et horodatage dans `history_events`.")
    R.p("**Authentification et sécurité.** Le projet ne dispose **pas d'authentification de production** : les rôles `organizer`, `collaborator` et `viewer` sont transmis par l'en-tête `X-Demo-Role` (`roles.py:30`), un dispositif de démonstration que le code documente lui-même comme non sécurisé. Mesures effectivement présentes : CORS restreint, aucun secret versionné (`.env` ignorés, jeton n8n lu côté serveur et masqué dans les journaux), refus de la citation inventée, liste blanche de destinataires pour l'e-mail réel, consentement avant tout micro, audio non persisté. Selon `PROJECT_STATUS.md` (non rejoué ici), les dépendances npm ont été mises à jour jusqu'à un `npm audit` sans vulnérabilité.")
    R.h2("4.9 Automatisation n8n, notifications et e-mail")
    R.p("Le backend émet quatre événements — `action.created`, `action.submitted`, `action.approved`, `action.blocked` — vers un webhook n8n de façon **non bloquante** (thread démon, délai de 2 s, `events.py:150`) ; un échec n'interrompt jamais l'action métier et le jeton est masqué dans les messages d'erreur. Le workflow `M2A_ACTION_EVENT` (13 nœuds) valide les champs, aiguille selon le type d'événement et produit un **journal d'audit simulé** (`email_sent = false`). `M2A_ACTION_REMINDER` (5 nœuds) évalue un lot d'actions bloquées, en validation ou en retard. Un troisième workflow, `M2A_MEETING_NOTIFY` (`n8n/workflows-real-email/`), prévoit l'envoi réel d'e-mails derrière un **double verrou** (mode `real_email` et liste blanche `NOTIFY_ALLOWED_RECIPIENTS`) ; sa structure est validée hors ligne mais **aucun e-mail réel n'a été envoyé** dans le cadre de ce rapport.")
    R.fig(F + "/f_n8n.png", "n8n", "Intégration n8n : événements, rappels et notification contrôlée", width_cm=12.5)
    R.h2("4.10 Synthèse du statut des composants")
    R.table("statut", "Statut vérifié des composants (17/12/2026)",
            ["Composant", "Statut", "Preuve / limite"],
            [("API REST du MVP (14 routes)", "**Implémenté**", "Tests de contrat, d'acceptation, de transitions"),
             ("Extraction par règles", "**Implémenté**", "4 propositions sur la transcription de démonstration"),
             ("Extraction LLM Qwen via Ollama", "**Implémenté**", "Test réel : 5 propositions, 114 s (§ 5.3)"),
             ("Validation humaine et revue finale", "**Implémenté**", "Aucune route de création directe"),
             ("Journal d'historique", "**Implémenté**", "Tests d'historique ; 105 événements en archive"),
             ("Webhooks n8n (événements, rappels)", "**Simulé**", "`email_sent = false` ; 2 événements validés en Cloud (PROJECT_STATUS)"),
             ("Réunion en direct (saisie)", "**Prototype**", "Scénario exécuté (§ 5.5), tests `test_live.py`"),
             ("Reconnaissance vocale locale", "**Prototype**", "Code présent ; moteur non installé ici"),
             ("Agent de clarification", "**Prototype**", "Question observée ; tests `test_agent.py`"),
             ("Notifications e-mail réelles", "**Prototype**", "Simulation par défaut ; aucun envoi réel"),
             ("Authentification de production", "**Non réalisé**", "Rôles de démonstration seulement"),
             ("Déploiement, CI", "**Non réalisé**", "Aucun workflow CI versionné")],
            widths=[5.6, 2.8, 8.0], size=8.8, first_col_bold=True)
