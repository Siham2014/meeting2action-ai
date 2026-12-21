# Journal de la refonte

## 01 · Audit

Branche feature/decision-studio issue de 649e31a. Les livrables académiques non suivis restent hors du périmètre. Aucun changement backend, aucune promotion en production, aucun envoi réel.

L’entrée redirige vers le tableau de bord. Le titre est répété, le bouton mobile est masqué et le mode de démonstration manque de contexte. Conserver les routes, composants métier et contrats API. Concevoir une onde 3D qui se précise quand un engagement passe en revue. Examiner les recommandations Vercel et les outils de test Microsoft. Prochaine étape, captures de référence et développement du système visuel.

## 02 · Système visuel et premier rendu

Capture originale dans docs/studio/before.jpg. Composition en encre et corail, Manrope variable et Instrument Serif. WebGL2 et GLSL natifs, dessin instancié et SVG de repli. La première compilation GLSL a révélé un mot réservé. Correction vérifiée par capture. Navigation mobile, préférences, scène du tableau de bord, étapes des actions et vue interactive de la réunion intégrées.

Les sept tests frontend et la compilation Vite passent. En cours, contrôle axe et captures multi-écrans. Le port 8000 est occupé par un autre service. Le frontend local utilise http://127.0.0.1:3178 avec FastAPI sur 8126 et un nouveau SQLite de test hors Git. Notifications externes coupées.

## 03 · Intégration et tests

Les boîtes de dialogue natives remplacent les prompts. Le profil utilisateur garde les préférences sur cet appareil. La revue initialise les participants avant les autres lectures. La première visite a signalé un HTTP 500. Le parcours complet a réussi après séquencement, sans erreur console. Axe a détecté un nom accessible qui différenciait AI du nom visible et un lien peu distinct. Les deux ont été corrigés.

Les vérifications Chrome couvrent l’import, l’extraction, l’annulation, l’approbation, le suivi, la soumission, la revue, le rechargement et le clavier. Nouveau passage requis pour validation-mobile, un contrôle à 390 px a signalé un dépassement de 158 px. Les autres mesures sont sans dépassement. La salle de réunion a présenté les deux propositions attendues, avec l’API locale.

## 04 · Première preview et optimisation

Le commit 1fd2b70 est sur feature/decision-studio. Première preview vérifiée dans Chrome sur https://meeting2action-c0qpx3uc0-sihama.vercel.app avec le parcours d’accueil, la santé de l’API et les sept indicateurs. Le dépassement mobile ne se reproduit plus après stabilisation du rendu. Les 17 vues, le parcours de validation et les contrôles de mouvement et de repli SVG passent.

Premier affichage distant mesuré à 12,896 s sur ce poste. Optimisations en vérification avec chargement différé des dix routes de travail, préchargement des polices, compilation du shader après affichage et réduction du coût des images lentes. La salle permet de parcourir les éléments détectés. Les tests échouent désormais en cas de violation axe ciblée.

## 05 · Code vérifié et publié sur GitHub

52ce9b4 est poussé sur feature/decision-studio. Les 7 tests, TypeScript, Vite, les 17 vues et les 8 étapes du parcours passent. Le test de rendu confirme le SVG, le mouvement réduit et la largeur de validation jusqu’à 320 px. La navigation entre deux propositions dans la salle mobile et la reprise automatique passent également. Le script initial descend à 69,11 Ko gzip. Preview finale en cours, puis vérification à distance et publication des captures.

## 06 · Livraison

[Preview finale](https://meeting2action-r5bgz5n7c-sihama.vercel.app) READY. Vercel demande une session authentifiée. Accueil HTTP 200, WebGL, parcours, tableau de bord rechargé avec sept indicateurs et API de santé HTTP 200 vérifiés. Premier contenu distant observé à 7,964 s. Le rapport [FRONTEND_3D_REDESIGN_REPORT](docs/FRONTEND_3D_REDESIGN_REPORT.md) contient les captures, résultats et limites. Aucun déploiement de production ni courriel. Prochaine étape avant diffusion, profiler la latence, vérifier les appareils physiques et tester sur un backend distant isolé.

## 07 · Dictée française

La branche contient 0de7af4 pour la dictée et fad4eee pour la relecture. [Preview](https://meeting2action-dd4ffb1ib-sihama.vercel.app/meetings/live) READY. Reconnaissance réelle d’une piste synthétique et correction avant analyse vérifiées. Microphone physique et moteur hors ligne non vérifiés. Voir [le protocole, les limites et la capture](docs/LIVE_BROWSER_DICTATION.md). Production inchangée.
