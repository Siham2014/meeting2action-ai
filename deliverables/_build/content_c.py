"""Chapitres 5 et 6, conclusion, références, annexes."""
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx_helpers import *


def fig_pair(R, left, right, key, caption, w=7.9):
    """Deux captures côte à côte sous une seule légende."""
    R.fig_n += 1; R.figs[key] = R.fig_n
    t = R.doc.add_table(rows=1, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    for c, img in zip(t.rows[0].cells, (left, right)):
        c.width = Cm(8.2)
        par = c.paragraphs[0]; par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True; par.paragraph_format.space_after = Pt(0)
        par.add_run().add_picture(img, width=Cm(w))
        set_cell_borders(c, "D5DEEE", 4)
    R._caption("Figure", key, caption, R.figs, R.fig_n)


def ch5(R, S):
    R.h1("Chapitre 5 — Démonstration fonctionnelle et évaluation expérimentale")
    R.p("Ce chapitre présente ce qui a été **réellement exécuté** le 17 décembre 2026. Aucune valeur chiffrée n'est estimée : lorsqu'une mesure manque, elle est déclarée « non mesurée » et un protocole est proposé (§ 5.8).")
    R.h2("5.1 Environnement et méthode de test")
    R.p("Les démonstrations ont été conduites sur une **base SQLite temporaire** (hors des bases application, démonstration et archive du projet, qui n'ont pas été touchées), avec le backend en mode `EXTRACTION_MODE=llm` (Ollama local, modèle `qwen2.5:1.5b-instruct`, délai de 90 s), `NOTIFICATIONS_MODE=simulation_only` et n8n désactivé. Le frontend Vite pointait vers cette API en mode réel (hors mock). Les captures d'écran ont été prises sur ces écrans par un navigateur Chrome piloté par le protocole DevTools (script `deliverables/_build/shoot.mjs`). La transcription utilisée est celle fournie par le projet (`backend/demo/transcription_demo.txt`, trois participants fictifs : Sara, Youssef, Amine).")
    R.h2("5.2 Parcours principal illustré")
    R.p("**Étape 1 — Création de la réunion.** L'écran d'import {{fig:s1a}} reçoit titre, participants et transcription ; le bouton « Charger exemple » insère la transcription de démonstration. **Étape 2 — Consultation** de la réunion et de ses propositions {{fig:s1}}.")
    R.fig(S + "/import.png", "s1a", "Import d'une réunion", width_cm=11.5, source="capture du prototype, 17/12/2026")
    R.fig(S + "/detail.png", "s1", "Détail de la réunion : transcription et propositions", width_cm=11.5, source="capture du prototype, 17/12/2026")
    R.p("**Étape 3 — Extraction et validation humaine.** L'extraction par Qwen a produit cinq propositions, chacune avec sa citation source. L'organisateur a corrigé une formulation (« Réviser » → « Rédiger les tests du module de validation »), approuvé deux propositions en leur affectant responsable et échéance, et rejeté une proposition non pertinente avec motif {{fig:s2}}.")
    R.fig(S + "/proposals.png", "s2", "Écran « Analyse des décisions » après validation humaine (2 approuvées, 1 rejetée, 2 en attente)", width_cm=12.6, source="capture du prototype, 17/12/2026")
    R.p("**Étape 4 — Suivi.** Les collaborateurs font avancer leurs actions : l'action de Sara a été soumise avec un lien de preuve (statut « En validation »), celle de Youssef a été bloquée avec un motif. Le suivi signale l'échéance dépassée de Sara (« retard ») {{fig:s3a}}. **Étape 5 — Revue finale** : l'organisateur dispose des boutons « Valider » et « Demander correction » {{fig:s3}}.")
    R.fig(S + "/actions.png", "s3a", "Suivi des actions (retard signalé)", width_cm=13, source="capture du prototype, 17/12/2026")
    R.fig(S + "/validation.png", "s3", "Validation des réalisations avec preuve", width_cm=12, source="capture du prototype, 17/12/2026")
    R.p("**Étape 6 — Traçabilité et tableau de bord.** L'historique affiche, pour chaque action, création, changements de statut et soumission avec acteur, horodatage et commentaire ; le tableau de bord agrège réunions, actions en cours, bloquées, en validation, validées et en retard {{fig:s4a}} et {{fig:s4}}.")
    R.fig(S + "/history.png", "s4a", "Historique et traçabilité", width_cm=12.5, source="capture du prototype, 17/12/2026")
    R.fig(S + "/dashboard.png", "s4", "Tableau de bord", width_cm=12.5, source="capture du prototype, 17/12/2026")
    R.h2("5.3 Résultat de l'extraction : règles et LLM sur une même transcription")
    R.p("La transcription de démonstration compte trois actions de référence (finalisation des maquettes par Sara ; tests du module par Youssef, formulés avec « envisage » ; vérification des accès, responsabilité ambiguë) et plusieurs phrases qui ne sont pas des actions (rappel du calendrier, remerciements). Le tableau {{tab:extr}} compare les deux moteurs. **Il s'agit d'une observation sur un seul texte et une seule exécution : elle illustre un comportement, elle ne constitue pas une évaluation statistique.**")
    R.table("extr", "Propositions produites sur la transcription de démonstration (17/12/2026, n = 1 texte)",
            ["Proposition", "Règles", "Qwen 2.5 1,5 B", "Jugement de l'équipe"],
            [("Finaliser les maquettes (Sara, 09/12/2026)", "Oui", "Oui", "Correct"),
             ("Tests du module de validation (Youssef)", "Oui, à clarifier (« Envisager de rédiger »)", "Oui, mais verbe altéré (« Réviser »)", "Correct ; le LLM déforme le sens → correction humaine"),
             ("Vérifier les accès à l'espace de démonstration", "Oui, à clarifier", "Oui, à clarifier", "Correct ; responsable ambigu bien signalé"),
             ("Reporter la démonstration interne", "Oui, non signalé", "Oui (« Rapport de la démonstration interne »), à clarifier", "Discutable : décision de report, pas une tâche ; intitulé LLM erroné"),
             ("Rappel du calendrier de la démonstration (Amine)", "Non", "Oui (« Rapport de la démonstration finale »)", "Faux positif du LLM (rejeté par l'organisateur)"),
             ("**Total propositions**", "**4**", "**5**", "—")],
            widths=[5.1, 3.3, 3.8, 4.2], size=8.4)
    R.p("**Lecture.** Sur les trois actions de référence, les deux moteurs en détectent trois (rappel 3/3 dans cet essai). La précision stricte du LLM est de 3/5 : deux propositions sont erronées ou discutables, dont un intitulé déformé. Le moteur à règles propose quatre éléments dont un discutable. Ces observations confirment l'intérêt des garde-fous : sans validation humaine, le modèle compact aurait créé une tâche inexistante. Elles montrent aussi que le modèle de 1,5 milliard de paramètres reste un point faible qualitatif.")
    R.h2("5.4 Mesures de performance et de robustesse")
    R.table("perf", "Mesures effectuées (une mesure par ligne sauf indication ; machine de développement, CPU, base temporaire)",
            ["Opération", "Résultat", "Commentaire"],
            [("Extraction LLM, transcription de 7 lignes (exécution 1)", "Échec : délai de 90 s dépassé (HTTP 502)", "Chargement à froid probable du modèle ; erreur explicite, aucune proposition créée"),
             ("Extraction LLM (exécution 2)", "114,2 s, 5 propositions", "Cible QFD ≤ 60 s **non atteinte**"),
             ("Extraction par règles (fonction `extract_actions`)", "176,7 ms, 4 propositions", "Une mesure, inclut le premier appel"),
             ("Corriger / approuver / rejeter une proposition", "1 414 / 92–159 / 111 ms", "La 1re valeur inclut une initialisation"),
             ("Changer le statut / soumettre une action", "85–306 ms / 102 ms", "Écritures + journal d'historique"),
             ("Tableau de bord", "135–408 ms", "Lecture agrégée"),
             ("Statut `DONE` inexistant", "HTTP 422", "Validation du schéma"),
             ("Écriture avec le rôle `viewer`", "HTTP 403", "Contrôle des droits"),
             ("Tests backend automatisés", "**240 / 240 réussis**", "pytest, 17/12/2026 ; dont tests de contrat, de transitions, de rôles"),
             ("Build frontend", "Réussi (17,1 s)", "`tsc -b && vite build`"),
             ("Validation hors ligne des workflows n8n", "Réussie", "3 workflows de simulation + 1 workflow e-mail contrôlé")],
            widths=[6.0, 4.6, 5.8], size=8.4)
    R.p("Ces mesures sont **ponctuelles** : elles décrivent un comportement sur une machine, pas une distribution. Le point critique est la **latence du LLM sur CPU** (près de deux minutes), incompatible avec un usage interactif sans accélération matérielle ou sans modèle plus léger / quantifié plus finement.")
    R.h2("5.5 Scénario de réunion en direct (prototype)")
    R.p("Un second scénario a été exécuté via l'API sur une réunion « en direct » : démarrage avec consentement (le refus d'un démarrage sans consentement est vérifié par le test automatisé `test_start_requires_explicit_consent`), ajout de quatre segments saisis manuellement avec locuteur, puis analyse forcée. Résultats observés : (1) l'appel Qwen a dépassé le délai de 90 s ; le système a **basculé automatiquement sur le moteur de règles** (`engine: rules-fallback`) et a continué ; (2) deux propositions ont été créées, « Finaliser les maquettes pour le 14 décembre 2026 » (confiance 95 %, responsable déduit du locuteur, « incertitude : responsable déduit de la 1re personne ») et « Aussi préparer le jeu de données de test » (confiance 60 %, responsable non identifié) ; (3) l'agent a posé **une seule** question en attente : « Qui est responsable de … ? » ; (4) aucune tâche n'a été créée — les propositions restent « non confirmées » ; l'organisateur doit les approuver {{fig:live2}}.")
    R.fig(S + "/livedemo.png", "live2", "Salle de réunion en direct : segments saisis, propositions non confirmées avec preuve et confiance", width_cm=12.4, source="capture du prototype, 17/12/2026")
    R.callout("Limite", "la voix n'a **pas** été testée (faster-whisper non installé sur le poste) ; la capture micro du navigateur, la transcription vocale, la synthèse vocale de l'agent et la précision de la diarisation (non implémentée) restent à valider en conditions réelles.", fill="FEF3C7", edge="D97706")
    R.h2("5.6 Automatisation n8n et notifications")
    R.p("Les workflows `M2A_ACTION_EVENT` et `M2A_ACTION_REMINDER` sont validés hors ligne (structure, routage, simulations). Selon `PROJECT_STATUS.md`, les événements `action.created` et `action.submitted` ont reçu une réponse HTTP 200 de l'instance n8n Cloud, avec `email_sent = false` ; `action.approved` et `action.blocked` avaient reçu un 404 `WEBHOOK_NOT_REGISTERED` sur l'URL de test (webhook non écouté), diagnostic documenté mais **non rejoué** dans ce rapport. L'envoi d'e-mails reste en **simulation** : aucune notification réelle n'a été émise pendant la rédaction.")
    R.h2("5.7 Gestion des erreurs et points restants")
    R.table("restes", "Points ouverts constatés",
            ["Point", "Nature", "Conséquence"],
            [("Latence du LLM (≈ 100 s sur CPU)", "Performance", "Usage direct dégradé ; repli sur règles"),
             ("Qualité du petit modèle (verbe altéré, faux positif)", "Qualité IA", "Validation humaine indispensable"),
             ("Reconnaissance vocale non installée / non testée", "Fonctionnalité", "Voix non démontrée"),
             ("Authentification par en-tête de rôle", "Sécurité", "Inutilisable en production"),
             ("Pas de test frontend automatisé ni de lint", "Qualité", "Régressions d'interface non détectées"),
             ("Origine de requêtes `GET /health` 404 non élucidée", "Diagnostic", "Sans effet fonctionnel (PROJECT_STATUS)"),
             ("Pas d'enquête utilisateur", "Validation", "Adéquation au besoin non démontrée")],
            widths=[6.6, 3.0, 6.8], size=8.6)
    R.h2("5.8 Indicateurs, formules et protocole de mesure reproductible")
    R.p("Les indicateurs ci-dessous sont définis avec leur formule, leur cible (SMART [5]) et leur état. Pour ceux qui ne sont pas encore mesurés, le protocole est précisé.")
    R.table("kpi1", "Indicateurs techniques et de qualité de l'extraction",
            ["Indicateur", "Formule", "Cible", "Valeur actuelle"],
            [("Rappel d'extraction", "actions de référence détectées / actions de référence", "≥ 90 %", "3/3 sur 1 texte — **non évalué** statistiquement"),
             ("Précision des propositions", "propositions correctes / propositions produites", "≥ 80 %", "LLM 3/5 ; règles 3/4 sur 1 texte"),
             ("Citation littérale", "propositions dont la citation est dans la transcription / total", "100 %", "100 % par construction (rejet applicatif) — contrôle sur échantillon à faire"),
             ("Tâches sans approbation", "actions créées sans `approve` / actions créées", "0 %", "0 % par construction, couvert par tests"),
             ("Durée d'extraction", "temps mur de `POST /extract`", "≤ 60 s", "114 s (n = 1) — **non atteinte**"),
             ("Transitions journalisées", "événements d'historique / transitions", "100 %", "Couvert par tests d'historique"),
             ("Tests réussis", "tests réussis / tests exécutés", "100 %", "**240 / 240**")],
            widths=[3.4, 5.6, 1.8, 5.6], size=8.3)
    R.callout("Protocole de mesure proposé (non encore exécuté)", "(1) constituer un corpus de 10 à 20 transcriptions françaises de réunions de 15 minutes, annotées indépendamment par deux personnes (accord inter-annotateurs calculé) ; (2) exécuter chaque moteur trois fois à graine fixe (température 0) et reporter médiane et écart interquartile ; (3) calculer rappel, précision et F1 avec appariement par citation, puis exactitude du responsable et de l'échéance ; (4) mesurer le temps de validation humaine par proposition ; (5) mesurer le taux d'erreur de mots (WER) de la reconnaissance vocale sur un échantillon audio français ; (6) administrer un questionnaire de Kano et une échelle d'utilisabilité (SUS) à au moins 30 utilisateurs.", fill="E8F0FE")


def ch6(R, F):
    R.h1("Chapitre 6 — Évaluation de l'innovation et perspectives")
    R.h2("6.1 Indicateurs de performance de l'innovation")
    R.p("Le cours [5] structure les indicateurs en quatre familles : intrants, processus, résultats, impact, et met en garde contre les indicateurs de vanité. Le tableau {{tab:kpi2}} applique cette grille ; les indicateurs d'**impact** ne peuvent pas être mesurés avant un pilote.")
    R.table("kpi2", "Indicateurs SMART de l'innovation (familles du cours [5])",
            ["Famille", "Indicateur (formule)", "Cible SMART", "Valeur / état"],
            [("Intrants", "Coût de licences logicielles (MAD)", "0 sur la durée du projet", "0 : pile libre (mesuré par inventaire)"),
             ("Intrants", "Alternatives de solution évaluées", "≥ 5 avant choix", "5 (§ 3.4)"),
             ("Intrants", "Effort de développement (commits)", "Suivi continu", "28 commits sur la branche au 17/12/2026"),
             ("Processus", "Durée du cycle idée → prototype", "≤ 15 jours (cadre du projet)", "15 jours documentés (prompts / contrat)"),
             ("Processus", "Taux de passage des alternatives (retenues / évaluées)", "—", "1 / 5"),
             ("Processus", "Tests automatisés réussis / exécutés", "100 %", "240 / 240"),
             ("Résultats", "Exigences réalisées / exigences définies", "≥ 80 % pour le MVP", "9 réalisées + 3 prototypes sur 14 (64 % complètes ; 86 % avec prototypes)"),
             ("Résultats", "Workflows n8n livrés et validés hors ligne", "3 de simulation + 1 e-mail contrôlé", "4 / 4 validés"),
             ("Impact", "Taux d'actions décidées effectivement consignées", "≥ 90 % après 4 semaines de pilote", "**Non mesuré**"),
             ("Impact", "Temps moyen de rédaction d'un compte rendu (min)", "−50 % vs référence mesurée", "**Non mesuré**"),
             ("Impact", "Taux d'actions terminées à l'échéance", "+20 points vs référence", "**Non mesuré**"),
             ("Impact", "Satisfaction (NPS / SUS)", "SUS ≥ 70", "**Non mesuré**")],
            widths=[2.2, 5.8, 3.8, 4.6], size=8.3, first_col_bold=True)
    R.h2("6.2 Valeur créée et atouts techniques")
    R.bullets(["**Gouvernance de l'IA** : la validation humaine est structurelle, pas optionnelle ; aucune tâche n'existe sans approbation ;",
               "**Preuve et traçabilité** : citation littérale, historique horodaté par acteur, revue finale, statut terminal ;",
               "**Confidentialité par conception** : LLM local, audio non conservé, e-mail réel désactivé par défaut avec liste blanche ;",
               "**Robustesse** : erreurs explicites, repli sur règles, cycle de vie contraint, 240 tests ;",
               "**Évolutivité du code** : migration additive, contrat d'API testé, séparation des profils de données."])
    R.h2("6.3 Faisabilité économique et modèle d'affaires potentiel")
    R.p("Le prototype n'entraîne aucun coût de licence. Un modèle d'affaires reste **hypothétique** et n'a pas été chiffré : (i) **déploiement sur site** facturé à l'installation et au support pour des organisations soucieuses de confidentialité ; (ii) **modèle « open core »** avec modules d'intégration payants ; (iii) **service managé** par abonnement par utilisateur, en concurrence directe avec les offres décrites au § 2.6 [16]–[19]. Les coûts réels (matériel d'inférence, maintenance, support) et le prix acceptable devront être étudiés par une enquête et une étude de marché.")
    R.h2("6.4 Analyse SWOT")
    R.table("swot", "Analyse SWOT de MEETING2ACTION AI (analyse de l'équipe)",
            ["Forces", "Faiblesses"],
            [("Validation humaine et preuve par citation ; traitement local ; cycle de vie tracé ; pile libre ; 240 tests ; n8n en simulation sûre", "Latence du LLM sur CPU ; qualité du petit modèle ; reconnaissance vocale non démontrée ; rôles de démonstration ; aucun test frontend ni CI")],
            widths=[8.2, 8.2], size=8.6, zebra=False, hdr_fill="16A34A")
    R.table("swot2", "Analyse SWOT (suite)",
            ["Opportunités", "Menaces"],
            [("Modèles locaux plus performants et quantifiés ; demande de souveraineté des données ; intégrations Teams / Zoom / Jira ; usage éducatif", "Concurrents établis et gratuits en entrée de gamme [16]–[19] ; évolution réglementaire sur les données vocales ; risque de rejet si l'IA se trompe ; dépendance à des projets libres")],
            widths=[8.2, 8.2], size=8.6, zebra=False, hdr_fill="D97706")
    R.h2("6.5 Limites, vie privée, consentement et éthique")
    R.p("**Vie privée.** Une réunion contient des données personnelles (voix, noms, engagements). Le prototype applique le consentement explicite avant le micro, ne conserve jamais l'audio, tient une liste blanche pour les e-mails et n'envoie rien par défaut. Ces mesures sont des principes de conception, non une conformité certifiée : la base légale, l'information des participants, la durée de conservation et le droit d'accès relèvent de la loi 09-08 et du RGPD [20][21] et nécessitent un avis juridique. **Attribution.** Une erreur d'attribution peut nuire à une personne : c'est pourquoi le responsable n'est retenu que s'il est nommé dans la citation. **Biais de la validation** : un organisateur pressé peut approuver sans lire (biais d'automatisation) ; une journalisation de la durée de revue serait utile. **Limites méthodologiques** : absence d'enquête, notes de la QFD et de la matrice établies par l'équipe, échantillon d'extraction réduit à un texte, un seul modèle testé.")
    R.h2("6.6 Passage à l'échelle")
    R.p("SQLite est adapté à un poste ; un déploiement multi-utilisateurs requiert PostgreSQL, une file de tâches pour isoler les appels au LLM, une authentification OIDC/JWT conservant les mêmes dépendances de route (comme le prévoit `roles.py`), des métriques et une CI. L'inférence peut être déportée sur un serveur GPU interne. Ces évolutions sont des **perspectives**, non des fonctions existantes.")
    R.h2("6.7 Perspectives d'amélioration")
    R.table("persp", "Améliorations proposées (futures, non implémentées)",
            ["Axe", "Amélioration", "Intérêt"],
            [("Reconnaissance vocale", "Installer et évaluer faster-whisper ; détection d'activité vocale ; mesure du WER sur du français marocain", "Rendre la voix démontrable"),
             ("Identification des locuteurs", "Diarisation et association locuteur → participant, toujours confirmée par l'humain", "Fiabiliser l'attribution"),
             ("Agent", "Dialogue vocal bidirectionnel borné ; reformulation des échéances relatives avec confirmation", "Réduire les ambiguïtés"),
             ("Modèle", "Comparer des modèles plus grands / quantifiés ; ajustement sur un corpus annoté", "Précision et latence"),
             ("Reporting", "Compte rendu exportable (PDF), synthèse hebdomadaire par responsable", "Valeur managériale"),
             ("Intégration", "Calendrier, Teams / Zoom, Jira, e-mail réel après audit de sécurité", "Adoption"),
             ("Qualité", "Tests d'interface, lint, CI, journalisation des métriques d'usage", "Piloter par la mesure")],
            widths=[3.2, 8.8, 4.4], size=8.6, first_col_bold=True)
    R.p("**Recherche et production.** Trois pistes de recherche se dégagent : l'évaluation de l'effet de la validation humaine sur la confiance et la qualité des décisions ; la mesure du compromis rappel / précision pour des modèles compacts en français ; la détection d'engagements implicites. Une mise en production exigerait un pilote encadré, une analyse d'impact sur la vie privée et un audit de sécurité.")


def conclusion(R):
    R.h1("Conclusion générale")
    R.p("**Problème traité.** Les décisions prises en réunion se perdent faute d'extraction, d'attribution et de suivi fiables. Le projet a cherché à les transformer en actions structurées, attribuées, suivies et validées, sans céder le contrôle à l'IA.")
    R.p("**Contributions.** (1) Une chaîne complète décision → proposition → approbation → action → revue → historique, adossée à un contrat d'API testé ; (2) un pipeline d'extraction local combinant un LLM compact, une validation applicative (citation littérale, responsable déduit de la citation) et un filet de règles ; (3) une machine à états à statut terminal et à traçabilité intégrale ; (4) un prototype de réunion en direct avec consentement, analyse incrémentale et agent de clarification borné ; (5) une analyse d'innovation fondée sur le cours : typologie, besoins, PESTEL, benchmark, SCAMPER, matrice pondérée, Kano, QFD et indicateurs SMART.")
    R.p("**Résultats démontrés.** 240 tests automatisés sur 240 réussis, build frontend et validation des workflows réussis, parcours complet exécuté sur l'interface réelle, erreurs 403 / 422 / 502 correctement gérées, repli sur règles observé en direct. **Limites.** Latence du LLM sur CPU (≈ 100 s), qualité du modèle compact (deux propositions erronées sur cinq dans l'essai), reconnaissance vocale non installée ni testée, authentification de démonstration, absence d'enquête utilisateur et d'évaluation statistique ; les indicateurs d'impact restent non mesurés.")
    R.p("**Développements futurs.** Évaluer la reconnaissance vocale et un modèle plus performant sur un corpus annoté, conduire un pilote avec Kano / SUS, remplacer l'authentification de démonstration, outiller la qualité (tests d'interface, CI) et n'activer l'e-mail réel qu'après audit. MEETING2ACTION AI démontre qu'une IA d'assistance peut s'insérer dans un flux de travail **sans court-circuiter l'humain** ; il reste à prouver, par la mesure, qu'elle crée de la valeur pour ses utilisateurs.")


REFS = [
    "Ramkaddam, I. (2026). *Chapitre 1 — Introduction à l'innovation*. Support du module « Ingénierie de l'innovation et digitalisation », ENSAH, TDIA3 – S5 (Ch1.pdf).",
    "Ramkaddam, I. (2026). *Chapitre 2 — Identification des besoins et détection des opportunités d'innovation*. ENSAH (ch2.pdf).",
    "Ramkaddam, I. (2026). *Chapitre 3 — Processus d'innovation et ingénierie de conception*. ENSAH (Ch3.pdf).",
    "Ramkaddam, I. (2026). *Chapitre 4 — Ingénierie de la qualité : méthode QFD*. ENSAH (Chapitre4_QFD_Cours.pdf).",
    "Ramkaddam, I. (2026). *Chapitre 5 — Indicateurs de performance de l'innovation*. ENSAH (Chapitre5_Indicateurs_Performance_Innovation.pdf).",
    "OCDE / Eurostat (2018). *Manuel d'Oslo 2018 : lignes directrices pour le recueil, la communication et l'utilisation des données sur l'innovation*, 4e éd. Paris : Éditions OCDE.",
    "Akao, Y. (1990). *Quality Function Deployment: Integrating Customer Requirements into Product Design*. Cambridge, MA : Productivity Press.",
    "Kano, N., Seraku, N., Takahashi, F., Tsuji, S. (1984). Attractive quality and must-be quality. *Journal of the Japanese Society for Quality Control*, 14(2), 39–48.",
    "Eberle, B. (1971). *SCAMPER: Games for Imagination Development*. Buffalo, NY : D.O.K. Publishers.",
    "Radford, A., Kim, J. W., Xu, T., Brockman, G., McLeavey, C., Sutskever, I. (2022). Robust Speech Recognition via Large-Scale Weak Supervision. arXiv:2212.04356.",
    "Qwen Team (2024). Qwen2.5 Technical Report. arXiv:2412.15115.",
    "Ollama. *Ollama — run large language models locally*. https://github.com/ollama/ollama (documentation consultée le 17/12/2026).",
    "Ramírez, S. *FastAPI documentation*. https://fastapi.tiangolo.com (consultée le 17/12/2026).",
    "SQLAlchemy project. *SQLAlchemy 2.0 documentation*. https://docs.sqlalchemy.org (consultée le 17/12/2026).",
    "n8n GmbH. *n8n documentation*. https://docs.n8n.io (consultée le 17/12/2026).",
    "Fireflies.ai. *Pricing* et page d'accueil. https://fireflies.ai/pricing ; https://fireflies.ai/ (consultées le 17/12/2026).",
    "Otter.ai. *Pricing* et page d'accueil. https://otter.ai/pricing ; https://otter.ai/ (consultées le 17/12/2026).",
    "Fellow. *Fellow — AI meeting assistant*, pages produit et tarifs. https://fellow.ai/ ; https://fellow.ai/pricing (consultées le 17/12/2026).",
    "Microsoft. *Get started with Copilot in Microsoft Teams meetings*. https://support.microsoft.com/office/get-started-with-copilot-in-microsoft-teams-meetings-0bf9dd3c-96f7-44e2-8bb8-790bedf066b1 (consulté le 17/12/2026).",
    "Parlement européen et Conseil de l'UE (2016). *Règlement (UE) 2016/679 (RGPD)*.",
    "Royaume du Maroc (2009). Dahir n° 1-09-15 du 18 février 2009 portant promulgation de la loi n° 09-08 relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel.",
    "Dépôt Git du projet MEETING2ACTION AI, branche `feature/realtime-meeting-assistant` (28 commits au 17/12/2026) ; fichiers `README.md`, `PROJECT_STATUS.md`, `docs/*.md`.",
    "Équipe MEETING2ACTION AI (2026). `docs/API_CONTRACT.md`, `docs/API_CONTRACT_REALTIME.md`, `docs/LLM_EXTRACTION.md`, `docs/REALTIME_DESIGN.md`, `n8n/README.md`.",
]


def references(R):
    R.h1("Références bibliographiques")
    R.p("Style : numérotation entre crochets, par ordre de citation dans le texte ; les pages web sont datées de leur consultation.", italic=True, size=9.5, color=GREY)
    for i, r in enumerate(REFS, 1):
        par = R.doc.add_paragraph(style="Puce")
        par.paragraph_format.left_indent = Cm(1.0); par.paragraph_format.first_line_indent = Cm(-1.0)
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT
        par.add_run(f"[{i}]  ").bold = True
        import re
        for tok in re.split(r"(\*[^*]+\*|`[^`]+`)", r):
            if not tok: continue
            if tok.startswith("*"):
                x = par.add_run(tok[1:-1]); x.italic = True
            elif tok.startswith("`"):
                x = par.add_run(tok[1:-1]); x.font.name = "Consolas"; x.font.size = Pt(9)
            else:
                par.add_run(tok)
        for x in par.runs: x.font.size = Pt(9.5) if x.font.size is None else x.font.size


def annexes(R):
    R.h1("Annexes")
    R.h2("Annexe A — Exemples d'appels API (données fictives)")
    R.code("""POST /api/meetings
{ "title": "Réunion de pilotage", "transcript": "Sara finalise les maquettes pour le 9 décembre 2026. ...",
  "participants": ["Sara", "Youssef", "Amine"] }

POST /api/meetings/{id}/extract            ->  { "proposals": [ {
   "text": "Finaliser les maquettes",
   "source_quote": "Sara finalise les maquettes pour le 9 décembre 2026.",
   "assignee": "Sara", "due_date": "2026-12-09",
   "needs_clarification": false, "status": "PROPOSED" }, ... ] }

POST /api/proposals/{id}/approve           { "reviewer": "Amine", "assignee": "Sara", "due_date": "2026-12-09" }
PATCH /api/actions/{id}/status  (X-Demo-Role: collaborator)   { "actor": "Sara", "status": "IN_PROGRESS" }
POST /api/actions/{id}/submit              { "actor": "Sara", "proof_link": "https://…", "comment": "Maquettes finalisées" }
POST /api/actions/{id}/review              { "reviewer": "Amine", "decision": "approve" }""")
    R.h2("Annexe B — Événement n8n et réponse simulée")
    R.code("""POST {N8N_WEBHOOK_URL}   (en-tête X-M2A-Webhook-Token : valeur lue côté serveur, jamais versionnée)
{ "event_id": "…uuid…", "event_type": "action.approved", "occurred_at": "2026-12-05T10:00:00Z",
  "meeting_id": "demo-meeting-001", "action_id": "demo-action-001",
  "title": "Finaliser les maquettes", "assignee": "Sara", "due_date": "2026-12-09" }

Réponse du workflow M2A_ACTION_EVENT :  HTTP 200, journal simulé { "email_sent": false, "log_mode": "simulation_only" }""")
    R.h2("Annexe C — Scénarios de test exécutés ou couverts")
    R.table("scen", "Scénarios de test",
            ["Réf.", "Scénario", "Résultat attendu", "Résultat observé le 17/12/2026"],
            [("S1", "Import de la transcription de démonstration puis extraction (règles)", "4 propositions", "4 propositions (176,7 ms)"),
             ("S2", "Extraction LLM (Qwen) de la même transcription", "Propositions valides, citations littérales", "5 propositions en 114 s ; 2 erronées / discutables"),
             ("S3", "Approbation / rejet / correction d'une proposition", "Action créée seulement à l'approbation", "Conforme"),
             ("S4", "Cycle TODO → IN_PROGRESS → BLOCKED → IN_PROGRESS → IN_REVIEW", "Transitions autorisées", "Conforme"),
             ("S5", "Statut inexistant (`DONE`)", "Rejet", "HTTP 422"),
             ("S6", "Écriture par le rôle `viewer`", "Rejet", "HTTP 403"),
             ("S7", "Timeout Ollama (mode API)", "Erreur explicite, aucune proposition", "HTTP 502 observé (1re exécution)"),
             ("S8", "Timeout Ollama (mode direct)", "Repli sur règles", "`rules-fallback`, 2 propositions"),
             ("S9", "Démarrage de session sans consentement", "Refus explicite", "Couvert par `test_start_requires_explicit_consent` (non rejoué manuellement)"),
             ("S10", "Suite automatisée complète", "100 % de réussite", "240 / 240")],
            widths=[1.2, 6.0, 4.2, 5.0], size=8.3, first_col_bold=True)
    R.h2("Annexe D — Paramètres de configuration (sans secret)")
    R.table("conf", "Variables d'environnement principales (backend/.env.example, config.py)",
            ["Variable", "Défaut", "Rôle"],
            [("`DATABASE_URL`", "SQLite locale (profil application)", "Base de données"),
             ("`CORS_ORIGINS`", "origines locales 5173 / 4173", "Origines front autorisées"),
             ("`EXTRACTION_MODE`", "`rules`", "`rules` ou `llm`"),
             ("`LLM_PROVIDER` / `LLM_MODEL`", "`stub` / `qwen2.5:1.5b-instruct`", "Fournisseur et modèle Ollama"),
             ("`LLM_TIMEOUT_SECONDS`", "30", "Délai des appels Ollama"),
             ("`N8N_WEBHOOK_URL`", "vide (désactivé)", "Cible des événements n8n"),
             ("`N8N_WEBHOOK_TOKEN`", "vide — **secret, jamais versionné**", "Jeton Header Auth"),
             ("`NOTIFICATIONS_MODE`", "`simulation_only`", "`real_email` exige aussi une liste blanche"),
             ("`NOTIFY_ALLOWED_RECIPIENTS`", "vide", "Destinataires autorisés (e-mail réel)"),
             ("`STT_PROVIDER` / `STT_MODEL`", "`faster-whisper` / `base`", "Reconnaissance vocale locale (optionnelle)"),
             ("`LIVE_ANALYSIS_DEBOUNCE_SECONDS`", "8", "Anti-rebond de l'analyse en direct")],
            widths=[5.6, 5.6, 5.2], size=8.4)
    R.h2("Annexe E — Reproduire les vérifications")
    R.code("""# Tests backend
cd backend ; ..\\.venv\\Scripts\\python.exe -m pytest
# Build frontend
cd frontend ; npm run build
# Workflows n8n (hors ligne)
python n8n\\scripts\\validate_workflows.py ; python n8n\\scripts\\validate_real_email_workflow.py
# Lancement local (profil application) : backend :8000 + frontend :5173
.\\scripts\\start_all.ps1 -DataProfile application
# Régénérer ce rapport (schémas, DOCX, PDF) : voir deliverables\\_build\\""")
