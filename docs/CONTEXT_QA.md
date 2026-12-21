# Vérifier le contexte d’une réunion

La démo Vercel utilise des règles. En local, Ollama peut compléter l’extraction de chaque lot. Dans les deux modes, le serveur vérifie les citations et recalcule les dates explicites. Une mention comme « January 10 » reste dans la citation sans année inventée. Une proposition ne crée aucune action sans approbation.

La mémoire est reconstruite à partir des segments antérieurs de cette réunion et des propositions revues. Elle conserve les titulaires de périmètres IA, le tour précédent pour les pronoms et les citations utiles. Les réponses de clarification sont liées à une proposition. Les décisions, blocages et fins de travail déclarées restent consultables séparément. Un remplacement explicite peut marquer le choix précédent comme remplacé. Les droits, échéances et statuts d’une tâche approuvée restent sous contrôle humain.

## Essai manuel

Ouvrir une réunion neuve par exemple avec Ahmed et Sara. Saisir chaque phrase séparément, puis attendre le prochain cycle d’analyse. Vérifier l’extrait et le statut proposé. Pour relancer les scénarios automatisés depuis backend, utiliser `python -m pytest tests/test_meeting_context.py`.

| Cas | Saisie ou geste | Résultat attendu |
|---|---|---|
| 1 | Ahmed prend en charge la partie IA. Il faudra intégrer le LLM. | Ahmed suggéré, citation du rôle à vérifier |
| 2 | Ahmed will take care of the AI part. We will use an LLM for the intelligent assistant. | Une responsabilité, aucun livrable LLM ajouté |
| 3 | Ahmed handles the AI module. He will implement the RAG pipeline. | Antécédent immédiat, aucune date demandée |
| 4 | We could use Azure. | Aucune décision ferme |
| 5 | We have decided to use Azure. Ahmed will implement the RAG pipeline by January 10, 2027. | Décision distincte, tâche proposée au 10 janvier 2027 |
| 6 | Ahmed handles the AI module. Ahmed will work on the LLM. Ahmed is responsible for the intelligent assistant. | Une seule responsabilité dans ce contexte |
| 7 | Ahmed will implement the RAG pipeline. Ahmed will test the RAG pipeline. | Deux travaux distincts |
| 8 | We decided to use Azure. We decided to use AWS instead of Azure. | Choix Azure marqué comme remplacé |
| 9 | The RAG pipeline is blocked by missing access. We must request access to the server. | Blocage, question ciblée sur la demande d’accès |
| 10 | Rejeter un test, renommer puis approuver une intégration | Une seule tâche créée |

## Micro et confidentialité

Sur le serveur de démonstration, Whisper est désactivé. Si le navigateur permet la reconnaissance française sur l’appareil, le bouton de téléchargement du français apparaît si nécessaire. Avec le consentement des participants, cocher la case puis cliquer sur « Dicter une phrase ». Corriger et ajouter le texte. Le navigateur doit accepter le traitement local. Aucune reconnaissance distante de secours n’est activée. En local avec Whisper, tester sur silence, parole et pause, puis vérifier noms et dates avant approbation.

## Limites

Les règles sont sensibles à la formulation et aux erreurs de transcription. Les paraphrases de périmètre et les pronoms ne couvrent pas toutes les ambiguïtés. Une correction de segment peut exiger le rejet d’une ancienne proposition. Vérifier manuellement les conflits et les décisions antérieures. Le coût de relecture augmente avec la longueur de la réunion. Aucun historique supplémentaire n’est envoyé à un fournisseur externe.

Les tests de notification passent par les aperçus et la simulation. Vérifier le mode simulation_only avant chaque essai et les exécutions n8n après les transitions. Un accusé de simulation ne prouve aucune réception dans une boîte mail.
