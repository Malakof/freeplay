# J43 · Identifier FreePlay Jam sur la façade

[English](jam-j43.en.md) · [Guide](../README.fr.md) · [Feuille de route](jam-roadmap.fr.md) · [Mesures](jam-campagne.fr.md#j43)

**Prototype d’affichage.** Dans **Menu → Settings → Firmware**, tourne l’encodeur d’un cran pour sélectionner la deuxième ligne. Le nom, le numéro du lot et la version de base tiennent sur une seule ligne. Sur Play+, la ligne indique **FreePlay Jam J43  1.3.0**. Sur les deux Play, elle indique **FreePlay Jam J43  1.6.0**.

[![Play+ virtuelle · FreePlay Jam et la version de base](https://cdn.jsdelivr.net/gh/Malakof/freeplay@e58274f9c8f5ecbcabb539ad7502f9b96c56ba00/screens/jam/j43-firmware.png)](../screens/jam/j43-firmware.png)

## Lire la version sans lancer de mise à jour

Laisse **Update Firmware** fermé. Un clic sur la deuxième ligne ouvre l’animation FreePlay. Une touche ramène à la liste. **Back** quitte le menu. Aucun réglage musical ne change, rien à annuler.

J43 désigne le travail sur la façade. Ce prototype inclut le [chargement des projets J44a](jam-j44.fr.md), traité plus tôt. Les numéros des lots ne donnent ni l’ordre de publication ni le format d’un set. La chaîne complète utilisée par le système conserve la base FreePlay 1.0.2. Pour identifier l’image, vérifie aussi son empreinte sur ordinateur.

La capture montre le prototype J43 testé en émulation. La bêta J19 est antérieure.

**A01 (J43a).** La deuxième ligne affiche désormais **A01** à la place de **J43**. Dans **Menu → Jam**, les 18 réglages restent dans une seule liste. **ARP Latch** suit **Keep Selection**. Les trois dernières lignes sont **Pulse Tools**, **Audio CPU** et **LED palette**.

Quand tu modifies une valeur de [Cycles](jam-j14.fr.md) ou de [Line](jam-j17.fr.md), un message indique brièvement l’état au moment du réglage. Dans `M1 Turn 2 Jack 3`, la piste MIDI 1 joue son deuxième tour. La dernière sortie observée par le séquenceur est la prise Jack, canal 3. Elle peut différer du réglage actuel. `--` indique une sortie inconnue.

Avec **All MIDI**, sélectionne une seule piste MIDI pour lire son état. Le préfixe `All` rappelle que le réglage s’applique à toutes les pistes MIDI. Sans sélection MIDI unique, `All MIDI / per track` rappelle que chaque piste avance à son rythme.
