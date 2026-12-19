"""Page de garde, pages liminaires, chapitres 1 et 2."""
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx_helpers import *

TEAM = ["Siham AL YASSOUL", "[Nom du membre 2 — à compléter]", "[Nom du membre 3 — à compléter]"]


def shade_par(par, fill):
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def cover(R, logos):
    d = R.doc
    t = d.add_table(rows=1, cols=3); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    wd = (5.2, 5.6, 5.6)
    for i, w in enumerate(wd): t.rows[0].cells[i].width = Cm(w)
    # logo UAE en haut à gauche, ENSAH en haut à droite
    c0, c1, c2 = t.rows[0].cells
    p0 = c0.paragraphs[0]; p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p0.add_run().add_picture(logos["uae"], width=Cm(4.9))
    p2 = c2.paragraphs[0]; p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p2.add_run().add_picture(logos["ensah"], width=Cm(3.1))
    R.p("", after=6)
    R.p("Université Abdelmalek Essaâdi", bold=True, size=17, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    R.p("École Nationale des Sciences Appliquées d'Al Hoceïma (ENSAH)", bold=True, size=13.5, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    bar = R.p("", after=10); shade_par(bar, "1D4ED8"); bar.paragraph_format.line_spacing = 0.25
    R.p("Parcours : Ingénieur TDIA3 — Semestre S5", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    R.p("Module : Ingénierie de l'innovation et digitalisation", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    R.p("Année universitaire : 2026–2027", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, after=26)
    R.p("RAPPORT DE PROJET D'INNOVATION", bold=True, size=12.5, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
    R.p("MEETING2ACTION AI", bold=True, size=34, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    band = R.p("Conception et développement d'un assistant intelligent de réunion pour la transformation des décisions en actions traçables",
               bold=True, size=15, color=RGBColor(255, 255, 255), align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
    shade_par(band, "0B1F44"); band.paragraph_format.left_indent = Cm(0.2); band.paragraph_format.right_indent = Cm(0.2)
    band.paragraph_format.space_before = Pt(6); band.paragraph_format.line_spacing = 1.3
    R.p("", after=30)
    box = d.add_table(rows=1, cols=2); box.alignment = WD_TABLE_ALIGNMENT.CENTER; box.autofit = False
    a, b = box.rows[0].cells
    a.width = Cm(8.2); b.width = Cm(8.2)
    pa = a.paragraphs[0]; pa.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = pa.add_run("Réalisé par\n"); r.bold = True; r.font.color.rgb = BLUE; r.font.size = Pt(11)
    for n in TEAM:
        r = pa.add_run(n + "\n"); r.font.size = Pt(11)
    pb = b.paragraphs[0]; pb.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = pb.add_run("Encadrant\n"); r.bold = True; r.font.color.rgb = BLUE; r.font.size = Pt(11)
    r = pb.add_run("Prof. I. RAMKADDAM\n"); r.font.size = Pt(11)
    r = pb.add_run("(à confirmer)\n"); r.italic = True; r.font.size = Pt(9.5); r.font.color.rgb = GREY
    for c in (a, b):
        set_cell_bg(c, "F3F7FD"); set_cell_borders(c, "BFD0EA", 6)
    cell_margins(box, 100, 100, 160, 120)
    R.p("", after=24)
    R.p("Les noms entre crochets sont des champs modifiables à compléter avant dépôt.", italic=True, size=9, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER)


def front(R):
    R.h1("Remerciements")
    R.p("Nous tenons à exprimer notre gratitude à **Prof. I. RAMKADDAM** (encadrant, sous réserve de confirmation) pour les enseignements du module « Ingénierie de l'innovation et digitalisation », qui ont fourni le cadre méthodologique de ce rapport : typologie de l'innovation, analyse des besoins, processus d'innovation, méthode QFD et indicateurs de performance.")
    R.p("Nos remerciements vont également à l'équipe pédagogique de l'ENSAH et de l'Université Abdelmalek Essaâdi pour l'environnement de formation, ainsi qu'à nos camarades de la filière TDIA3 pour leurs retours lors des démonstrations intermédiaires.")
    R.p("Enfin, nous remercions les communautés des projets libres sur lesquels repose le prototype — FastAPI, SQLAlchemy, React, Ollama, Qwen, Whisper et n8n — dont la documentation publique a rendu possible la réalisation d'un prototype complet dans un délai de quinze jours.")
    R.callout("À compléter", "ce texte est un modèle ; l'équipe peut y ajouter les personnes et organismes à remercier nommément.", fill="FEF3C7", edge="D97706")

    R.h1("Résumé")
    R.p("Les réunions de travail produisent des décisions que l'on oublie, des tâches sans responsable ni échéance et un suivi dispersé. **MEETING2ACTION AI** est un prototype d'assistant de réunion qui transforme une transcription (importée ou saisie en direct) en propositions d'actions structurées — texte, citation source, responsable, échéance, indicateur de doute — puis impose une **validation humaine** avant toute création de tâche. Les tâches approuvées suivent une machine à états (À faire, En cours, Bloqué, En validation, Validé) avec soumission de preuve, revue finale et journal d'historique complet.")
    R.p("Le système repose sur un frontend React/TypeScript, un backend FastAPI avec persistance SQLite, un modèle de langage compact exécuté localement (Qwen 2.5 1,5 B via Ollama) encadré par une validation applicative et un moteur de règles de secours, ainsi que des workflows n8n en mode simulation. Un module de réunion en direct (consentement explicite, segments de transcription, agent de clarification borné, notifications contrôlées) a été ajouté en fin de projet.")
    R.p("L'analyse suit la démarche du cours : typologie d'innovation (innovation de produit et d'organisation à degré adjacent), besoins explicites, implicites et latents, PESTEL, benchmark, SCAMPER, matrice pondérée, modèle de Kano, maison de la qualité (QFD) et indicateurs SMART. Les vérifications réalisées le 17 décembre 2026 montrent 240 tests automatisés réussis sur 240, un build frontend et une validation des workflows n8n réussis. Une observation sur une transcription unique montre que le petit modèle local produit des faux positifs (2 propositions sur 5), ce qui justifie la validation humaine ; aucune évaluation statistique ni enquête utilisateur n'a encore été menée.", after=4)
    R.p("**Mots-clés :** innovation numérique, assistant de réunion, extraction d'actions, validation humaine, LLM local, QFD, FastAPI, n8n.", size=10.5)

    R.h1("Abstract", page_break=False)
    R.p("Meetings generate decisions that are forgotten, tasks without owner or deadline, and scattered follow-up. **MEETING2ACTION AI** is a meeting-assistant prototype that turns a transcript (imported or typed live) into structured action proposals — text, source quote, owner, deadline, uncertainty flag — and then enforces **human approval** before any task exists. Approved tasks follow a state machine (To do, In progress, Blocked, In review, Approved) with proof submission, final review and a complete audit trail.")
    R.p("The system combines a React/TypeScript frontend, a FastAPI backend with SQLite persistence, a compact locally-run language model (Qwen 2.5 1.5B via Ollama) wrapped by an application-level validation layer and a rules-based safety net, and n8n workflows running in simulation mode. A live-meeting module (explicit consent, transcript segments, bounded clarification agent, controlled notifications) was added at the end of the project. Checks run on 17 December 2026 show 240/240 automated tests passing. A single-transcript observation shows that the small local model yields false positives (2 of 5 proposals), which motivates the human-in-the-loop design; no statistical evaluation or user survey has been carried out yet.")
    R.p("**Keywords:** digital innovation, meeting assistant, action extraction, human-in-the-loop, local LLM, QFD, FastAPI, n8n.", size=10.5)


def abbreviations(R):
    R.p("Liste des abréviations", bold=True, size=14, color=NAVY, after=6, align=WD_ALIGN_PARAGRAPH.LEFT)
    rows = [("API", "Application Programming Interface"), ("ASR / STT", "Reconnaissance automatique de la parole / Speech-to-Text"),
            ("CNDP", "Commission Nationale de contrôle de la protection des Données à caractère Personnel (Maroc)"),
            ("CRUD", "Create, Read, Update, Delete"), ("HoQ", "House of Quality (Maison de la Qualité)"),
            ("KPI", "Key Performance Indicator"), ("LLM", "Large Language Model (modèle de langage)"),
            ("MVP", "Minimum Viable Product"), ("OIC", "Objet intermédiaire de conception"),
            ("PESTEL", "Politique, Économique, Socioculturel, Technologique, Écologique, Légal"),
            ("QFD", "Quality Function Deployment"), ("REST", "Representational State Transfer"),
            ("SMART", "Spécifique, Mesurable, Atteignable, Réaliste, Temporel"), ("RGPD", "Règlement général sur la protection des données")]
    R.table("abr", "Abréviations utilisées", ["Sigle", "Signification"], rows, widths=[3.0, 13.4], size=9, first_col_bold=True)


# =============================== CHAPITRE 1 ===============================
def ch1(R):
    R.h1("Chapitre 1 — Introduction générale et contexte du projet")
    R.h2("1.1 Contexte : la réunion comme lieu de décision")
    R.p("Dans les organisations, la réunion est le moment où se prennent les décisions collectives : arbitrages de calendrier, répartition de tâches, validation de choix techniques. Or la valeur d'une réunion ne tient pas à ce qui s'y dit mais à ce qui en est **réellement exécuté** ensuite. Entre la parole et l'action, la chaîne est fragile : la décision n'est pas consignée, ou l'est de manière imprécise ; la tâche n'a pas de responsable nominatif ; l'échéance est implicite ; le suivi se disperse entre messageries, tableurs et mémoire individuelle.")
    R.p("Le développement du télétravail et des réunions hybrides a multiplié les échanges oraux tout en dispersant leurs traces. Les outils de transcription automatique sont désormais courants, mais transcrire n'est pas décider : une transcription brute reste un texte long, non structuré, que personne ne relit. Le véritable besoin se situe en aval — **extraire, attribuer, valider et suivre** les engagements.")
    R.h2("1.2 Problématique")
    R.p("Les pertes de décisions, les actions oubliées et le suivi lacunaire coûtent du temps et de la confiance. Automatiser l'extraction par intelligence artificielle est tentant, mais une IA qui crée seule des tâches expose à des erreurs d'attribution, à des « hallucinations » et à une perte de contrôle de l'organisateur. La question centrale du projet est donc la suivante :")
    R.callout("Question de recherche", "Comment transformer automatiquement les échanges d'une réunion en actions structurées, attribuées, suivies et validées, tout en assurant la fiabilité des décisions grâce à une supervision humaine ?", fill="E8F0FE")
    R.p("Cette question se décline en trois sous-questions : (i) quelle chaîne de traitement permet d'obtenir des propositions exploitables à partir d'un modèle compact exécuté localement ? (ii) quels garde-fous garantissent qu'aucune tâche n'existe sans approbation humaine ? (iii) quel cycle de vie et quelle traçabilité assurent que l'action décidée est réellement réalisée ?")
    R.h2("1.3 Motivation et objectifs")
    R.p("Le projet répond à une double motivation. **Pédagogique** : appliquer, sur un cas réel d'ingénierie logicielle, la démarche d'innovation du module (identification du besoin, idéation, convergence, prototypage, expérimentation). **Professionnelle** : concevoir un prototype crédible d'« IA assistée par l'humain », sans dépendance à un service cloud payant.")
    R.bullets([
        "**O1 — Extraire** des propositions d'actions (texte, citation littérale, responsable, échéance) à partir d'une transcription ;",
        "**O2 — Valider** : imposer l'approbation, la correction ou le rejet explicite par l'organisateur ;",
        "**O3 — Suivre** : gérer un cycle de vie contrôlé (soumission, preuve, revue finale) avec historique intégral ;",
        "**O4 — Automatiser prudemment** : émettre des événements vers n8n en mode simulation, sans envoi réel non autorisé ;",
        "**O5 — Étendre** à la réunion en direct (transcription incrémentale, agent de clarification), dans le respect du consentement.",
    ])
    R.h2("1.4 Utilisateurs cibles et périmètre")
    R.p("Les utilisateurs visés sont les **organisateurs de réunion** (chefs de projet, responsables d'équipe) et les **collaborateurs** chargés d'actions ; un rôle de **lecteur** (jury) offre une consultation seule. Le périmètre est un MVP local : réunions de quinze minutes environ, langue française, une organisation, aucun déploiement public. Sont **hors périmètre** : l'authentification de production, l'intégration native aux visioconférences, l'identification automatique des locuteurs et toute notification réelle par défaut.")
    R.h2("1.5 Contribution et positionnement de l'innovation")
    R.p("La contribution n'est pas un algorithme nouveau mais une **combinaison de composants existants** autour d'un principe de gouvernance : l'IA propose, l'humain dispose. Selon la typologie du cours {{tab:typo}} [1], MEETING2ACTION AI relève d'une **innovation de produit** (service logiciel nouveau pour une organisation donnée), d'une **innovation de procédé** (chaîne décision → action tracée) et d'une **innovation organisationnelle** (rôles, validation, revue finale). Son degré de nouveauté est **adjacent** : on exploite des technologies existantes (LLM, reconnaissance vocale, workflows) pour un besoin existant dans un contexte précis. Ce n'est ni une innovation de rupture ni radicale ; il n'existe pas, à ce stade, de preuve de marché.")
    R.table("typo", "Positionnement de MEETING2ACTION AI dans la typologie d'innovation du cours [1]",
            ["Critère (cours)", "Application au projet", "Statut"],
            [("Innovation de produit", "Service d'assistance qui transforme une transcription en actions structurées", "Prototype fonctionnel"),
             ("Innovation de procédé", "Chaîne unique proposition → approbation → action → revue → historique", "Implémentée"),
             ("Innovation organisationnelle", "Rôles organisateur / collaborateur / lecteur, revue finale obligatoire", "Implémentée (rôles de démonstration)"),
             ("Innovation de commercialisation", "Aucun modèle de distribution défini", "Non traité"),
             ("Degré de nouveauté", "Adjacente : technologies existantes recombinées", "Analyse"),
             ("Incrémentale / rupture / radicale", "Ni rupture ni radicale ; amélioration de la pratique du compte rendu", "Analyse")],
            widths=[4.2, 8.4, 3.8], size=9)
    R.h2("1.6 Méthodologie et organisation du rapport")
    R.p("Le rapport distingue systématiquement quatre natures d'information : les **faits du projet** (code, tests, historique Git, mesures réalisées), les **méthodes académiques** issues du cours, les **hypothèses analytiques** (notes, pondérations, personas reconstitués a posteriori) et les **améliorations futures**. Chaque chapitre reprend un jalon du processus d'innovation {{fig:process}} : le chapitre 2 explore le besoin, le chapitre 3 conçoit la solution, le chapitre 4 décrit son implémentation, le chapitre 5 présente la démonstration et l'évaluation, le chapitre 6 en tire un bilan et des perspectives.")
    R.callout("Convention de lecture", "**[Implémenté]** : fonctionnalité présente dans le code et couverte par des tests ou observée ; **[Prototype]** : présente mais non validée en conditions réelles ; **[Simulé]** : comportement volontairement factice (aucun envoi réel) ; **[Futur]** : proposition non réalisée.", fill="F1F5F9", edge="64748B")


# =============================== CHAPITRE 2 ===============================
def ch2(R, F):
    R.h1("Chapitre 2 — Analyse des besoins et opportunité d'innovation")
    R.p("Conformément au cours [2], l'innovation débute par la compréhension des utilisateurs : qui est concerné, quels problèmes sont non résolus, quelles solutions existent déjà. Aucun entretien ni sondage n'a été mené auprès d'utilisateurs réels ; l'analyse ci-dessous repose sur l'observation de la pratique des réunions, sur la documentation publique des solutions concurrentes et sur le raisonnement de l'équipe. Les éléments reconstitués sont signalés comme tels.")
    R.h2("2.1 Parties prenantes et carte des acteurs")
    R.p("La carte des acteurs du cours [3] invite à regarder au-delà de l'utilisateur final : utilisateurs secondaires, équipes internes, fournisseurs, régulateurs, concurrents. La figure {{fig:stake}} situe les acteurs de MEETING2ACTION AI.")
    R.fig(F + "/f_stake.png", "stake", "Carte des acteurs et parties prenantes", width_cm=13.0)
    R.table("acteurs", "Rôles et attentes des principaux acteurs (analyse de l'équipe)",
            ["Acteur", "Rôle dans le système", "Attente principale"],
            [("Organisateur (chef de projet)", "Crée la réunion, lance l'extraction, approuve / rejette, effectue la revue finale", "Ne rien perdre, garder le contrôle"),
             ("Collaborateur responsable", "Fait avancer ses actions, soumet une preuve", "Savoir précisément quoi faire et pour quand"),
             ("Participant", "Contribue à la réunion, peut répondre à l'agent", "Ne pas être surchargé de relances"),
             ("Direction / jury (viewer)", "Consulte tableau de bord et historique", "Visibilité sur l'avancement et la traçabilité"),
             ("Fournisseurs techniques", "Ollama / Qwen, n8n Cloud, navigateur", "Usage conforme, aucune clé exposée"),
             ("Régulateur (CNDP, RGPD)", "Cadre le traitement des données personnelles", "Consentement, minimisation, finalité")],
            widths=[3.8, 7.2, 5.4], size=8.8)
    R.h2("2.2 Pratique actuelle et points de douleur")
    R.p("Dans la pratique usuelle, un participant prend des notes, rédige un compte rendu, puis relance par message. Cinq points de douleur ressortent de cette pratique (analyse de l'équipe, non quantifiée) :")
    R.bullets(["**Décisions non consignées** ou consignées de manière ambiguë (« on verra ») ;",
               "**Actions sans responsable nominatif** ni échéance ;",
               "**Suivi dispersé** (messagerie, tableur, mémoire) et blocages invisibles ;",
               "**Absence de preuve** de réalisation et de revue finale ;",
               "**Charge de rédaction** du compte rendu, souvent reportée."])
    R.p("La carte d'empathie {{fig:empathy}} synthétise le point de vue d'un persona fictif, conformément à l'outil du cours [3]. Il s'agit d'un OIC d'exploration (hypothèses à valider par entretiens), non d'un résultat d'enquête.")
    R.fig(F + "/f_empathy.png", "empathy", "Carte d'empathie du persona « Amine, chef de projet » (reconstitution)", width_cm=13.5)
    R.h2("2.3 Typologie des besoins : explicites, implicites, latents")
    R.p("Le cours [2] distingue les besoins **explicites** (exprimés, généralement dans un cahier des charges), **implicites** (ressentis mais non exprimés car jugés évidents) et **latents** (non encore identifiés, source d'enthousiasme). Le contrat fonctionnel du projet (docs/API_CONTRACT.md) tient lieu de cahier des charges explicite.")
    R.table("besoins", "Classification des besoins de MEETING2ACTION AI",
            ["Type", "Besoin", "Trace dans le projet"],
            [("Explicite", "Transformer une transcription en propositions avec extrait source", "Contrat API : `POST /api/meetings/{id}/extract`"),
             ("Explicite", "Valider / rejeter / corriger avant création de tâche", "`approve`, `reject`, `PATCH proposals` ; tests dédiés"),
             ("Explicite", "Suivre l'avancement, soumettre, revue finale, historique", "Machine à états ; `/history` ; tableau de bord"),
             ("Implicite", "Ne jamais créer de tâche à l'insu de l'organisateur", "Aucune route de création directe d'action"),
             ("Implicite", "Garder les échanges confidentiels", "LLM local (Ollama) ; audio jamais écrit sur disque"),
             ("Implicite", "Pouvoir corriger une erreur d'IA", "Édition de proposition avant approbation"),
             ("Latent", "Que l'assistant pose une question quand une information manque", "Agent de clarification borné (prototype)"),
             ("Latent", "Savoir pourquoi une proposition existe (preuve, confiance)", "Citation littérale + score de confiance (prototype)")],
            widths=[2.2, 8.0, 6.2], size=8.8, first_col_bold=True)
    R.h2("2.4 Déclencheurs : Market Pull et Technology Push")
    R.p("Le cours [2] oppose le **Market Pull** (le besoin du marché précède la solution) au **Technology Push** (une technologie cherche ses usages) et met en garde contre le modèle « Over the Wall », où l'on livre une solution techniquement séduisante sans besoin avéré. MEETING2ACTION AI est un cas **mixte** : le *pull* est le besoin récurrent de ne pas perdre les décisions ; le *push* est la disponibilité récente de modèles de langage compacts exécutables localement et de la reconnaissance vocale ouverte [10][11]. Le risque *Over the Wall* est réel : faute d'entretiens utilisateurs, l'adéquation au besoin n'est pas démontrée, ce qui constitue une limite assumée (§ 6.5).")
    R.h2("2.5 Analyse PESTEL")
    R.p("Le tableau {{tab:pestel}} applique la grille PESTEL du cours [2]. Les éléments réglementaires sont des références générales à vérifier par un juriste avant tout usage réel.")
    R.table("pestel", "Analyse PESTEL appliquée à un assistant de réunion local",
            ["Facteur", "Constat / hypothèse", "Impact sur le projet"],
            [("Politique", "Soutien public aux politiques de transformation numérique et d'IA (à documenter par source officielle)", "Contexte favorable, non quantifié"),
             ("Économique", "Les concurrents facturent par utilisateur et par mois (ex. Otter Pro, Fireflies Business) [16][17]", "Argument de coût pour une solution locale et libre"),
             ("Socioculturel", "Réunions hybrides, culture de l'écrit partagé, méfiance envers l'enregistrement", "Besoin de consentement explicite et de contrôle"),
             ("Technologique", "LLM compacts locaux (Qwen 2.5) [11], ASR ouverte (Whisper) [10], workflows low-code (n8n) [15]", "Rend le prototype faisable sans cloud payant"),
             ("Écologique", "Inférence locale sur CPU, sans centre de données dédié ; moins de déplacements grâce aux réunions à distance", "Impact modéré, non mesuré"),
             ("Légal", "Données personnelles : loi 09-08 (Maroc) [21], RGPD [20] ; consentement à l'enregistrement", "Consentement explicite, audio non conservé, liste blanche de destinataires")],
            widths=[2.6, 8.0, 5.8], size=8.8, first_col_bold=True)
    R.h2("2.6 Étude du marché et comparaison avec les solutions existantes")
    R.p("Le marché des « AI notetakers » est occupé par des services cloud matures. Le tableau {{tab:bench}} compare **uniquement des fonctionnalités vérifiées** sur les pages publiques des éditeurs, consultées le **17 décembre 2026** ; la mention « non mentionné » signifie que la fonction n'apparaît pas sur les pages consultées, sans prétendre qu'elle n'existe pas.")
    R.table("bench", "Benchmark concurrentiel — fonctionnalités vérifiées (sources [16]–[19], consultées le 17/12/2026)",
            ["Critère", "Fireflies.ai", "Otter.ai", "Fellow", "Teams Copilot", "MEETING2ACTION AI"],
            [("Transcription de réunion", "Oui, 100+ langues", "Oui, live + identification des locuteurs", "Oui", "Oui (transcription non requise pour Copilot)", "Saisie / STT local optionnel"),
             ("Résumé IA", "Oui", "Oui", "Oui", "Oui (recap)", "Non (hors périmètre)"),
             ("Détection d'actions", "Oui (items d'action, suivi de tâches)", "Oui (captées et assignées)", "Oui (items d'action IA)", "Oui (suggère des actions)", "Oui — avec citation littérale"),
             ("Validation humaine obligatoire avant création de tâche", "Non mentionné", "Non mentionné", "Non mentionné", "Non mentionné", "**Oui** (aucune tâche sans approbation)"),
             ("Revue finale + statut terminal tracé", "Non mentionné", "Non mentionné", "Non mentionné", "Non mentionné", "**Oui** (IN_REVIEW → APPROVED)"),
             ("Traitement local du LLM", "Non mentionné (service cloud, SOC 2 / GDPR)", "Non mentionné", "Non mentionné (SOC 2 / GDPR)", "Non (service Microsoft)", "**Oui** (Ollama local)"),
             ("Intégrations / écosystème", "Nombreuses", "Salesforce, HubSpot, Zapier, Jira…", "Zoom, Teams, Meet, Slack…", "Teams / Microsoft 365", "n8n (simulation) seulement"),
             ("Maturité / licence", "SaaS, offre gratuite limitée", "SaaS, 300 min gratuites / mois", "SaaS, offre gratuite", "Teams Premium ou licence Copilot", "Prototype étudiant, libre")],
            widths=[3.0, 2.5, 2.6, 2.3, 2.8, 3.2], size=7.6, first_col_bold=True)
    R.p("**Lecture objective.** MEETING2ACTION AI est **similaire** aux solutions établies sur le cœur fonctionnel (détection d'actions à partir d'une transcription) et leur est **inférieur** en maturité, en nombre d'intégrations, en qualité de transcription et en échelle. Sa **différenciation potentielle** tient à la combinaison de quatre choix : validation humaine obligatoire, preuve par citation littérale, revue finale avec journal, traitement local. Cette combinaison n'est pas prouvée unique : les pages consultées ne permettent pas d'exclure que certains concurrents proposent des mécanismes comparables dans leurs offres payantes ou leur documentation détaillée.")
    R.h2("2.7 Exigences fonctionnelles et non fonctionnelles")
    R.table("exig", "Exigences et statut de réalisation",
            ["Réf.", "Exigence", "Statut"],
            [("EF1", "Importer une transcription et créer une réunion", "Implémenté"),
             ("EF2", "Extraire des propositions (mode règles ou LLM)", "Implémenté"),
             ("EF3", "Éditer, approuver ou rejeter une proposition ; créer l'action à l'approbation", "Implémenté"),
             ("EF4", "Suivre l'action : statuts, blocage, soumission, revue, historique", "Implémenté"),
             ("EF5", "Tableau de bord et historique de traçabilité", "Implémenté"),
             ("EF6", "Émettre des événements vers n8n (simulation)", "Implémenté / simulé"),
             ("EF7", "Réunion en direct : consentement, segments, analyse incrémentale", "Prototype (STT non installé ici)"),
             ("EF8", "Agent de clarification borné", "Prototype"),
             ("EF9", "Notifications e-mail contrôlées", "Prototype (simulation par défaut)"),
             ("ENF1", "Aucune tâche sans approbation humaine", "Implémenté, testé"),
             ("ENF2", "Confidentialité : traitement local, audio non persisté", "Implémenté (par défaut)"),
             ("ENF3", "Robustesse : erreurs explicites (400/403/404/409/422/502)", "Implémenté, testé"),
             ("ENF4", "Authentification de production", "**Non réalisé** (rôles de démonstration)"),
             ("ENF5", "Montée en charge, hébergement multi-utilisateurs", "**Non réalisé**")],
            widths=[1.6, 10.2, 4.6], size=8.8, first_col_bold=True)
