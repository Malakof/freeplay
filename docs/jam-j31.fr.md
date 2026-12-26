# J31 · Écouter une tranche avant Play

[English](jam-j31.en.md) · [Guide](../README.fr.md) · [Shuffle](jam-j25.fr.md) · [Suivi](jam-campagne.fr.md)

**Prototype pour Play+ 1.3.0 et Play 1.6.0 (RT et K66).** Pour écouter une tranche avant le premier **Play**, le sample doit être entièrement chargé en RAM. La bêta J19 et le kit J24M exigent encore une première lecture de la piste.

Sur une copie de projet, choisis une boucle mono de deux secondes à 44,1 kHz. Pose un pas qui utilise cette boucle. Dans **Sample Start / End**, maintiens **Shift** et appuie en haut à gauche. Sélectionne **Slice** à l’encodeur, relâche **Shift** et appuie sur **Back**.

[![Tranche 4 avant la première lecture · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d98a8414434f47ad3aa8808454d25f8486fa5458/screens/jam/slicer-cold.png)](../screens/jam/slicer-cold.png)

## Comparer deux attaques

Avant de lancer le morceau, règle huit tranches dans **SLICES**. Appuie alternativement sur deux pads qui contiennent des attaques différentes. Ces appuis n’écrivent rien dans le motif. Sur une voix vierge, le lecteur part de la note 60, avec les réglages de la voix. Si le bon sample a déjà joué, il conserve la dernière hauteur et le dernier niveau. Une voix active qui joue un autre sample garde la priorité.

Le lecteur accepte moins de 256 Kio de PCM 16 bits, de 8 à 192 kHz. La Play charge les samples en mono. Sur Play+, la boucle de deux secondes à 44,1 kHz dépasse ce seuil en stéréo. Essaie une seconde en stéréo ou deux en mono. Si le sample est lu en flux depuis la carte, le pad sélectionne la tranche sans la jouer, même après une première lecture.

## Conserver ou abandonner

**Shift + touche en bas à gauche** ouvre **PLACE**. **Back** ferme l’aperçu sans toucher aux pas. Un clic sur l’encodeur écrit le placement. Pour annuler, quitte la vue avec **Back** et utilise **Shift + Back** à l’accueil. Pour revenir sur un déplacement de coupe, consulte [J32](jam-j32.fr.md).

## Essais

Le test du lecteur `cfw/tests/slicer_audition.py` appelle les méthodes ARM du firmware avec une table de gain et des signaux de test. Il vérifie la progression de la lecture et compare le rendu de la note suivante. Une répétition sur machine reste nécessaire pour évaluer les clics, le niveau et la latence.

**Prototype réservé aux essais virtuels.** Les premières versions laissaient le lecteur actif après la suppression du sample. Le prototype coupe désormais la préécoute avant de déplacer sa zone mémoire. Un fichier trop long affiche **Short samples only**. Attends la fin de la préécoute avant toute modification du pool. Voir les [réserves de validation](jam-campagne.fr.md#intégration-du-slicer).

Essais de développement à distinguer de cette version · [J34](slices/j34.fr.md)
