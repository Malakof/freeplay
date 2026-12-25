# J6 · Sélection des pistes et témoins de Perform

[English](jam-j6.en.md) · [envyu · pf.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/pf.c)

Dans la grille de pas, sélectionne une ou plusieurs pistes avec les pads de droite. Appuie sur **Perform**. La sélection des pistes entières de la banque visible accompagne le changement de vue. Ajoute une autre piste et appuie de nouveau sur **Perform** pour revenir. La grille retrouve le nouveau groupe. Un réglage de piste peut alors toucher les 64 pas de chaque piste sélectionnée. Une sélection de pas isolés reste propre à la grille.

Surveille la première colonne à droite des seize pas. Un bref éclair vert pour les samples ou rose pour le MIDI repère un pas actif. Il indique le passage du séquenceur, y compris si la piste est coupée ou si la condition Chance échoue. Le mute et le solo conservent leurs gestes habituels.

Deux pistes peuvent envoyer sur le même canal. FreePlay identifie la piste au déclenchement de chaque note pour les effets de scène. Les notes jouées à la main ne prennent pas l’identité de la dernière piste entendue. Un contrôleur MIDI reste commun au canal.

## Tests

Sur Play+ 1.3.0 et Play 1.6.0 RT et K66, lancer `cfw/tests/vdev_jam.py` avec le PPF du profil et sa carte SD virtuelle. Les essais concernent le firmware émulé. Les gestes, la latence et le rendu musical restent à vérifier sur la machine.

[Résultats et limites des essais](jam-tests.fr.md)
