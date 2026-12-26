# FreePlay Jam · A01

[English](jam-a01.en.md) · [Guide](../README.fr.md) · [Captures](screenshots.fr.md) · [Résultats et limites](jam-campagne.fr.md#a01)

A01 réunit le menu Jam réorganisé, une correction des fins de notes d’accords renversés et une protection des réglages de projet. Dans **Settings → Firmware**, vérifie la mention **FreePlay Jam A01**. C’est une version de développement de la [vague A](jam-roadmap.fr.md), en attente d’essais sur machine et d’écoute.

<p>
<a href="../screens/jam/a01-version.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0b3c17d9c236933cfe3773254414ec0cbbf84251/screens/jam/a01-version.png" width="49%" align="top" alt="Play+ · FreePlay Jam A01 dans les réglages" title="Play+ · FreePlay Jam A01 dans les réglages"></a><a href="../screens/jam/a01-jam.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0b3c17d9c236933cfe3773254414ec0cbbf84251/screens/jam/a01-jam.png" width="49%" align="top" alt="A01 · Menu Jam sur Play+" title="A01 · Menu Jam sur Play+"></a>
</p>

## Retrouver la piste pendant la lecture

1. Sur une copie de projet, programme une note courte au premier pas de la première piste MIDI. Choisis la sortie Jack et le canal 1.
2. Dans **Jam**, règle **Cycles** sur **MIDI 1**, puis **Cycle 2** sur **Soft**. Lance la lecture. La deuxième fois que la tête passe au premier pas, la note est plus douce.
3. En cours de lecture, ouvre **Jam** et change **Cycle 2**. Le message indique la piste, le tour courant et la dernière sortie observée. Par exemple, `M1 Turn 3 Jack 1` indique le troisième tour de la première piste MIDI. Le numéro de tour ne désigne pas le réglage que tu viens de modifier.
4. Appuie sur **Back** pour revenir à la grille. Pour retrouver le jeu d’origine, remets **Cycles** sur **Off**. Reviens à **Base** dans les tours modifiés pour effacer tes choix.

Les indications apparaissent pendant le réglage. Elles ne suivent pas la lecture en continu. `--` signifie qu’aucune sortie n’a été observée sur cette piste. Si tu as modifié le routage, attends une nouvelle attaque. **All MIDI** indique la phase de la seule piste MIDI sélectionnée. Sans sélection unique, chaque piste garde sa propre phase.

Dans **Line**, **Grid** suit les pas de la grille. En **Hits** ou **Hits Mirror**, `Hit` donne le rang de la prochaine attaque dans le compteur de 210 positions. Un accord compte pour une attaque. **Restart** annonce une remise à zéro, **Wait** attend le premier pas et **No effect** indique que tous les styles sont à **Base** ou que **Groove** et **Phrase** sont coupés. Pour annuler, remets **Line** sur **Off**. Ces réglages ne réécrivent aucun pas.

<p>
<a href="../screens/jam/a01-turn.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0b3c17d9c236933cfe3773254414ec0cbbf84251/screens/jam/a01-turn.png" width="49%" align="top" alt="Cycles · MIDI 1 au tour 3, Jack canal 1" title="Cycles · MIDI 1 au tour 3, Jack canal 1"></a><a href="../screens/jam/a01-hit.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@0b3c17d9c236933cfe3773254414ec0cbbf84251/screens/jam/a01-hit.png" width="49%" align="top" alt="Line · prochaine frappe 4 sur MIDI 1, Jack canal 1" title="Line · prochaine frappe 4 sur MIDI 1, Jack canal 1"></a>
</p>

## Relâcher un pad pendant un accord renversé

Si un do monte d’une octave dans un renversement, la fin d’un ancien do aigu de la même piste peut couper le nouveau. Les quatre styles de renversement ne reportent cette fin que lorsque le séquenceur l’attribue à la même rangée, sur la même sortie, le même canal et à la même hauteur. Un pad joué à la main garde sa fin immédiate et sa vélocité de relâchement. Une autre piste garde aussi sa fin. **Stop** vide les fins retenues.

La limite reste de trois fins supplémentaires par voix déplacée. Pour un accord complet de huit entrées ou une origine incertaine, les fins passent immédiatement. Cela vaut même avec exactement huit notes. Avec Pulses, la protection dépend du pas source renvoyé par le séquenceur. Si cette adresse ne fait plus partie de la piste en lecture, la fin passe aussi, avec un risque de note écourtée. Sur un récepteur qui coupe toutes les notes identiques à la première fin, deux pistes ou un pad peuvent encore se couper. Avec Echo seul, la note d’origine garde sa fin. Si deux répétitions identiques se chevauchent après Stop, la première échéance porte la fin supplémentaire. Sépare les canaux si les durées doivent rester indépendantes. [Limites de Step ARP](jam-j42.fr.md)

## Récupérer ses réglages

Les [sets d’usine et anciens projets](jam-j44.fr.md) prennent des valeurs neutres pour les réglages absents. A01 conserve le format existant. Un set utilisant des fonctions de Jam peut nécessiter Jam pour être relu.

Si la lecture du fichier de réglages échoue, A01 ne remplace pas un fichier existant par des valeurs par défaut. Au redémarrage, une copie de travail différente reste disponible sans écraser les réglages reconnus du projet.

- **Pour conserver tes modifications**, arrête la lecture et choisis **Save Project As** avec un nom inédit. Vérifie la copie avant de quitter le projet.
- **Pour retrouver les réglages enregistrés**, rouvre explicitement le projet d’origine. Cette action peut abandonner les changements présents uniquement dans la copie de travail.

**Settings unsaved** avertit que le fichier de réglages du projet est protégé. Une sauvegarde sous le même nom ne déverrouille pas un fichier refusé. Un arrêt pendant une écriture peut laisser un fichier incomplet. Conserve une sauvegarde séparée des originaux. La copie de travail peut être remplacée et Undo ne restaure pas un fichier sur carte.

Si **Save failed** apparaît, trois écritures successives ont échoué. Laisse la machine à l’arrêt. Jam tente de nouveau la sauvegarde toutes les 1,5 seconde. Le message est émis une fois par série d’échecs. Vérifie la copie après réouverture avant de considérer les modifications comme enregistrées.

**Utilise un nom inédit même après une erreur de lecture.** Si tu choisis un projet existant, le logiciel d’origine peut en remplacer le contenu tandis que Jam conserve les anciens réglages. Si la carte se remplit pendant la copie, un fichier incomplet peut rester protégé. Libère de la place et sauvegarde sous un nouveau nom. Une fois la copie récupérée et enregistrée, une nouvelle sauvegarde explicite vers une cible valide peut de nouveau la modifier.

[Préparer le kit privé Play+](jam-a01-install.fr.md) · [Essais physiques encore nécessaires](TESTING.md)
