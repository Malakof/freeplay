# J16 · Réponse de piste et Fill momentané

[English](jam-j16.en.md) · [Menu Jam](jam-j11.fr.md)

Place une grosse caisse sur la piste 1 avec une probabilité de 50 %, puis une caisse claire sur la piste 2 juste après. Maintiens le pas de caisse claire, puis **Shift** et tourne **Chance**. Touche le potentiomètre avec les mêmes touches pour lire la condition.

| Choix | Quand laisser passer ce pas |
|---|---|
| Gate Off | Sans condition supplémentaire |
| NEI | La dernière décision de la piste précédente dans la même banque a réussi |
| Not NEI | Elle a échoué |
| Fill held | Tu maintiens **Shift + toucher de Chance** sur la grille |
| No Fill | Le Fill momentané est relâché |

Pendant la lecture, presse **Shift**, puis touche **Chance** sans tourner, sans pas tenu. Tu peux relâcher Shift. Le retour au jeu normal se fait en lâchant Chance. Ce geste ne remplit aucun pas. Sur la première piste de chaque banque, seuls les choix Fill sont proposés. Une condition de voisin copiée sur cette piste est ignorée.

Les silences conservent la dernière décision. Au démarrage, après Stop ou changement de motif, ni NEI ni Not NEI ne passent avant une première décision. Sur des pas simultanés, l’ordre du séquenceur compte. Pour une réponse sans ambiguïté, décale la deuxième frappe d’un pas. Le test porte sur une décision de jeu, pas sur le niveau sonore du voisin.

La condition filtre la Chance principale. Un pas refusé ne fait pas avancer son compteur de Chance. Les actions de variation aléatoire peuvent conserver la frappe. La condition occupe l’emplacement des paires 2 et 3. L’éditeur refuse de les écraser. Retire la condition avant d’ajouter ces paires ou de convertir le pas en verrou seul. **Shift + Back** annule la dernière édition.

**À savoir.** Pour modifier une condition après avoir transformé un pas en verrou seul, remets d’abord le pas en mode normal. La condition est conservée pendant la bascule. L’édition d’une paire supplémentaire ignore les pas qui portent déjà une condition J16. Pour changer le réglage secondaire de Chance sans lancer Fill, touche le potentiomètre avant d’appuyer sur Shift.

## Captures de la Play+ virtuelle

| NEI | Fill momentané |
|---|---|
| [![NEI](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/nei.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/nei.png) | [![Fill momentané](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/fill-held.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/fill-held.png) |
