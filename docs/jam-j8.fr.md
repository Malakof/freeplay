# J8 · CC-Motion sur les pads Reverb

[English](jam-j8.en.md) · [envyu · fx.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c)

Sur une piste MIDI externe qui a déjà joué une note dans le motif, ouvre **Perform** et maintiens un pad **Reverb**. Le groupe occupe les colonnes 13 et 14. Sur un synthé externe, vérifie d’abord la correspondance des CC. Attention au volume sur le pad Tremolo.

| Rangée | Gauche, CC74 | Droite |
|---|---|---|
| 1 | Triangle 1/16 | Modulation CC1, 1/4 |
| 2 | Triangle 1/8 | Montée CC1, deux mesures |
| 3 | Triangle 1/4 | Panoramique alterné CC10 |
| 4 | Triangle 1/2 | Panoramique progressif CC10 |
| 5 | Balayage montant | Résonance CC71 |
| 6 | Balayage descendant | Filtre carré CC74 |
| 7 | Valeur tenue 1/16 | Trémolo CC7 |
| 8 | Valeur tenue 1/8 | Résonance par paliers CC71 |

Relâcher, changer la sélection ou le tampon de lecture, ou arrêter rétablit la dernière valeur émise par la machine pour chaque destination. FreePlay ne lit pas le réglage du synthé. Sans valeur connue, les valeurs de repli sont 127 pour CC74, 0 pour CC1, 64 pour CC10, 0 pour CC71 et 100 pour CC7. Envoie une valeur de départ depuis la Play avant le geste pour garantir le retour souhaité.

La modulation vise au plus quatre canaux par port Jack ou USB. Deux pistes entendues sur le même port et le même canal doivent toutes deux être sélectionnées. Les synthés internes restent hors de ce geste. Le dernier pad de scène prend la main.

| Cutoff 1/16 |
|---|
| [![Cutoff 1/16](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-motion.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-motion.png) |

## Tests

Sur Play+ 1.3.0 et Play 1.6.0 RT et K66, lancer `cfw/tests/vdev_motion.py` avec le PPF du profil et sa carte SD virtuelle. Les essais concernent le firmware émulé. Les gestes, la latence et le rendu musical restent à vérifier sur la machine.

[Résultats et limites des essais](jam-tests.fr.md)

Essais de développement à distinguer de cette version · [J29](slices/j29.fr.md)
