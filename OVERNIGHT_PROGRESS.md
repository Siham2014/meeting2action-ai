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
