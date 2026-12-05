# STATUS_FRONTEND

## Correction TypeScript — 2026-12-05
- Cause: `availableStatuses` in `src/pages/ActionsTracking.tsx` was inferred as the complete `ActionStatus[]` after enumerating object keys and casting, but `onStatusChange` only accepts statuses supported by `PATCH /api/actions/{id}/status`.
- Fix: introduced `ActionStatusUpdate`, derived from the shared `ActionStatus` and restricted to `TODO`, `IN_PROGRESS`, and `BLOCKED`; reused it for the API request and UI callback. The dropdown now filters only those editable values through the existing transition map.
- Business states remain unchanged: `TODO`, `IN_PROGRESS`, `BLOCKED`, `IN_REVIEW`, and `APPROVED`. Final approval remains in the review flow, not the collaborator's status-update dropdown.

## Vérifications
- Avant correction, `npm run build` reproduisait `TS2345` à `src/pages/ActionsTracking.tsx(303,55)`.
- Après correction, `npm run build` : **PASS** (`tsc -b` et `vite build`, code de sortie 0).
- Aucun script de test ni fichier de test frontend n'est défini dans le projet ; aucun test automatisé séparé n'a donc été lancé.
