# STATUS_LLM — Revue et intégration du moteur Ollama

**Date :** 2026-12-06 · **Branche examinée :** `feature/llm-extraction` · **Commit examiné :** `a9281b4`

## Résultats

- Le contrat `docs/API_CONTRACT.md` est inchangé par rapport à `main`.
- La suite backend a réussi : **168 tests passés**. Un avertissement amont Starlette/httpx reste présent.
- L'intégration HTTP complète avec SQLite temporaire a réussi : santé, CORS, extraction rules, approbation, cycle de vie, historique et dashboard.
- Le test réel avec Ollama local (`qwen2.5:1.5b-instruct`) et SQLite temporaire a produit deux propositions UTF-8 valides : Sara avec échéance `2026-12-12`, Youssef, sans proposition pour la discussion de recrutement, et `needs_clarification=false` pour les deux. Aucune action n'est créée avant approbation humaine.
- Le mode `rules` conserve les quatre propositions attendues sur la transcription de démonstration.
- Le build frontend TypeScript/Vite a réussi. Le dépôt ne définit pas de script de test frontend; `npm run lint` n'a pas pu démarrer, car la commande `eslint` n'est pas installée ni déclarée dans `frontend/package.json`.
- Le diagnostic UTF-8 a isolé un problème de page de code dans l'entrée PowerShell utilisée pour le premier essai : les accents étaient convertis en `?` avant l'appel HTTP. Avec un texte UTF-8 valide, les octets JSON retournés sont corrects. Aucun défaut d'encodage API n'a été reproduit.
- Les trois bases SQLite passent `PRAGMA integrity_check` : application, démo et archive. Les empreintes de la base démo et de l'archive sont inchangées; la base application, ouverte par un serveur déjà actif, a conservé sa taille et sa date de modification. Aucun test n'a écrit dans ces bases.

## Suite

La branche peut être fusionnée dans `main` sans push ni déploiement. La limite de validation restante est le lint frontend indisponible faute de dépendance configurée; le build frontend et les tests backend sont verts.
