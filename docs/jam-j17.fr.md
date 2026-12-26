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

## J72a · Sept positions de hauteur et cinq accents

1. À l’arrêt, place la même note MIDI **60** à vélocité **80** sur les 16 pas de **MIDI 1**. Choisis la gamme chromatique. Laisse **Cycles**, **Repeat** et **Pulse Tools** désactivés et règle Chance pour jouer chaque pas.
2. Ouvre **Menu → Jam**. Pour chaque réglage, clique sur l’encodeur, tourne et clique de nouveau pour confirmer. Choisis **Line → MIDI 1**, **Advance → Hits**, **Groove → Skip 5** et **Phrase → Arch 7**. Les deux longueurs sont incluses dans les motifs.
3. Reviens à la grille avec **Back** et lance la lecture. La hauteur suit **60, 61, 62, 63, 62, 61, 59**. La vélocité suit **102, 80, 64, 94, 72**. Compte deux tours de 16 pas et trois attaques. La **36ᵉ** attaque retrouve le départ, au quatrième pas du troisième tour.

Ajoute un silence. En **Hits**, le compteur attend la prochaine attaque, même si Chance refuse un pas. Un accord compte une fois. Les rappels de **Repeat** et les frappes de [Pulses](jam-j18.fr.md) comptent dès qu’ils déclenchent une note. Pour suivre les pas, silences compris, et retrouver les couleurs de Line, passe à **Grid**. [Hits Mirror](jam-j21.fr.md) inverse les écarts pendant le Fill.

Pour isoler la hauteur, règle **Groove → Off**. Pour isoler la vélocité, garde **Skip 5** et règle **Phrase → Off**. **Line → Off** rend la ligne d’origine. Pour réaligner les positions, appuie sur **Stop**, puis sur **Play**. Aucun Undo nécessaire.

**Clavier isométrique.** Dans l’essai **All MIDI**, **MIDI 1** était sélectionnée sur la grille. Les six appuis directs, à l’arrêt puis en lecture, ont avancé le compteur de MIDI 2. Ils ont atteint Synth 1 sur Play+ et Jack 1 sur Play. La piste sélectionnée ne suffit donc pas à prévoir le compteur utilisé. Un simple appui sur **Play** a conservé la position atteinte au clavier. Pour retrouver le premier accent, arrête puis relance sans toucher aux pads.

**Contrôle en émulation.** Le [banc J72a](../cfw/tests/vdev_line_periods.py) vérifie les images B01 sur Play+ 1.3.0 et Play 1.6.0 (RT et K66). Il contrôle d’abord cinq attaques sur la piste ciblée **MIDI 1**. En **All MIDI**, les pistes 1, 2 et 8 jouent respectivement à chaque pas, tous les deux pas et tous les quatre pas. Sur 211 pas, cela donne **211, 106 et 53 attaques**. La période minimale du couple hauteur-vélocité est de **35 attaques**. Sur MIDI 1, le compteur interne revient à zéro après la 210ᵉ. Les attaques 1, 36 et 211 donnent toutes la note 60 à vélocité 102.

Les pas et les paramètres de projet en mémoire restent intacts pendant la lecture. Le banc observe les messages à l’entrée des pilotes. Le rappel sur carte, la sortie physique, les LED sur scène et l’écoute restent à vérifier.

<a href="../screens/jam/j72a-hits.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/j72a-hits.png" width="50%" align="top" alt="Line · 35 attaques sur MIDI 1" title="Dans Jam, Advance est réglé sur Hits. Skip 5 déplace l’accent tous les cinq coups et Arch 7 dessine une phrase de sept notes. Le couple revient à la 36ᵉ attaque."></a>

## Captures de la Play+ virtuelle

| Groove et Phrase |
|---|
| [![Groove et Phrase](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png) |

Essais de développement à distinguer de cette version · [J72](slices/j72.fr.md) · [J59](slices/j59.fr.md) · [J66](slices/j66.fr.md) · [J77](slices/j77.fr.md)
