# FreePlay Jam · B2R · Garder son filtre après une répétition

[English](jam-b2r.en.md) · [Guide](../README.fr.md) · [Captures](screenshots.fr.md) · [Résultats](jam-campagne.fr.md#b2r)

**Prototype B2R r1 en émulation.** Sur la deuxième banque, une note peut se répéter avec une variation du filtre. Le pas suivant peut envoyer une valeur de filtre sans rejouer la note. B2R isole cet envoi de l’effet de répétition précédent. Les essais sur les machines et l’écoute restent à faire. Ne pas installer.

## Essayer deux pas sur MIDI 1

1. Sur une copie du motif, choisis Jack et le canal 1 pour MIDI 1. Utilise un instrument qui reçoit la coupure du filtre sur CC 74.
2. Place une note au premier pas. Tiens le pad et touche **Chance**. Avec la touche en bas à gauche, choisis **Action 1**. Tourne le potentiomètre Chance jusqu’à **Rnd Repeat**. Garde **Chance 1** sur **Always**.
3. Relâche le premier pad et reviens par **Back**. Tiens le pad du deuxième pas. Règle la coupure sur **45**. Clique sur l’encodeur pour activer le verrou. Relâche le pad. Vérifie **P-Lock added**. Sur ce deuxième pas, laisse **Always** et **Play Step**, sans autre paire ni modulation du filtre. Sur la page Randomize, vérifie que **Filter CC** est à **0 %** si ce type est sélectionné.
4. Lance la lecture. Le deuxième pas doit envoyer une seule valeur de 45 sur CC 74 sans nouvelle attaque. Le contact avec le pad peut déclencher une préécoute distincte. Utilise un moniteur MIDI pour distinguer les deux. La capture montre le réglage de 45. Seul le message **P-Lock added** confirme l’ajout du verrou.

<!-- REPEAT SHOTS -->
<p><a href="../screens/jam/b2r-repeat.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2r-repeat.png" width="50%" align="top" alt="MIDI 1 · Rnd Repeat au premier pas" title="Sur le premier pas de MIDI 1, Chance 1 est sur Always. Action 1 choisit Rnd Repeat. Le pas suivant va régler le filtre sans rejouer la note."></a><a href="../screens/jam/b2r-cutoff.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2r-cutoff.png" width="50%" align="top" alt="MIDI 1 · coupure du filtre au deuxième pas" title="Le deuxième pas de MIDI 1 affiche 45 pour Cutoff sur CC 74. Clique sur l’encodeur en tenant le pad pour en faire un verrou, puis vérifie P-Lock added."></a></p>
<!-- END REPEAT -->

En émulation, le même principe a été contrôlé sur le pilote USB et sur la macro CC 105 du synthé 1 de Play+. Sur ton instrument, vérifie la destination du potentiomètre. Le numéro de contrôleur peut changer.

## Ce que tu peux modifier

- Pour tirer une valeur de filtre différente, choisis **Rnd Cutoff CC** sur une paire du pas verrouillé. Remets d’abord le dosage de **Filter CC** à **0 %** dans Randomize. Si cette paire gagne, le tirage peut remplacer 45 ou retomber sur 45. Avec Filter CC à 100 % sur Play RT, les trois tirages différents ont donné la même valeur de sortie, 107. La préécoute globale peut remplacer le tirage ou la valeur verrouillée elle-même. Avec Play Step et une valeur de 91, elle a aussi donné 107. Vérifie le dosage sur Randomize avant de fermer la page.
- Pour une ligne régulière, remets **Action 1** sur **Play Step** au premier pas et désactive les répétitions programmées qui modulent le filtre. **Une note ordinaire peut encore hériter du changement de filtre** sur la même piste. Cette réserve vaut même si tu n’entends aucune répétition.
- Pour retirer le verrou, tiens le deuxième pad et clique sur l’encodeur. Vérifie **P-Lock off**. Ce pas peut maintenant jouer une note. Pour annuler la dernière édition, reviens à l’accueil et presse **Shift + Back**. Vérifie le pas avant de continuer.

Aucune modification de format. Les anciens sets gardent leurs réglages. Un réglage absent reste neutre. Conserve une copie des sets d’usine. Les nouveaux sets peuvent nécessiter FreePlay Jam.

Les règles de [Vary et du retour au motif](jam-b2l.fr.md) restent valables. Après **Back**, le dosage de Vary peut rester actif et **Save** peut encore viser Vary. Touche **Note** sans tourner, puis **Back**, avant de créer ou de rappeler ton repère. Même sans note modifiée, Save peut supprimer Redo et laisser une entrée Undo vide. Sur B2R, la perte de Redo à 0 % a aussi été reproduite avec un type de Randomize d’origine. Après un refus, vérifie les notes à chaque annulation. Les degrés de Cycles et les épingles du Slicer sont des essais séparés.
