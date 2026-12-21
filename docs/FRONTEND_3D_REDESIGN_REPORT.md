# MEETING2ACTION AI · De la parole à l’action

Branche [feature/decision-studio](https://github.com/Siham2014/meeting2action-ai/tree/feature/decision-studio). La refonte initiale [1fd2b70](https://github.com/Siham2014/meeting2action-ai/commit/1fd2b70) conserve les contrats HTTP, le backend et la validation humaine.

![Accueil interactif dans Chrome](studio/hero.jpg)

## Un même signal pour quatre étapes

La forme en relief évoque un signal de parole. Sur l’accueil, quatre commandes permettent d’explorer la conversation, la décision, la validation et le résultat. Chaque étape explique ce que l’organisateur peut faire. Le corail guide le regard sur fond encre. Le papier ivoire des écrans de travail donne la priorité au texte. Manrope variable et Instrument Serif sont servis localement.

Le tableau de bord transforme la proportion de résultats validés en forme et en progression chiffrée. Dans la salle, les données du serveur alimentent les interventions, les décisions repérées, les propositions à vérifier et les tâches créées. On peut parcourir une catégorie et reprendre le suivi automatique. Le niveau audio vient du micro quand il est actif. L’interface distingue le moteur à règles de l’analyse LLM selon les informations reçues. La création de tâche exige toujours une approbation.

![Salle de réunion en saisie manuelle](studio/live.jpg)

## Parcours et captures

Les vues locales proviennent de Chrome avec une API FastAPI de test et des données fictives. Les captures illustrent différentes exécutions, les totaux peuvent varier.

| Étape | Captures |
| --- | --- |
| Découvrir | [Avant](studio/before.jpg) · [Accueil mobile](studio/mobile.jpg) · [Repli SVG](studio/fallback.jpg) |
| Piloter | [Tableau de bord](studio/dashboard.jpg) · [Tablette](studio/tablet.jpg) · [Mobile](studio/dashboard-mobile.jpg) |
| Préparer | [Salle](studio/setup.jpg) · [Import](studio/import.jpg) · [Import mobile](studio/import-mobile.jpg) |
| Participer | [Direct mobile](studio/live-mobile.jpg) · [Détail](studio/detail.jpg) |
| Décider | [Propositions](studio/proposals.jpg) · [Affectation](studio/approval.jpg) · [Revue](studio/review.jpg) |
| Suivre | [Actions](studio/actions.jpg) · [Validation](studio/validation.jpg) · [Livraison](studio/delivery.jpg) |
| Vérifier | [Journal](studio/history.jpg) · [Journal mobile](studio/history-mobile.jpg) · [Préférences](studio/settings.jpg) |

La navigation mobile conserve les accès aux espaces de travail. La préparation indique les champs à compléter et rappelle le consentement. Les dialogues natifs permettent l’annulation au clavier. Le suivi filtre les actions par état. Les préférences de mouvement restent sur cet appareil. Les notifications restent intégrées aux écrans existants.

## Architecture et choix techniques

- React et TypeScript chargent dix écrans de travail à la demande avec Suspense. Le texte et les commandes peuvent apparaître avant la compilation graphique.
- [WebGL2](https://developer.mozilla.org/en-US/docs/Web/API/WebGL2RenderingContext) dessine les courbes répétées par instanciation. Le programme GLSL de [signal.ts](../frontend/src/lib/signal.ts) calcule les sommets, la projection et les couleurs. Une seule forme procédurale ne nécessite ni modèle téléchargé ni moteur de scène supplémentaire. WebGPU, calcul généraliste et post-traitement restent hors du chemin critique.
- [Signal.tsx](../frontend/src/components/Signal.tsx) limite la résolution, ralentit le rendu après plusieurs images coûteuses, suspend le dessin hors écran et libère les ressources au démontage. Le SVG prend le relais si WebGL2 échoue. La réduction de mouvement stabilise le rendu tout en permettant de changer d’étape.
- Les transitions CSS, le pointeur et les changements d’état React assurent les interactions. Les contrôles et leur signification restent accessibles dans le DOM.

## Ressources évaluées

Les consignes externes ont servi de listes de contrôle. Aucun script de compétence externe installé ni exécuté. Aucun accès supplémentaire aux comptes.

- [Web Design Guidelines de Vercel Labs](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines), version consultée 1.1.0. Revue des libellés, du focus, du clavier et du mouvement. Licence de redistribution du guide individuel non confirmée, aucun contenu du guide intégré.
- [Playwright CLI de Microsoft](https://github.com/microsoft/playwright-cli/tree/main/skills/playwright-cli). Méthode de navigation et d’inspection reprise avec [Playwright](https://github.com/microsoft/playwright) sous Apache-2.0 et axe en développement. Les dépôts des éditeurs permettent de suivre les évolutions des outils.
- [Three.js Skills](https://github.com/full-stack-skills/threejs-skills), projet communautaire Apache-2.0, consulté pour les options de rendu. L’implémentation native tient dans un petit programme GLSL. Le maintien d’une couche 3D supplémentaire apporterait peu à cette scène.
- [Alche](https://alche.studio) a servi de référence pour le rythme visuel. Les formes, le code et la composition sont propres au projet.

## Livraison vérifiée

Le [commit applicatif 52ce9b4](https://github.com/Siham2014/meeting2action-ai/commit/52ce9b4) est sur la branche dédiée. [Preview finale](https://meeting2action-r5bgz5n7c-sihama.vercel.app) du projet meeting2action-ai, statut READY, authentification Vercel requise. Aucune promotion en production.

![Capture de la preview authentifiée](studio/preview.jpg)

## Contrôles et mesures

| Contrôle | Résultat | Observation |
| --- | --- | --- |
| Tests unitaires frontend | PASS | 7 sur 7, audio et réponses d’attribution |
| TypeScript et build | PASS | tsc -b, Vite 7.3.8 |
| Chrome et axe, studio.mjs | PASS | 17 vues, 1440 × 900, 390 × 844 et tableau de bord à 820 × 1080. Aucun échec des règles axe ciblées, débordement horizontal signalé ou erreur console |
| Salle locale | PASS | Saisie manuelle, deux propositions à confirmer, précédent et suivant, reprise du suivi, arrêt de la réunion |
| Parcours local, journey.mjs | PASS | 8 contrôles visuels. Import, extraction, annulation, affectation approuvée, suivi, soumission et validation finale conservée après rechargement |
| Rendu, render.mjs | PASS | Largeurs de validation 390, 1440, 390 et 320 px. Deux captures identiques en mouvement réduit, changement visible sur commande. WebGL2 indisponible simulé, SVG et navigation opérationnels |
| Lecture distante | PASS | Accueil HTTP 200, forme WebGL, changement d’étape, accès à Mon espace, sept indicateurs après rechargement, /api/health HTTP 200 et statut ok. Aucune erreur console relevée, aucun Failed to fetch visible |
| Écriture distante, courriels et n8n | NOT TESTED | Preview reliée à l’API existante. Tests d’écriture limités à la base isolée |
| Audio physique, voix, Whisper et LLM distant | NOT TESTED | Aucun résultat d’inférence déduit du test en saisie manuelle |
| Safari, Firefox, appareils physiques et lecteur d’écran | NOT TESTED | Les dimensions simulées et axe couvrent une partie des risques |

Le JS principal passe de 97,53 à 69,11 Ko gzip entre les deux versions. La feuille de style pèse 13,99 Ko gzip et le programme graphique différé 1,52 Ko gzip. Le dernier passage local studio.mjs mesure 988 ms avant le premier contenu visible de l’accueil. Dans la session Vercel authentifiée, la première navigation a mesuré 12 896 ms sur la première preview et 7 964 ms sur la dernière, avec DOMContentLoaded à 2 516 ms sur la dernière. Ces observations isolées dépendent de la charge du poste, du réseau et de la session. Le délai distant reste élevé. Répéter les mesures à froid avec profil CPU et réseau avant diffusion.

## Reproduction et précautions

Les scripts supposent un Chrome installé. Depuis frontend, lancer npm test puis npm run build. Pour les tests navigateur, utiliser exclusivement une API locale de test, avec un nouveau fichier SQLite, des données de démonstration et les sorties externes désactivées. Vérifier la cible du proxy avant tout test en écriture. Le frontend de cette session écoute sur http://127.0.0.1:3178 et utilise http://127.0.0.1:8126. Ces services sont temporaires.

```powershell
$env:LIVE='1'
node tests/studio.mjs
node tests/journey.mjs
node tests/render.mjs
```

Les captures servent à l’inspection visuelle. Seul le contrôle de stabilité en mouvement réduit compare directement les pixels sur deux instants. Avant une mise en production, compléter les essais sur matériel réel, vérifier le micro avec consentement, mesurer plusieurs chargements distants et valider les écritures sur un environnement distant isolé. Prévoir une revue humaine de la branche et une autorisation distincte pour toute promotion.
