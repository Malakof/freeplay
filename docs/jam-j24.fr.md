# J24 · Palettes des LED Jam

[English](jam-j24.en.md) · [Guide](../README.fr.md) · [Pulses](jam-j20.fr.md) · [Perform](jam-j6.fr.md) · [Suivi](jam-campagne.fr.md)

**En développement sur Play+, Play RT et Play K66.** Ouvre **Menu → Jam → LED palette**. Sur les captures de J24, cette ligne suit **Pulse Tools**. Dans **A01 (J43a)**, elle suit **Audio CPU**. Clique, choisis une palette et clique de nouveau. Si tu confonds le rouge et le vert, essaie **Red-Green**. Si tu confonds le bleu et le jaune, essaie **Blue-Yellow**. Les noms désignent les couleurs difficiles à distinguer.

[![Palette de LED · red-green](https://cdn.jsdelivr.net/gh/Malakof/freeplay@b2d616706531a9b747f5fe6269430d9f6273407b/screens/jam/palette-red-green.png)](../screens/jam/palette-red-green.png)

[![Palette de LED · blue-yellow](https://cdn.jsdelivr.net/gh/Malakof/freeplay@b2d616706531a9b747f5fe6269430d9f6273407b/screens/jam/palette-blue-yellow.png)](../screens/jam/palette-blue-yellow.png)

## Repères sur les pads

| Repère Jam | Default | Red-Green | Blue-Yellow |
|---|---|---|---|
| Pulses, frappe libre | Turquoise | Bleu cyan | Vert |
| Pulses, frappe protégée | Rose vif | Ambre vif | Rouge vif |
| Pulses, silence protégé | Rose sombre | Ambre sombre | Rouge sombre |
| Groove, accent / atténuation | Rose / violet sombre | Ambre vif / sombre | Rouge vif / sombre |
| Phrase, déplacement de hauteur seul | Turquoise | Bleu cyan | Vert |
| Perform, flash sample / MIDI | Vert / rose pâle | Ambre / bleu clair | Vert / rouge clair |
| Randomize, déplacement en préécoute | Turquoise | Bleu cyan | Vert |

Dans **Pulses**, le curseur blanc a priorité. Dans **Perform**, le témoin d’une piste muette est plus sombre. Une piste de synthé interne Play+ appartient à la banque MIDI. En préécoute **Randomize**, un verrou déplacé apparaît plus sombre qu’une frappe. Les couleurs de **Groove** et **Phrase** demandent **Advance → Grid**. Un accent prime sur le déplacement de hauteur.

Le choix se limite aux repères Jam. Il laisse en place la sélection latérale bleue, la tête de lecture, la Matrix, les couleurs des moteurs de synthèse et tes couleurs de pistes ou de dossiers. Il ne garantit donc pas que tous les états de la grille seront faciles à distinguer.

## Comparer puis revenir

1. Sur 16 pas, saisis une frappe au pas 1. Active **Pulse Tools → On** et sélectionne toute la piste. Maintiens **Shift** et tourne **Repeat** à droite pour protéger la frappe. Avance d’un cran avec **Sample Attack** et protège le silence du pas 2 de la même façon.
2. Avance encore le curseur d’un cran pour dégager ces deux positions. Ajoute trois frappes avec **Shift + Track Length**. Compare les trois palettes sans modifier les pas. **Shift + Move à gauche** annule la préécoute.
3. Choisis **Default** pour retrouver les repères habituels. Le choix reste temporaire et revient à **Default** au redémarrage. Aucune écriture de projet ni opération Undo pour cette option.

## Vérification sur machine requise

Le [test des valeurs RVB](../cfw/tests/test_j24_palette.py) compare les commandes envoyées aux LED. Il ne mesure pas leur luminosité réelle. Sur chaque machine, vérifier les paires vif/sombre en lumière de scène et de jour, puis les témoins Perform avec et sans mute, idéalement avec des musiciens concernés. La lisibilité sur LED physiques reste à valider.

Inspiration des [réglages d’envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/usbmenu.c).

Essais de développement à distinguer de cette version · [J24](slices/j24.fr.md)
