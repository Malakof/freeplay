# J22 · Pulses Follow et confirmation avec Repeat

[English](jam-j22.en.md) · [Guide](../README.fr.md) · [On Fill](jam-j20.fr.md) · [Hits Mirror](jam-j21.fr.md) · [Suivi](jam-campagne.fr.md)

**En développement sur Play+, Play RT et Play K66.** Pour densifier une basse sans répéter la même note partout, choisis **Menu → Jam → Pulse Tools → Follow**.

[![Pulses Follow · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@7edda2dfa1323d4a7f65aa49e83dd03f80b7b2fa/screens/jam/follow.png)](../screens/jam/follow.png)

[![Fill Follow · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56b942db834fce034d3815600cfa919c51fdcd33/screens/jam/fill-follow.png)](../screens/jam/fill-follow.png)

## Trois notes, six frappes

Programme **do, mi, sol** aux pas **1, 5, 9** sur une ligne MIDI de 16 pas. Choisis par exemple les vélocités 80, 75 et 94. Laisse Line et Cycles sur Off. Sélectionne la piste entière avec le pad tout à droite. Sans tenir de pas, maintiens **Shift** et tourne **Track Length** de trois crans à droite.

| Pas préparé | 1 | 4 | 7 | 9 | 12 | 15 |
|---|---|---|---|---|---|---|
| Note attendue | do | do | mi | sol | sol | sol |
| Vélocité attendue | 80 | 80 | 75 | 94 | 94 | 94 |
| Pas source | 1 | 1 | 5 | 9 | 9 | 9 |

Le mi du pas 5 donne sa note au pas 7, même si le pas 5 ne joue plus dans cette répartition. Follow suit les pas d’origine dans l’ordre de la grille. Il ne dépend pas du résultat aléatoire de la dernière lecture.

## Choisir le mode

| Pulse Tools | Quand entendre la préparation | Source des nouvelles frappes |
|---|---|---|
| Off | Préparation annulée, raccourcis habituels rétablis | Aucune |
| On | En continu | Premier pas jouable |
| On Fill | Pendant le Fill | Premier pas jouable |
| Follow | En continu | Dernier pas jouable libre rencontré |
| Fill Follow | Pendant le Fill | Dernier pas jouable libre rencontré |

En **Fill Follow**, maintiens **Shift**, touche **Chance** sans tourner ni tenir de pas, puis relâche Shift. Lâche Chance pour retrouver le rythme initial. Passer d’un mode classique à un mode Follow ou inversement recalcule la préécoute en cours sans devoir tourner un autre potentiomètre.

- Une frappe conservée sur son pas garde ses paramètres. Les nouvelles reprennent les paramètres de leur source, y compris les conditions. Une condition **No Fill** peut rendre une copie silencieuse.
- En Follow, une note protégée reste en place et ne sert jamais de source. Les silences protégés, les verrous seuls et les pas MIDI sans note restent en place. Avant le premier pas jouable libre, les nouvelles frappes reprennent ce premier pas. S’il n’y en a aucun, seules les positions protégées subsistent.
- **Shift + Filter** décale les frappes libres. Pour protéger ou libérer une position, déplace le curseur avec **Shift + Sample Attack**, puis tourne **Shift + Repeat** à droite ou à gauche. **Shift + Move à gauche** annule la préécoute ou abandonne la copie en attente.

## Conserver une copie

1. Arrête la lecture et tourne **Shift + Move à droite**. Le message **Pick empty var** invite à choisir une destination. La préécoute s’arrête.
2. Sur la même ligne, ouvre les variations avec le troisième pad latéral. Choisis une variation vide de même longueur, referme la vue et resélectionne la piste entière au besoin. Un seul pas actif parmi les 64, même hors de la longueur jouée, suffit pour refuser la copie.
3. Tourne **Shift + Move à droite** pour armer cette destination, puis **Shift + Repeat à droite** pour confirmer. Après **Pulses saved**, les crans suivants du même contact sont ignorés. Relâche Repeat avant Shift et reprends le potentiomètre pour un nouveau geste.
4. Utilise **Shift + Back** pour annuler et vérifie que la variation est vide. En émulation RT, après une nouvelle prise de Repeat et une annulation de préécoute, le premier geste a laissé les notes en place. Ne répète pas la commande à l’aveugle. La piste d’origine reste disponible. Pour conserver la copie sur carte, sauvegarde le projet.

Cette protection concerne la confirmation Pulses. Dans la bêta J19, tourne encore Repeat [d’un seul cran](jam-j18.fr.md#conserver-une-variation).

## Contrôle à reproduire

Lancer [vdev_fill_live.py](../cfw/tests/vdev_fill_live.py) avec `--follow`. Comparer les six frappes, puis protéger le mi et décaler d’un cran. Vérifier aussi Fill Follow quand la première note libre se trouve au pas 5. Lancer ensuite [vdev_pulses.py](../cfw/tests/vdev_pulses.py) avec `--repeat` après le chemin de l’image pour vérifier les crans dans les deux sens, la nouvelle prise et Undo. Refaire le geste sur machine pour vérifier le contact physique.
