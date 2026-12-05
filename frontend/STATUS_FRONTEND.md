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
- Échec observé : après import d'une nouvelle réunion, l'extraction mock retourne `0` proposition. `mockApi.meetings.extract` ne renvoie que les propositions préchargées pour les réunions de démonstration ; l'extraction réelle FastAPI n'a pas été testée.
- Compatibilité contrat corrigée : `DashboardMetrics` correspond maintenant aux champs de `GET /api/dashboard`; les compteurs de réunions et d'actions en cours sont calculés depuis les routes de réunions/actions existantes, plutôt qu'attendus du backend.
- `npm run build` après cette correction : **PASS**.
- `.env.example` vérifié : contient uniquement l'URL locale de l'API et `VITE_USE_MOCK=true`, aucun secret. Ce fichier est conservé comme exemple utile ; passer `VITE_USE_MOCK=false` pour appeler FastAPI.
- `frontend/dist` est ignoré par Git. `*.tsbuildinfo`, `vite.config.js` et `vite.config.d.ts` restent non suivis et ne sont pas ajoutés (sorties générées).

## État d'intégration
Le frontend est **prêt à commencer l'intégration FastAPI au niveau du contrat** ; les routes et structures utilisées ont été comparées à `docs/API_CONTRACT.md`, y compris la correction du tableau de bord. L'intégration HTTP réelle, CORS et la persistance restent à vérifier quand le backend sera disponible. Le mode mock garde la limite d'extraction signalée ci-dessus. Ne pas fusionner avant que le backend soit prêt et que le test bout en bout soit répété contre FastAPI.
