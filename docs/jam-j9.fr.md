# J9 · Strum et arpèges par pas

[English](jam-j9.en.md) · [envyu · arp.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c)

Dans la grille MIDI, programme trois accords. Donne-leur une durée d’une noire ou plus. Laisse le premier tel quel. Maintiens le deuxième pas, appuie sur **Shift** et tourne **Chord**. Touche le potentiomètre sans tourner pour lire le mode. Le nom s’affiche brièvement. Choisis **Strum**, puis essaie **Up 1/16** sur le troisième. Relâche Shift puis le pas. Tourne à fond vers la gauche avec le même geste pour revenir à **ARP Off**.

| Position | Articulation |
|---|---|
| 1 à 12 | Up, Down, UpDown, Random, d’abord en 1/16 puis en 1/32 et en 1/8 |
| 13 et 14 | Up ou Down en triolets de doubles croches |
| 15 et 16 | Up ou UpDown sur deux octaves |
| 17 à 19 | Converge, Diverge, Pinky |
| 20 | Strum, décalage d’un trente-deuxième de temps entre les notes |
| 21 à 28 | Up, Down, UpDown, Random en 1/4 puis en 1/2 |

Le pas prend la main sur les effets MIDI permanents pendant son accord. Strum garde les notes ensemble après leur départ décalé. L’arpège suit la durée du pas, avec une limite de sécurité de 32 temps. Un nouveau départ sur la piste interrompt l’accord précédent. Sur une note seule, l’arpège ajoute l’octave. Un pas très court peut se terminer avant la dernière note de Strum. Évite de superposer des hauteurs identiques sur le même port et canal.

Le mode utilise le paramètre MIDI 11 avec une marque propre à cette branche. Les pas sans marque gardent leur fonctionnement initial. Un verrou étranger non nul reste intact. Utilise une copie du projet. La relecture depuis la carte sur matériel et les échanges avec un autre firmware restent à vérifier.

**À partir de J10**, le chargement du projet accepte cette marque dans la banque MIDI. Dans J9 seul, une réouverture efface l’articulation. Le réglage End de la banque de samples garde sa plage habituelle. Le test `vdev_jam_project.py` enregistre Strum, change la valeur en mémoire puis retrouve Strum et l’accord majeur à la réouverture sur SD virtuelle.

| Up 1/16 | Strum |
|---|---|
| [![Up 1/16](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/step-arp.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/step-arp.png) | [![Strum](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/step-strum.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/step-strum.png) |

## Tests

Sur Play+ 1.3.0 et Play 1.6.0 RT et K66, lancer `cfw/tests/vdev_chord.py` avec le PPF du profil et sa carte SD virtuelle. Les essais concernent le firmware émulé. Les gestes, la latence et le rendu musical restent à vérifier sur la machine.

[Résultats et limites des essais](jam-tests.fr.md)
