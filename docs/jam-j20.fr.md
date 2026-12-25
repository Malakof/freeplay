# J20 · Pulses On Fill

[English](jam-j20.en.md) · [Guide](../README.fr.md) · [Pulses et Rotate](jam-j18.fr.md) · [Hits Mirror](jam-j21.fr.md) · [Suivi](jam-campagne.fr.md)

**En développement sur Play+, Play RT et Play K66.** La [bêta publique J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) propose la préécoute continue. J20 permet de préparer une transition sur les pads pendant que le motif d’origine joue.

[![Pulse Tools · On Fill](https://cdn.jsdelivr.net/gh/Malakof/freeplay@6be059dd70125194819326aba3c9ab7d1c2b8cff/screens/jam/on-fill.png)](../screens/jam/on-fill.png)

## Une grosse caisse, cinq frappes

1. Sur une piste de 16 pas, saisis une grosse caisse au premier pas. Choisis **Menu → Jam → Pulse Tools → On Fill**. Reviens à la grille, sélectionne la piste entière avec son pad tout à droite et lance la lecture.
2. Sans tenir de pas, maintiens **Shift** et tourne **Track Length** de quatre crans à droite. Les pads montrent les frappes **1, 5, 8, 11, 14**. Tu entends toujours la grosse caisse au premier pas.
3. Maintiens **Shift**, puis touche **Chance** sans tourner. Tu peux relâcher Shift. Tant que tu touches Chance, la piste joue la répartition préparée. C’est le [Fill momentané](jam-j16.fr.md). Inutile d’appuyer sur le bouton Fill de la façade.
4. Lâche **Chance** en cours de mesure. Le motif d’origine reprend dès le prochain pas, sans repartir au début. Les notes longues et les échos déjà déclenchés peuvent finir après le geste. Retouche Chance avec Shift pour rejouer la transition.

## Ajuster ou annuler

Avec **Shift**, tourne **Filter** pour décaler les frappes libres, **Sample Attack** pour déplacer le curseur blanc, **Repeat** à droite pour protéger la position d’origine ou à gauche pour la libérer. Le turquoise signale les frappes libres. Le rose indique une frappe protégée, le rose sombre un silence protégé. Le curseur blanc a priorité.

**Shift + Move à gauche** abandonne la préparation sans écriture. Aucun Undo nécessaire. Pour comparer en continu, choisis **Pulse Tools → On**. Pour conserver la répartition, [copie-la à l’arrêt sur une variation vide](jam-j22.fr.md#conserver-une-copie).

- Les nouvelles frappes reprennent le premier pas jouable et ses conditions. Le message **No Fill / hits** indique le nombre de frappes prévues quand la condition du premier pas bloque ses copies pendant le Fill. Annule la préparation et vérifie ce pas avant de modifier sa condition. Les pads montrent les positions prévues, même si une condition empêche de les entendre.
- Annule avant de modifier la rangée. Toucher un pas peut éditer l’original. Ouvrir les variations sur cette ligne en préécoute, changer de motif, passer en Live Rec ou désactiver Pulse Tools interrompt la préparation.
- Au prochain appui sur Chance ou avant la copie, un changement de longueur, de présence ou de protection automatique des pas annule la préparation.
- Le geste commande aussi les conditions **Fill held / No Fill** et, si tu l’as choisi, **Hits Mirror**. Pour isoler le rythme, mets **Line → Off** et commence sans condition.

## Contrôle à reproduire

Dans [vdev_fill_live.py](../cfw/tests/vdev_fill_live.py), sans option, comparer la grille et la sortie Jack avant, pendant et après le Fill. Vérifier la reprise au pas 12 après le pas 11, la fin de la note longue, la traîne d’Echo, l’accord Strum avec Rotate et deux positions protégées, puis la condition No Fill. Sur machine, vérifier aussi le toucher de Chance et la lisibilité des pads.
