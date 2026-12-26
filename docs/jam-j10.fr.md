# J10 · Boucle MIDI et lecture inversée

[English](jam-j10.en.md) · [envyu · fx.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c)

Sur une piste MIDI, pose quatre notes différentes sur quatre doubles croches consécutives. Sélectionne la piste et passe en **Perform**. En lecture, maintiens le premier pad **Loop** à gauche juste après la quatrième note. La Play reprend le dernier temps. Sans relâcher ce pad, appuie sur un autre pad du groupe pour raccourcir ou inverser le fragment. Relâche le dernier pad pour reprendre le séquenceur. Le motif reste intact.

Les colonnes 15 et 16 de la grille correspondent au sens normal et au sens inverse. Les huit longueurs vont de haut en bas.

| Rangée | Durée en temps | Résolution à 96 impulsions par temps |
|---|---|---|
| 1 | 1 | 96 |
| 2 | 3/4 | 72 |
| 3 | 1/2 | 48 |
| 4 | 1/4 | 24 |
| 5 | 1/8 | 12 |
| 6 | 1/12 | 8 |
| 7 | 1/16 | 6 |
| 8 | 1/32 | 3 |

Le premier pad fige les 32 départs de notes les plus récents du dernier temps. La mémoire est partagée entre toutes les pistes MIDI audibles, même hors sélection. Une piste coupée ne contribue plus à la capture et ses notes en boucle s’arrêtent. Les attaques les plus anciennes peuvent donc disparaître dans un passage très dense. Même une découpe courte inclut la dernière attaque sélectionnée. Le changement de longueur conserve la phase de cette même capture. La lecture inversée retourne la position des attaques. Une note dont la fin manque utilise la moitié de la boucle. Une piste sans événement dans le fragment continue normalement.

Utilise des notes simples pour commencer. Le moteur mémorise les départs du séquenceur, sans les notes du clavier, les contrôleurs ou les arpèges générés. Les accords denses sont étalés sur plusieurs blocs audio. Sur la sortie Jack, réserve les découpes 1/64 et 1/128 aux lignes simples en attendant les mesures sur câble. Les commandes de scène sont exclusives. Après Stop ou une sortie de boucle, laisse la Play rejouer la phrase avant de la reprendre.

| Loop 1/4 | Reverse 1/4 |
|---|---|
| [![Loop 1/4](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-loop.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-loop.png) | [![Reverse 1/4](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-reverse.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-reverse.png) |

## Tests

Sur Play+ 1.3.0 et Play 1.6.0 RT et K66, lancer `cfw/tests/vdev_loop.py` avec le PPF du profil et sa carte SD virtuelle. Les essais concernent le firmware émulé. Les gestes, la latence et le rendu musical restent à vérifier sur la machine.

[Résultats et limites des essais](jam-tests.fr.md)

Essais de développement à distinguer de cette version · [J39](slices/j39.fr.md) · [J41](slices/j41.fr.md) · [J69](slices/j69.fr.md)
