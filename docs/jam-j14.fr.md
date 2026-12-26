# J14 · Cycles

[English](jam-j14.en.md) · [Menu Jam](jam-j11.fr.md)

Pour faire respirer une basse sans copier la séquence, ouvre **Menu → Jam → Cycles** et choisis **MIDI 1** à **MIDI 8** ou **All MIDI**. Règle ensuite **Cycle 1** à **Cycle 4**. Essaie **Base → Short → Base → Long Loud**. Le quatrième passage accentue et prolonge chaque note. Au cinquième, tu retrouves le jeu de départ.

| Réglage | Effet à la lecture |
| --- | --- |
| Base | Valeurs du pas après les variations |
| Short / Long | Durée divisée ou multipliée par deux, entre 1 et 3 840 ticks pour les durées ordinaires |
| Soft / Loud | Vélocité diminuée ou augmentée de 24, entre 1 et 127 |
| Short Soft / Long Loud / Short Loud / Long Soft | Les deux effets ensemble |

Chaque piste avance d’un état quand elle revient au premier pas, même vide. Deux pistes de 15 et 16 pas se décalent donc naturellement. Stop, changement de motif ou de cible réinitialisent la phase. En lecture aléatoire, chaque visite du premier pas compte. **Off** au démarrage. Les réglages durent le temps de la session et laissent les pas intacts. Pas de modulation de CC dans cette version.

**[Essai B02](jam-b02.fr.md).** Chaque visite du premier pas compte une fois, même si Live Rec masque la frappe programmée. Repeat conserve le style du groupe. Une touche jouée directement ne fait pas avancer le tour. Un mode qui revisite le premier pas peut produire plusieurs changements avant la fin de la piste. Le test porte sur les durées et vélocités. Les styles par degré de J52 restent à étudier.

**Limite de J14 dans A01 et B01.** Repeat sur le premier pas fait avancer Cycles à chaque répétition. La durée ou la vélocité peut donc changer au milieu du groupe. Pour garder un seul style par passage, place Repeat sur un autre pas. Le compteur de Fill automatique dans B01 est indépendant. [Mesures](jam-campagne.fr.md#sortie-de-la-vague-a).

**A01 (J43a).** Quand tu modifies un réglage de Cycles, `Turn 2` indique que la piste en est à son deuxième tour. `Restart` annonce une remise à zéro, par exemple après un changement de cible. `Wait` indique que la piste attend son premier pas. Si les quatre styles sont sur **Base**, le message indique `No effect`. Avec la cible **Off**, tu lis `Cycles Off`. [Lire la piste et la sortie](jam-j43.fr.md)

Sur Play+, les huit pistes de la banque MIDI incluent les synthés internes. Lors d’un changement de motif en lecture, si le premier pas a déjà été joué à la prise en compte du motif, la piste reste en Base jusqu’au prochain premier pas.

Sur une suite de notes identiques, **Long** peut faire coïncider une fin de note et l’attaque suivante. Si la note est coupée, raccourcis sa durée de départ. Dans une chaîne de motifs d’un seul tour, le changement de motif peut empêcher le passage au cycle suivant.

Essais de développement à distinguer de cette version · [J52](slices/j52.fr.md)


**Pour enregistrer au clavier**, coupe Cycles si tu veux retrouver la même dynamique à la réécoute. Quand le pas est libre, un accent Loud peut se faire entendre sans être inscrit. Sur un pas occupé, le clavier de MIDI 1 peut prendre l’accent de MIDI 2 sans changer de canal. Un unisson avec la grille peut couper puis réattaquer la note tenue. [Mesures du clavier](jam-campagne.fr.md#b2l)
