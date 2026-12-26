# J7 · Écho MIDI momentané

[English](jam-j7.en.md) · [envyu · fx.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c)

Dans la banque MIDI, sélectionne la piste avec le pad de droite. Appuie sur **Perform**, lance la lecture puis maintiens un pad **Delay**. Les deux colonnes du groupe sont les colonnes 11 et 12, en comptant depuis la gauche. Le nom apparaît brièvement.

| Rangée depuis le haut | Gauche | Droite |
|---|---|---|
| 1 | 1/16 | Octave montante |
| 2 | 1/8 | Octave descendante |
| 3 | 3/16 | Quinte montante |
| 4 | 1/4 | Oct PingPong |
| 5 | 1/8 en triolet | Demi-ton montant |
| 6 | 1/16 en triolet | Demi-ton descendant |
| 7 | 1/32 | Swell |
| 8 | 3/8 | Quarte montante |

Les répétitions suivent les nouveaux déclenchements du séquenceur. Le dernier pad prend la main. Relâche-le, change de sélection ou arrête la lecture pour couper ses répétitions. Après un changement de motif ou Stop, relâche puis réappuie. L’arpégiateur permanent a priorité sur l’écho de scène. L’écho permanent de **Repeat** conserve ses réglages et peut se superposer. À douze voix d’écho simultanées, les notes supplémentaires restent sèches. Deux pistes du même canal déclenchent l’écho séparément, mais un synthé externe peut confondre deux notes identiques qui se chevauchent.

| Echo 1/16 |
|---|
| [![Echo 1/16](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-echo.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/perform-echo.png) |

## Tests

Sur Play+ 1.3.0 et Play 1.6.0 RT et K66, lancer `cfw/tests/vdev_scene_echo.py` avec le PPF du profil et sa carte SD virtuelle. Les essais concernent le firmware émulé. Les gestes, la latence et le rendu musical restent à vérifier sur la machine.

[Résultats et limites des essais](jam-tests.fr.md)

Essais de développement à distinguer de cette version · [J41](slices/j41.fr.md)
