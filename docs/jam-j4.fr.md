# J4 · Swap Steps, Scatter Steps et In Scale+

[English](jam-j4.en.md) · [Code testé](https://github.com/Malakof/freeplay/tree/58298924104859b9a7534e4875ab1c13613d8435) · [J3, Echo et Thin Out](jam-j3.fr.md)

Ces trois modes de [Randomize d’envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c) fonctionnent sur les pistes de samples et de MIDI de FreePlay. Les captures viennent du panneau virtuel de la Play+. La Play 1.6.0 (RT et K66) et la Play+ 1.3.0 ont été testées en émulation uniquement.

## Essayer les trois modes

1. Sur une piste MIDI de 16 pas, programmer huit notes sur les pas impairs, de 1 à 15. Varier les hauteurs pour mieux entendre les échanges. Appuyer ensuite sur le pad de sélection tout à droite de la rangée pour sélectionner la piste entière, silences compris.
2. Toucher **Randomize**. Appuyer sur la touche inférieure à gauche de l’écran pour choisir **Type**, puis tourner le potentiomètre. Après **Thin Out** viennent **Swap Steps**, **Scatter Steps**, **In Scale+** et **In Scale**.
3. Revenir sur la ligne du haut et augmenter le pourcentage pendant la lecture. Pour les deux modes de déplacement, les pads turquoise indiquent où arriveront les notes déplacées. Les autres pas conservent leurs couleurs habituelles.
4. Redescendre à **0 %** pour retrouver la phrase d’origine. Pour garder la variation, appuyer sur la touche physique **Save** à droite des potentiomètres. Elle applique la variation au motif (**Apply**). Le pourcentage revient à zéro. Pour annuler, quitter avec **Back**, puis faire **Shift + Back**.

| Swap Steps | Scatter Steps | In Scale+ |
|---|---|---|
| [![Choisir Swap Steps sur MIDI 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/swap-steps.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/swap-steps.png) | [![Choisir Scatter Steps sur MIDI 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/scatter-steps.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/scatter-steps.png) | [![Choisir In Scale+ sur une piste de samples](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/in-scale-plus.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/in-scale-plus.png) |

### Changer les notes en gardant le rythme

**Swap Steps** permute les pas actifs. Dans l’exemple, les notes tombent toujours sur les pas impairs. À 50 %, quatre notes échangent leur place. À 100 %, les huit changent de place. Si deux sons sont identiques, l’échange peut passer inaperçu. Il faut au moins deux pas actifs éligibles.

### Déplacer les accents et les silences

**Scatter Steps** utilise les cases vides de la sélection en priorité. À 100 % dans l’exemple, les huit notes arrivent sur les pas pairs, de 2 à 16. Sans case vide, rien ne bouge. Essayer alors **Swap Steps**.

Même avec une seule case vide, tous les pas tirés changent de place. Par exemple, A B C – peut devenir B C – A. Le [cas limite signalé à envyu](https://github.com/envyuu/play-envyu/issues/10) pouvait laisser B et C à leur place.

L’écran affiche le type et le pourcentage. Pour suivre le déplacement, regarder les pads. Dans l’exemple à 100 %, ● indique un pas actif et · un silence.

| Rangée | 1–4 | 5–8 | 9–12 | 13–16 |
|---|---|---|---|---|
| Départ | ● · ● · | ● · ● · | ● · ● · | ● · ● · |
| Swap Steps | ● · ● · | ● · ● · | ● · ● · | ● · ● · |
| Scatter Steps | · ● · ● | · ● · ● | · ● · ● | · ● · ● |

| Écran de réglage de Swap Steps | Écran de réglage de Scatter Steps |
|---|---|
| [![Préécoute de Swap Steps](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/swap-steps-preview.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/swap-steps-preview.png) | [![Préécoute de Scatter Steps](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/scatter-steps-preview.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@58298924104859b9a7534e4875ab1c13613d8435/screens/jam/scatter-steps-preview.png) |

Pour les deux modes, le pourcentage s’applique aux pas actifs éligibles de chaque piste. Le nombre obtenu est arrondi au plus proche. Dès que la valeur est positive, le minimum est de deux pas pour Swap et d’un pour Scatter, si la sélection contient assez de pas et de cases vides pour le mode choisi. Le tirage est propre à chaque piste.

La note voyage avec ses réglages de pas, dont la vélocité, la durée, les CC, les conditions, les répétitions et le microdécalage. Les pas de verrouillage seuls, les pas MIDI **No Note**, les pas hors sélection et ceux au-delà de la longueur de piste restent en place. Les réglages cachés d’une case vide sont conservés dans le silence qui la remplace. Une condition peut toujours empêcher une note de jouer.

### Introduire des notes hors gamme

**In Scale+** tire une nouvelle hauteur à une octave au maximum de la note d’origine. La gamme et la tonique de la piste s’appliquent, ou celles du projet si la piste en hérite. Le pourcentage donne la probabilité de modifier chaque note. Au-dessus de 50 %, un second tirage peut faire sortir une note de la gamme.

| Réglage | Probabilité de modifier une note | Part théorique hors gamme parmi les notes modifiées |
|---|---:|---:|
| 50 % | 50 % | 0 % |
| 75 % | 75 % | 12,5 % |
| 100 % | 100 % | 25 % |

Ces proportions décrivent des probabilités, sans quota par motif. Si **Scale Filter** est actif, si la gamme est chromatique ou si aucune note extérieure n’est disponible, le résultat est celui d’**In Scale** pour la même graine. Les pas de verrouillage seuls et **No Note** restent inchangés.

Pour situer les commandes physiques, consulter la [rubrique Randomize du manuel Play+](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/15093924/Polyend-Play-Manual-1v2b.pdf#page=174).

## Projets et précautions

J4 n’ajoute aucun champ au format des projets. La préécoute reste en mémoire vive. **Apply** modifie le motif et les réglages de pas existants. Garder une copie séparée du projet et lire les [précautions de compatibilité de J3](jam-j3.fr.md#projets-et-retour-à-une-version-précédente) avant de changer de version. Les téléchargements du projet d’origine ne contiennent pas J4.

## Essais sur les trois profils

Les 784 contrôles passent sur les images ARM ci-dessous. Le total inclut les régressions des lots précédents et les 12 contrôles MIDI supplémentaires sur Play+.

| Contrôle | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Construction et vérification | 7/7 | 7/7 | 9/9 |
| Swap et Scatter, pads, sortie Jack, Apply et Undo | 29/29 | 29/29 | 29/29 |
| Changements et Apply en lecture | 6/6 | 6/6 | 6/6 |
| Allocation et démarrage sans préécoute | 3/3 | 3/3 | 3/3 |
| Couleurs de dossier et préécoute des samples | 13/13 | 13/13 | 13/13 |
| Exemple du guide avec les commandes du panneau | 4/4 | 4/4 | 4/4 |
| Swap et Scatter, 16 pistes de 64 pas | 10/10 | 10/10 | 10/10 |
| In Scale+, probabilités et filtres | 16/16 | 16/16 | 16/16 |
| Echo, commandes et sortie Jack | 17/17 | 17/17 | 17/17 |
| Thin Out, écoute, pads, Apply et Undo | 31/31 | 31/31 | 31/31 |
| Thin Out, 1 024 pas actifs | 4/4 | 4/4 | 4/4 |
| Changement de motif par les pads pendant la préécoute | 4/4 | 4/4 | 4/4 |
| Autres effets MIDI, arrêt et relâchement | 33/33 | 20/20 | 20/20 |
| Sauvegarde des réglages ARP et Echo puis redémarrage | 3/3 | 3/3 | 3/3 |
| Randomize sur samples | 31/31 | 31/31 | 31/31 |
| Variations de gamme, durée et arpèges | 26/26 | 26/26 | 26/26 |
| Call & Response | 26/26 | 26/26 | 24/24 |
| Durée sur la sortie Jack | 1/1 | 1/1 | 1/1 |
| Comparaison audio au firmware officiel | 2/2 | 2/2 | 2/2 |
| Contrôles MIDI supplémentaires | 12/12 | — | — |

Le test MIDI compare les notes émises en préécoute et après Apply, puis contrôle chaque octet après Undo. Un deuxième scénario tourne le potentiomètre et applique la variation en lecture, puis vérifie que chaque Note On a son Note Off. Les cinq captures sont identiques sur les trois profils.

Le test de gamme compare 512 graines par réglage. À 50 %, aucune des 261 notes modifiées ne sort de la gamme. À 51 %, on en compte 2 sur 266, puis 39 sur 387 à 75 % et 112 sur 512 à 100 %. Les tests audio sans effet actif comparent les échantillons communs à ceux du firmware officiel, avec et sans verrous de paramètres. Ils sont identiques bit à bit.

### Charge et espace disponible

La boucle principale prépare les déplacements. Le séquenceur consulte la position source sans verrou d’édition. Avant Apply, le firmware vérifie que chaque emplacement a une source unique sur sa piste. Il modifie une piste à la fois avec un seul tampon de 38 octets. Les deux plans de préécoute utilisent ensemble 1 800 octets de RAM de plus que dans J3.

Au démarrage du projet d’essai, la zone de 65 536 octets réservée par FreePlay contient les deux plans. Il y reste 52 768 octets sur Play+ et 52 856 sur Play RT. La Play K66 utilise l’allocateur d’origine. Il accepte encore une demande de 4 096 octets au démarrage et lors d’un essai séparé après trois chargements de WAV et la saisie de huit pas. Ces mesures dépendent du projet. Sur les trois profils, le test d’initialisation incomplète revient au lecteur d’origine sans consulter le plan.

| Instructions ARM en émulation | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Swap · premier calcul avec rafraîchissement des pads | 592 032 | 612 253 | 599 786 |
| Swap · lecture du dernier pas | 181 | 190 | 180 |
| Swap · Apply sur 16 pistes | 437 721 | 453 409 | 449 898 |
| Swap · verrou d’édition le plus long sur une piste | 14 322 | 14 393 | 14 389 |
| Scatter · premier calcul avec rafraîchissement des pads | 587 388 | 607 281 | 594 966 |
| Scatter · lecture du dernier pas | 181 | 190 | 180 |
| Scatter · Apply sur 16 pistes | 480 681 | 496 041 | 492 682 |
| Scatter · verrou d’édition le plus long sur une piste | 20 300 | 20 368 | 20 364 |

| Bloc ajouté, en octets | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Capacité | 143 360 | 65 536 | 71 936 |
| Marge avant remplissage | 9 204 | 7 624 | 10 708 |

La marge concerne uniquement ce bloc de flash. Les comptes d’instructions ne mesurent ni la latence ni la marge audio réelle. La charge en lecture prolongée avec horloge externe, notes tenues, changements de motif et streaming SD reste à vérifier sur machine.

### Reproduire les essais

Suivre les [commandes de construction de J1](jam-j1.fr.md#contrôles-sur-firmware-émulé) sur la révision J4. Les essais suivants utilisent un répertoire temporaire par suite et par image.

```sh
set -e
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66; do
    image=cfw/build/jam-play/PolyendPlay_FreePlay.ppf
    if [ "$profile" = playplus-1.3.0 ]; then
        image=cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
    fi
    for test in steps steps_live steps_memory steps_panel steps_dense colors scale_plus echo_styles thin thin_dense thin_pattern midifx arp_restart rnd generative response length; do
        VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 "cfw/tests/vdev_$test.py" "$image"
    done
done
```

Empreintes SHA-256 des images locales de test

- Play+ 1.3.0 · `c91cd18e747ab48f210f1ba5679d508339a1b1c4462cbde19281ff348f498ea7`
- Play 1.6.0, RT et K66 · `fa6e7ad424744c4ba864fc25dc795f763820dc09f4e074a377d9759f80133b34`
