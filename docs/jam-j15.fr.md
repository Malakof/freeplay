# J15 · Renversements par pas

[English](jam-j15.en.md) · [Arpèges par pas](jam-j9.fr.md)

Choisis un accord sur un pas MIDI. Maintiens uniquement ce pad, puis **Shift** et tourne **Chord**. Les quatre nouveaux choix viennent après **Random 1/2**. Touche le potentiomètre sans tourner pour lire le choix. Reviens à **ARP Off** pour retrouver l’accord d’origine.

| Choix | Avec un accord do, mi, sol (60, 64, 67) |
| --- | --- |
| Invert Up | Monte la note la plus basse d’une octave. Mi, sol, do (64, 67, 72) ensemble. |
| Invert Down | Descend la plus haute d’une octave. Sol, do, mi (55, 60, 64) ensemble. |
| Inv Up Strum | Même renversement vers le haut, notes égrenées du grave à l’aigu. |
| Inv Down Strum | Même renversement vers le bas, notes égrenées du grave à l’aigu. |

Strum espace les attaques d’un trente-deuxième de temps. La direction du renversement désigne la voix déplacée. L’ordre de jeu reste ascendant. Prévois une durée de note suffisante pour laisser passer les dernières voix.

Le choix suit le pas à la sauvegarde. Le moteur conserve les hauteurs d’origine pour une note seule, un déplacement hors de 0 à 127 ou une arrivée sur une note déjà présente. Huit voix au maximum, sur MIDI ou synthé interne Play+. Utilise un canal dédié pour éviter qu’un autre instrument coupe une note commune. Sauvegarde une copie du projet avant tout essai matériel.

Pour éviter de couper une voix renversée commune à deux pas, le moteur peut retarder jusqu’à trois fins de note de même hauteur sur le même canal. Sur un synthé qui empile les voix, cela peut prolonger la note précédente. Les répétitions issues de l’écho ou de l’arpégiateur de canal et les recouvrements plus nombreux peuvent encore écourter la voix.

Cette protection porte seulement sur la voix déplacée. Avec des accords longs, les voix inchangées restent sensibles aux coupures. Sur un canal partagé, une note du clavier à la même hauteur peut durer jusqu’à la fin de l’accord, avec une limite de 32 temps. L’annulation porte le nom **Step ARP**.
