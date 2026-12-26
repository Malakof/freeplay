# J21 · Hits Mirror

[English](jam-j21.en.md) · [Guide](../README.fr.md) · [Groove et Phrase](jam-j17.fr.md) · [On Fill](jam-j20.fr.md) · [Suivi](jam-campagne.fr.md)

**En développement sur Play+, Play RT et Play K66.** Pendant un Fill, Hits Mirror transforme une montée en descente et un accent en atténuation. Chaque note garde sa hauteur de départ comme référence. Le rythme et l’ordre des pas restent les mêmes si Pulses est désactivé et qu’aucune condition ne dépend du Fill.

[![Hits Mirror · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/screens/jam/hits-mirror.png)](../screens/jam/hits-mirror.png)

## Faire répondre la basse

1. Sur **MIDI 1**, programme cinq notes 60 à vélocité 80, avec une gamme de do majeur. Laisse **Cycles** et **Pulse Tools** sur **Off**. Sur Play+, tu peux aussi viser un synthé interne.
2. Dans **Menu → Jam**, choisis **Line → MIDI 1**, **Advance → Hits Mirror**, **Groove → Push 3** et **Phrase → Rise 5**.
3. Écoute cinq attaques, puis arrête. Sur la grille, sans pas tenu, maintiens **Shift** et touche **Chance** sans tourner. Relâche Shift, garde le doigt sur Chance et relance la lecture.

| Départ après Stop | Hauteurs MIDI attendues | Vélocités attendues |
|---|---|---|
| Chance libre | 60, 62, 64, 59, 60 | 104, 68, 80, 104, 68 |
| Chance touché pendant les cinq attaques | 60, 59, 57, 62, 60 | 56, 92, 80, 56, 92 |

Essaie maintenant de déclencher le Fill entre la deuxième et la troisième attaque. Tu dois entendre **60, 62, 57, 62, 60**. La troisième attaque descend de deux degrés. Elle garde sa place dans le contour. Lâche Chance pour retrouver le sens normal à l’attaque suivante.

**A01 (J43a).** En réglant **Advance**, tu peux lire `Hit 3` avant la troisième attaque. Passer de **Hits** à **Hits Mirror** conserve cette position. Hors Fill, les deux modes produisent le même résultat. Le [message de Line](jam-j17.fr.md) indique la position au moment du réglage. Seul un Fill actif inverse le contour.

## Ce qui avance

- Un pas qui produit au moins une attaque MIDI compte une fois, même en accord. Un silence ou un pas refusé ne compte pas. La phase continue d’un tour à l’autre. Stop la remet à zéro.
- Le miroir inverse les écarts de **Phrase** dans la gamme et ceux de **Groove** en vélocité. La vélocité reste entre 1 et 127. Si la note calculée sort de la plage, la note d’origine reste inchangée. Aux extrêmes, le résultat peut donc être asymétrique.
- Avec [On Fill](jam-j20.fr.md), le même geste change la répartition et le contour. Les frappes supplémentaires comptent dans la phase. Les conditions [J16](jam-j16.fr.md) restent actives.

Pour retirer le miroir, choisis **Advance → Hits**. Pour retirer les deux contours, choisis **Line → Off**. Ces réglages de session laissent les pas intacts. Aucun Undo nécessaire.

## Contrôle à reproduire

Lancer [vdev_fill_live.py](../cfw/tests/vdev_fill_live.py) avec `--mirror` pour combiner Hits Mirror et On Fill. Le test utilise une gamme chromatique, où un degré vaut un demi-ton. Vérifier que la fin d’une note longue correspond à la hauteur émise, même après avoir relâché Chance. Refaire l’essai sur machine avec un silence, un accord et un changement de Fill au milieu de la phrase.
