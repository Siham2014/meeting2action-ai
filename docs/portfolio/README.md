# MEETING2ACTION AI

[Démo publique · Public demo](https://meeting2action-ai.vercel.app) · [Code source](https://github.com/Siham2014/meeting2action-ai/tree/main) · [API](https://meeting2action-api.vercel.app/api/health)

## Français

Une réunion se termine avec une décision, mais qui en est responsable et quand faut-il livrer ? MEETING2ACTION AI transforme une transcription en propositions traçables. Chaque proposition cite le passage d'origine. Si le responsable ou le délai manque, l'assistant pose une question. L'organisateur corrige ou rejette la proposition avant toute attribution.

Le tableau de bord met en évidence les blocages et les échéances. La personne assignée peut soumettre une preuve de réalisation. Le responsable de la revue accepte le résultat ou demande une correction. L'historique conserve ces transitions.

**Architecture.** React et TypeScript communiquent avec FastAPI via HTTPS. En local, le navigateur convertit les échantillons audio en WAV mono à 16 kHz. faster-whisper produit le texte. Ollama exécute Qwen 2.5 1.5B pour proposer des actions structurées, puis les règles métier contrôlent leur cohérence. Après sauvegarde, FastAPI transmet à n8n Cloud les créations, blocages, soumissions et approbations. Chaque blocage ou soumission déclenche aussi un rappel simulé. La revue finale permet de simuler une notification par responsable. Deux confirmations identiques ont produit une seule exécution de notification pendant le test en ligne. Aucun e-mail réel n’a été envoyé.

**Défi et résultat.** Les fonctions Vercel ne partageaient pas leurs fichiers SQLite temporaires. La démo utilise désormais des instantanés privés par navigateur et vérifie la version avant chaque remplacement. Le parcours testé en ligne va de la création d'une réunion à l'approbation finale. La démo utilise la saisie texte et les règles déterministes. Utiliser uniquement des données fictives.

**Prochaines étapes.** Ajouter l'authentification et le partage par équipe, migrer vers PostgreSQL, puis évaluer le taux d'erreur de transcription sur un corpus français annoté.

## English

Meeting notes often record a decision without an owner or deadline. MEETING2ACTION AI links proposed tasks to their source passages and asks targeted follow-up questions. An organizer reviews the proposals before anyone receives an assignment.

The dashboard highlights blockers and due dates. Assignees submit evidence of completion, and reviewers accept the work or request changes. A timeline records each transition.

**Architecture.** A React and TypeScript client calls FastAPI over HTTPS. The local audio pipeline converts browser samples to 16 kHz mono WAV for faster-whisper. Ollama runs Qwen 2.5 1.5B to suggest structured tasks. Application rules check the output before human review. After a save, FastAPI sends creation, blocking, submission and final approval events to n8n Cloud. Blocking and submission also trigger simulated reminders. In a live test, two identical notification requests produced one workflow execution. Email delivery is disabled.

**Challenge and outcome.** Independent serverless instances could lose track of meetings between requests. Private, version-checked SQLite snapshots now preserve each browser's demo workspace. Online tests covered creation through final approval, including a separate live text session with clarification. The public demo uses deterministic rules and manual input. Use fictional data only.

**Next steps.** Introduce authenticated teams, move shared workloads to PostgreSQL and measure transcription accuracy on annotated French meeting audio.

## Captures de production · Production screenshots

![Tableau de bord et échéances · Dashboard and deadlines](dashboard.png)

![Propositions et citations · Proposals and source passages](proposals.png)

![Suivi des actions · Action tracking](actions.png)

[Configuration et limites · Deployment notes](../DEPLOYMENT.md)

## Contexte de réunion / Meeting context

FR — L’assistant peut relier une responsabilité IA à une tâche explicite sur un LLM, conserver la citation et signaler un choix remplacé. La dictée locale dépend du navigateur. [Scénarios de vérification](../CONTEXT_QA.md).

EN — The assistant can link an explicitly assigned AI role to an LLM task, preserve the supporting quote and mark a superseded decision. On-device dictation requires browser support. Human approval creates the task.
