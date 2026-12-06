# STATUS_FRONTEND

## Correction TypeScript — 2026-12-05
- Cause: `availableStatuses` in `src/pages/ActionsTracking.tsx` was inferred as the complete `ActionStatus[]` after enumerating object keys and casting, but `onStatusChange` only accepts statuses supported by `PATCH /api/actions/{id}/status`.
- Fix: introduced `ActionStatusUpdate`, derived from the shared `ActionStatus` and restricted to `TODO`, `IN_PROGRESS`, and `BLOCKED`; reused it for the API request and UI callback. The dropdown now filters only those editable values through the existing transition map.
- Business states remain unchanged: `TODO`, `IN_PROGRESS`, `BLOCKED`, `IN_REVIEW`, and `APPROVED`. Final approval remains in the review flow, not the collaborator's status-update dropdown.

## Vérifications
- Avant correction, `npm run build` reproduisait `TS2345` à `src/pages/ActionsTracking.tsx(303,55)`.
- Après correction, `npm run build` : **PASS** (`tsc -b` et `vite build`, code de sortie 0).
- Aucun script de test ni fichier de test frontend n'est défini dans le projet ; aucun test automatisé séparé n'a donc été lancé.

## Vérification fonctionnelle — 2026-12-05
- Vite démarré sur `http://127.0.0.1:3000` avec `VITE_USE_MOCK=true` ; réponse HTTP `200`. Vérification interactive avec Chromium/Playwright, sans backend réel.
- **19/20** contrôles navigateur réussis : redirection initiale, cinq pages/navigation, mode mock, validation des champs requis, chargement et soumission du formulaire d'exemple, édition d'une proposition, transitions `IN_PROGRESS → BLOCKED → IN_PROGRESS`, soumission `IN_REVIEW`, approbation par le flux responsable vers `APPROVED`. Aucune erreur runtime React ni console n'a été observée.
- Échec observé le 2026-12-05 : après import d'une nouvelle réunion, l'extraction mock retournait `0` proposition. Défaut résolu le 2026-12-06 (voir la section « Correction extraction mock » ci-dessous) ; l'extraction réelle FastAPI n'a pas été testée.
- Compatibilité contrat corrigée : `DashboardMetrics` correspond maintenant aux champs de `GET /api/dashboard`; les compteurs de réunions et d'actions en cours sont calculés depuis les routes de réunions/actions existantes, plutôt qu'attendus du backend.
- `npm run build` après cette correction : **PASS**.
- `.env.example` vérifié : contient uniquement l'URL locale de l'API et `VITE_USE_MOCK=true`, aucun secret. Ce fichier est conservé comme exemple utile ; passer `VITE_USE_MOCK=false` pour appeler FastAPI.
- `frontend/dist` est ignoré par Git. `*.tsbuildinfo`, `vite.config.js` et `vite.config.d.ts` restent non suivis et ne sont pas ajoutés (sorties générées).

## État d'intégration
Le frontend est **prêt à commencer l'intégration FastAPI au niveau du contrat** ; les routes et structures utilisées ont été comparées à `docs/API_CONTRACT.md`, y compris la correction du tableau de bord. L'intégration HTTP réelle, CORS et la persistance restent à vérifier quand le backend sera disponible. Ne pas fusionner avant que le backend soit prêt et que le test bout en bout soit répété contre FastAPI.

## Correction extraction mock — 2026-12-06
- La transcription d'exemple est maintenant une fixture partagée entre le formulaire et le mock API. L'extracteur reconnaît son contenu exact après normalisation des espaces et réutilise les quatre propositions de démonstration attendues.
- La seconde transcription de démonstration préchargée produit uniquement la proposition explicite « Déployer la preview vendredi », marquée à clarifier car aucun responsable n'est nommé. Toute transcription qui ne correspond pas à une fixture prédéfinie retourne zéro proposition ; aucune détection approximative par mots-clés n'est faite.
- Les propositions mock sont ajoutées au stockage simulé avec des identifiants propres à la réunion. Une nouvelle extraction restitue les mêmes propositions sans doublons.
- `npm run build` : **PASS**.
- Tests Chromium/Playwright : **7/7 PASS** — quatre propositions pour le formulaire d'exemple, réextraction stable sans doublons, fixture Alpha, action de la réunion hebdomadaire, aucune fausse proposition pour un texte arbitraire proche, aucune erreur runtime ou console.
- Le défaut mock relevé au bilan précédent est résolu. L'intégration réelle avec FastAPI, CORS et la persistance restent non vérifiées en l'absence du backend.

## Intégration réelle React + FastAPI — 2026-12-06
- Vite exécuté sur `http://127.0.0.1:5173` avec `VITE_API_BASE_URL=http://localhost:8000/api`, `VITE_USE_MOCK=false` et `VITE_DEMO_ROLE=organizer`. Le client envoie `X-Demo-Role`; le preflight navigateur/CORS est accepté.
- Chromium réel a parcouru import de la réunion de démonstration, extraction réelle de 4 propositions, approbation avec attribution, transition `TODO → IN_PROGRESS`, soumission `IN_REVIEW` et approbation finale `APPROVED`. Les requêtes API ont répondu 200, le rendu principal était visible et aucune erreur console/runtime n'a été observée.
- Défaut constaté puis corrigé : la transcription du bouton « Charger exemple » différait de `backend/demo/transcription_demo.txt` et produisait des titres incorrects. Les deux modes utilisent maintenant la fixture canonique et les propositions mock reflètent les propositions API.
- La page Historique mappe les événements backend (`action.created`, `action.status_changed`, `action.submitted`, `action.changes_requested`, `action.approved`) vers les libellés français ; vérification Chromium des six événements.
- `npm run build` : **PASS**. `scripts/test_integration.ps1 -RunLiveApi` : **PASS, code de sortie 0**. Chromium/Playwright était disponible pour ce test réel ; les anciens tests mock `7/7` restent historiques.
