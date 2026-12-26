# J17 · Deux cycles sur une ligne MIDI

[English](jam-j17.en.md) · [Conditions](jam-j16.fr.md)

Dans **Menu → Jam**, choisis **Line → MIDI 1**, **Advance → Hits**, **Groove → Push 3** et **Phrase → Rise 5**. Programme une ligne avec des silences. La vélocité suit trois accents et la hauteur suit cinq degrés de la gamme de la piste. La combinaison revient toutes les 15 attaques. Essaie sur une basse de la Play+ ou une machine MIDI externe.

| Réglage | Effet |
|---|---|
| Line | Off désactive les deux contours. MIDI 1 à 8 cible une piste. All MIDI partage les réglages, chaque piste garde sa position. |
| Advance → Grid | La position du pas source donne la phase, silences compris. Les pas actifs indiquent les accents en rose, les atténuations en violet et les déplacements seuls en vert. |
| Advance → Hits | Un pas qui envoie au moins un Note On au traitement MIDI compte une fois, même en accord. Les silences et les pas refusés ne comptent pas. Stop remet la phase à zéro. |
| Groove | Off, Push 3, Skip 5 ou Sway 7. Modifie la vélocité, dans les limites de 1 à 127. |
| Phrase | Off, Rise 5, Fall 3 ou Arch 7. Déplace la note par degrés. Une note qui sortirait de la plage reste inchangée. |

Les contours sont prédéfinis. Ils se superposent à Cycles pendant la lecture. Les pas restent intacts. Pour retrouver la ligne d’origine, remets Line sur Off. Ces réglages de session ne sont pas enregistrés dans le projet.

**A01 (J43a).** Quand tu modifies l’un de ces quatre réglages, `Hit 3` indique que la prochaine attaque prendra la troisième position. `Grid` indique que le pas source donne la position. `Restart` annonce une remise à zéro après un changement de cible ou un passage entre Grid et Hits. Si Groove et Phrase sont désactivés, tu lis `No effect`. Si Line est désactivée, tu lis `Line Off`. [Lire la piste et la sortie](jam-j43.fr.md)

Sur Play+, les lignes MIDI incluent les synthés internes. Les couleurs spécifiques du moteur peuvent rester visibles sur les pas de synthé non sélectionnés. En Grid, les motifs repartent au début de la piste à chaque tour. En Hits, la phase continue entre les tours. Une vélocité de départ de 80 laisse de la place aux accents. En gamme chromatique, chaque degré vaut un demi-ton.

## Captures de la Play+ virtuelle

| Groove et Phrase |
|---|
| [![Groove et Phrase](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png) |

Essais de développement à distinguer de cette version · [J72](slices/j72.fr.md) · [J59](slices/j59.fr.md) · [J66](slices/j66.fr.md) · [J77](slices/j77.fr.md)
