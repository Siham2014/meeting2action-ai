# SOURCES ET VALIDATION — MEETING2ACTION AI

Date des vérifications : **17/12/2026**. Dépôt : branche `feature/realtime-meeting-assistant`.
Livrables : `Rapport_Academique_MEETING2ACTION_AI.docx/.pdf` (39 pages A4 : liminaires p. 1–7, chapitres 1–6 + conclusion p. 8–36, références et annexes p. 37–39) et `Presentation_MEETING2ACTION_AI.pptx/.pdf` (9 diapositives 16:9).
Scripts de génération (reproductibles) : `deliverables/_build/`.

## 1. Références académiques
| N° | Source | Usage |
|---|---|---|
| [1]–[5] | Supports de cours Ch1 à Ch5 de Prof. I. Ramkaddam (`references/cours/*.pdf`) | typologie, besoins, Market Pull / Tech Push, PESTEL, processus d'innovation, SCAMPER, matrice pondérée, QFD, indicateurs SMART |
| [6] | Manuel d'Oslo 2018 (OCDE/Eurostat) | types d'innovation |
| [7] Akao 1990 ; [8] Kano et al. 1984 ; [9] Eberle 1971 | QFD, Kano, SCAMPER | méthodes |
| [10] Radford et al. 2022 (arXiv:2212.04356) ; [11] Qwen2.5 Technical Report (arXiv:2412.15115) | Whisper, Qwen | technologies |
| [12]–[15] | Documentation Ollama, FastAPI, SQLAlchemy 2.0, n8n | technologies |
| [16]–[19] | Pages publiques Fireflies, Otter, Fellow, Microsoft Copilot Teams (consultées le 17/12/2026) | benchmark |
| [20] RGPD ; [21] Loi 09-08 (Dahir 1-09-15) | cadre juridique (principes seulement, pas d'avis juridique) | vie privée |
| [22], [23] | dépôt Git et documents du projet | preuves techniques |

Les références [6]–[11], [20], [21] sont citées de mémoire bibliographique (titre, auteurs, année) et **n'ont pas été rouvertes** pendant la rédaction ; vérifier pagination, éditeur et numéros d'article avant dépôt.

## 2. Preuves techniques (exécutées le 17/12/2026)
- Tests backend `pytest` : **240 réussis, 0 échec** (le total vient de `--collect-only` ; `pytest.ini` masque la ligne de synthèse). Un passage intermédiaire avait donné 2 échecs sur `test_agent` et `test_team_notifications` pendant que l'autre session modifiait le dépôt ; ils ont réussi ensuite.
- Frontend : `npm run build` réussi (JS 308,79 ko / 87,10 ko gzip). Aucun test frontend, lint non configuré.
- n8n : `validate_workflows.py` et `validate_real_email_workflow.py` réussis (hors ligne).
- Scénario réel sur base SQLite **temporaire** (backend :8011, frontend :5199, arrêtés ensuite) :
  - extraction LLM : 1re exécution en échec (délai 90 s, HTTP 502), 2e réussie en 114,2 s avec 5 propositions ; règles : 4 propositions en 176,7 ms ;
  - workflow humain complet, erreurs 422 (statut `DONE`) et 403 (rôle `viewer`) ;
  - réunion en direct : repli `rules-fallback` après dépassement Ollama, 2 propositions, 1 question d'agent.
- Bases de données du projet non modifiées (archive : 13 réunions, 42 propositions, 10 actions, 105 événements ; empreinte SHA-256 inchangée). Aucun code applicatif modifié.
- Captures d'écran : prises sur l'application réelle (base temporaire).

## 3. Affirmations non vérifiées ou limites
- **Reconnaissance vocale / micro** : faster-whisper non installé, non testé.
- **E-mail réel** : jamais envoyé ; workflow validé uniquement hors ligne.
- **n8n Cloud** : réponses HTTP 200 / 404 citées depuis `PROJECT_STATUS.md`, non rejouées.
- **Qualité d'extraction** : une seule transcription, une seule exécution (3/5 précis, rappel 3/3). Pas d'évaluation statistique.
- **Impact** (temps gagné, adoption, satisfaction) : **non mesuré** ; protocole proposé au § 5.8 du rapport.
- Poids de la QFD, notes de la matrice pondérée, SWOT, carte d'empathie et besoins : **jugements de l'équipe**, aucune enquête ni entretien.
- Benchmark : « non mentionné » ne signifie pas « absent » ; pages d'éditeurs susceptibles d'évoluer.
- Aucune analyse juridique (RGPD, loi 09-08) : principes de conception seulement.
- Authentification de production, déploiement, CI : non réalisés.

## 4. Éléments à compléter (placeholders)
1. **Noms des membres 2 et 3** de l'équipe (couverture du rapport, diapositive 1) : seul « Siham AL YASSOUL » est connue (git).
2. **Encadrant** : « Prof. I. RAMKADDAM » provient du prompt, marqué « à confirmer ».
3. **Remerciements** : modèle à personnaliser.
4. **Gabarit de rapport de stage / logos OCP ou 1337** : `references/templates/` était **vide** ; aucun modèle antérieur n'a pu être suivi. La couverture est une mise en page bleu et blanc générique conforme au prompt.
5. **Logos** : UAE (`uae.ac.ma/sites/default/files/logo.png`, 291×90 px, résolution faible) et ENSAH (archive « logo officiel » du site ensah.ma) téléchargés depuis les sites officiels ; à remplacer par vos fichiers haute définition si disponibles.
6. Après ouverture dans Word, faire **Ctrl+A puis F9** si la table des matières ou les renvois semblent périmés (champs mis à jour via Word avant export).

## 5. Contrôles de conformité
- Rapport : 39 pages au total (≈ 29 pages pour les chapitres 1–6 et la conclusion), 20 figures et 23 tableaux légendés, références numérotées [1]–[23], table des matières, listes des figures / tableaux / abréviations, styles de titre, A4 portrait, justifié, entièrement modifiable. Chaque page a été rendue en image et inspectée.
- Présentation : exactement 9 diapositives, 16:9, formes natives et captures réelles, notes de présentation en français sur les 9 diapositives, **animations (`p:timing`, fondu et volet) et transitions (fondu, poussée, volet) présentes dans le XML de chaque diapositive**, lues sans erreur par PowerPoint ; PDF exporté et inspecté.
- Séparation faits / méthodes / hypothèses / perspectives : statut « implémenté / prototype / simulé / non réalisé » explicite (tableau 13 du rapport, diapositives 5 et 7).
