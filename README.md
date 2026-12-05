# MEETING2ACTION AI — kit de lancement

**Objectif :** prototype fonctionnel pour un module d'innovation numérique, réalisable en 15 jours avec 4 CLI.

## Démarrage
1. Décompresser ce kit, ouvrir PowerShell dans le dossier du kit.
2. Vérifier `git --version` et `git config user.name` / `git config user.email`.
3. Exécuter `powershell -ExecutionPolicy Bypass -File .\setup.ps1` depuis le dossier du kit uniquement si vous lui faites confiance (lire le script avant).
4. Ouvrir **quatre fenêtres PowerShell différentes** (voir `COMMANDES_POWERSHELL.md`).
5. Coller le prompt du fichier correspondant à l'agent dans sa console CLI.
6. Laisser Copilot intégrer uniquement lorsque les 3 autres branches ont été committées.

## Règles métier
Voir `docs/API_CONTRACT.md`.

## Secrets et accès distants
- Ne pas mettre les clés dans les prompts, captures, README ou dépôt Git.
- Ne pas donner de droits administrateur Windows aux agents.
- Dans n8n Cloud en essai gratuit, l'API n8n peut être indisponible : importer le JSON manuellement, après vérification.
- Une action GitHub distante, un déploiement ou une modification du compte n8n requiert une autorisation humaine explicite.
