# Dictée française en réunion

Sur Vercel, backend/app/config.py sélectionne le fournisseur STT none en mode serverless. L’ancien composant exigeait une API locale expérimentale et un modèle français disponible. Même les navigateurs proposant une dictée standard pouvaient ainsi masquer toute commande vocale. Les réécritures HTTPS /api et les contrats FastAPI restent inchangés. Les installations disposant de Whisper conservent la capture WAV existante.

## Utilisation

1. Ouvrir Réunion en direct et démarrer la réunion. La dictée se trouve dans Transcription.
2. Si le modèle français local est disponible, il est privilégié à l’ouverture. Un téléchargement facultatif peut être proposé. Après installation, choisir Sur cet appareil. Le service standard peut transmettre la voix au fournisseur du navigateur. Recueillir l’accord de tous avant de cocher la case. Changer de mode exige un nouvel accord.
3. Cliquer sur Activer le micro et accorder la permission du site. L’indicateur attend [audiostart](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/audiostart_event). Parler puis terminer la dictée. Le moteur peut aussi terminer seul. Relancer explicitement pour la suite.
4. Relire le brouillon, corriger les noms et attribuer le locuteur. Ajouter envoie le texte au point d’entrée existant /segments puis déclenche l’analyse. Le serveur identifie le segment comme saisie confirmée. Aucun fichier audio de ce mode ne passe par le backend. Seule l’approbation humaine crée la tâche.

Les résultats provisoires restent séparés. Chaque résultat final est inséré une fois par index de reconnaissance. Deux répétitions prononcées séparément peuvent rester dans le texte. La révocation, la pause, le changement d’onglet, la fermeture de salle et la prise de parole de l’agent interrompent l’écoute. Les phrases finales déjà reçues restent modifiables dans la salle. Un brouillon non envoyé peut être perdu au rechargement.

## Compatibilité et confidentialité

La [reconnaissance Web Speech](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition) varie selon l’appareil, la langue et le fournisseur. Le code détecte SpeechRecognition et webkitSpeechRecognition en contexte sécurisé. Utiliser HTTPS ou localhost. Chrome pour ordinateur est le navigateur testé. Les configurations de Firefox dépourvues de cette API, les vues intégrées bloquant le micro et les contextes HTTP non sécurisés doivent utiliser la saisie. Safari, Edge et les téléphones restent à vérifier. La présence de l’API ne garantit ni le réseau ni la disponibilité du français. Un refus ou une panne laisse la saisie accessible. Il n’y a aucune bascule silencieuse du mode local au traitement distant.

Aucun service payant ajouté. Un service dédié ne s’impose pas pour une dictée assistée sur navigateur compatible. Pour garantir des sessions longues et uniformes sur plusieurs navigateurs, prévoir une instance Whisper séparée, authentifiée, chiffrée en transit, avec limites de taille et de débit, autorisation par réunion et politique de conservation explicite. Les fonctions Vercel actuelles ne fournissent pas cette capacité.

## Vérification

Les essais d’écriture utilisent le serveur local de test sur 127.0.0.1:3178 avec proxy FastAPI, base dédiée et automatisations externes désactivées. Ne pas diriger ces essais vers des données réelles. Lancer depuis frontend avec Chrome installé et un WAV synthétique français contenant « rapport pour vendredi ». La piste testée vient de Microsoft Hortense sous Windows. Aucun fichier de voix dans Git.

- `node tests/dictation.mjs` vérifie avec des événements simulés les permissions applicatives, les états, le texte provisoire, les résultats répétés, la révocation, la pause, le changement de mode, le téléchargement bloqué et la saisie de secours. FastAPI réel a produit deux propositions en attente et zéro tâche.
- `node tests/voice-native.mjs chemin.wav` teste les permissions Chrome dans un profil temporaire. Le refus a été signalé puis le périphérique virtuel a émis à 48 kHz. Chrome a renvoyé « simulation » dans ce mode. Le test de fidélité de ce périphérique a échoué. Le téléchargement facultatif du modèle français local n’a pas abouti. La dictée standard reste accessible pendant le téléchargement.
- `node tests/voice-track.mjs chemin.wav` remplace seulement la source audio de start par une piste Web Audio synthétique, micro physique refusé. Le moteur réel de Chrome a produit « bonjour à tous Ahmed va préparer le rapport pour vendredi nous avons décidé de choisir azur ». Après correction et confirmation dans le formulaire, le serveur a retourné une décision, une proposition et zéro tâche. Aucune erreur console détectée.
- Les sept tests unitaires frontend, TypeScript et Vite passent. Le microphone matériel, la précision en conditions bruyantes et le modèle hors ligne restent non vérifiés.

### Preview Vercel

[Version fad4eee](https://meeting2action-dd4ffb1ib-sihama.vercel.app/meetings/live), statut READY, accès Vercel authentifié. Le navigateur a reçu HTTP 200 et ok sur /api/health avant toute interception. Pour protéger les données, Playwright a dirigé les requêtes de la salle vers l’API de test locale et fourni le WAV synthétique au moteur Web Speech du navigateur. Le code de l’interface venait de la preview. La reconnaissance a rempli le brouillon puis l’indicateur a affiché Micro coupé. Après relecture, une intervention, une décision, une proposition et zéro tâche. Aucun test d’écriture sur le backend public. La fermeture de la page de test a signalé une erreur Playwright « Route is already handled » dans l’interception réseau. Les tests locaux de l’application n’ont remonté aucune erreur console.

![Brouillon reconnu sur la preview avec une piste française synthétique](studio/voice-preview.jpg)
