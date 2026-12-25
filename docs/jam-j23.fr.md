# J23 · LFO unipolaire

[English](jam-j23.en.md) · [Guide](../README.fr.md) · [Matrice](../README.md#lfos-and-matrix) · [Suivi](jam-campagne.fr.md)

**En développement sur Play+, Play RT et Play K66.** Pour ouvrir un filtre passe-bas à partir de sa position actuelle et y revenir, choisis **Uni**. Avec **Bi**, la modulation passe des deux côtés de la valeur de départ. Le choix s’applique à toutes les affectations du LFO sélectionné.

[![LFO bipolaire · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@3a34c0c56d72849772dd8f9d793ea8967705fd07/screens/jam/lfo-bi.png)](../screens/jam/lfo-bi.png)

[![LFO unipolaire · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@3a34c0c56d72849772dd8f9d793ea8967705fd07/screens/jam/lfo-uni.png)](../screens/jam/lfo-uni.png)

## Faire respirer une boucle

1. Sur une piste de samples, choisis un son tenu. Mets le filtre en mode passe-bas à mi-course. Pour cette écoute, laisse le filtre libre de toute autre modulation.
2. Ouvre **Menu → LFO**. La touche du haut fait défiler les quatre LFO. Sélectionne la piste avec son pad tout à droite. Choisis **Sine**, une vitesse lente, **DEPTH → 100 %** et **RETRG → Play**.
3. Tourne l’encodeur jusqu’à **POL**, la sixième case, juste après RETRG. Clique, tourne à droite pour **Uni**, puis clique à nouveau. Sur la courbe, la ligne médiane représente le repos. Le signal unipolaire reste au-dessus ou sur cette ligne.
4. Maintiens **MAP**, touche **Filter** et relâche le potentiomètre. Une nouvelle affectation commence à **+50**. Lance la lecture. Le filtre doit s’ouvrir puis revenir à son réglage de départ.
5. Pour inverser le mouvement, maintiens **MAP** et tourne **Filter** jusqu’à **−50**. La même courbe ferme maintenant le filtre. Essaie **Drift** pour obtenir des variations moins régulières.

**DEPTH** règle la profondeur commune de 0 à 100 %. Dans **Matrix**, chaque liaison garde son propre réglage de −100 à +100. Un même LFO peut donc ouvrir un filtre et en fermer un autre sur une deuxième piste. La courbe représente la source, avant le signe et la profondeur de chaque liaison. D’autres LFO peuvent s’ajouter sur la même destination.

## Départ, retour et sauvegarde

- Avec **Uni** et **RETRG → Play**, **Sine** et **Tri** repartent au minimum de la courbe à chaque démarrage. **Drift** garde son propre point de départ. **RETRG → Off** laisse le cycle avancer librement.
- Pour revenir au comportement initial, sélectionne **POL**, clique, tourne à gauche vers **Bi** et confirme. Changer de polarité en pleine lecture peut créer un saut. Pour retirer la liaison créée pendant cet essai, maintiens **MAP**, touche puis relâche le potentiomètre sans tourner. Si tu as modifié une liaison qui existait déjà, remets simplement sa profondeur précédente.
- La polarité est enregistrée avec les réglages LFO du projet. Les anciens projets démarrent en **Bi**. J19 ignore le réglage **Uni** et lit le LFO en bipolaire. Garde une copie du projet avant de changer de version.
- Cette option concerne les LFO globaux des pistes de samples et les modulations de vitesse entre LFO. Les [LFO de patch Play+](jam-j11.fr.md) restent indépendants. **POL** ne change pas le type de filtre.

## Contrôles à reproduire

Comparer **Bi** et **Uni** avec [vdev_polarity.py](../cfw/tests/vdev_polarity.py). Pour les anciens fichiers, les sept formes et le filtre à ±50, comparer la bêta J19 et la version de développement avec [test_j23_lfo.py](../cfw/tests/test_j23_lfo.py). Sur machine, écouter aussi le retrait d’une liaison et le passage d’un verrou de pas à la limite du filtre, puis recharger une copie du projet.

Principe inspiré du [LFO d’envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/lfo.c).
