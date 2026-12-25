# J3 · Echo et Thin Out

[English](jam-j3.en.md) · [J4 · Swap Steps, Scatter Steps, In Scale+](jam-j4.fr.md)

Sur **Play+ 1.3.0** et **Play 1.6.0** (RT et K66), cette [révision expérimentale](https://github.com/Malakof/freeplay/tree/357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e) reprend deux échos et un générateur rythmique de [play-envyu](https://github.com/envyuu/play-envyu/tree/f82b95f). Les captures viennent du panneau virtuel de la Play+. Les essais sur machine restent à faire.

## Faire rebondir une note ou monter la vélocité

1. Sur une piste MIDI, toucher **Repeat**. Maintenir **Shift** et appuyer sur la touche inférieure à gauche de l’écran pour ouvrir **Echo**.
2. Sur la première position, cliquer sur l’encodeur pour passer sur **ON** si nécessaire. Avancer de cinq crans, après **Pitch**, pour atteindre le nom du préréglage dans l’en-tête.
3. Cliquer et tourner pour parcourir les préréglages. Le dessin et les quatre valeurs montrent le choix en attente. Quand « Click to load » est affiché, cliquer pour charger les valeurs ou appuyer sur **Back** pour annuler. La musique conserve le réglage précédent jusqu’à validation.
4. Essayer une note isolée, puis un arpège. Les quatre paramètres restent modifiables. L’indication **Custom** apparaît dès qu’ils ne correspondent plus à un préréglage.

| Choix en attente | Oct PingPong | Swell |
|---|---|---|
| [![Confirmer le préréglage](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/echo-load.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/echo-load.png) | [![Quatre rebonds à l’octave](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/oct-pingpong.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/oct-pingpong.png) | [![Quatre répétitions de plus en plus fortes](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/swell.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/swell.png) |

| Préréglage | Ce que l’on entend | Valeurs chargées |
|---|---|---|
| **Oct PingPong** | Les répétitions alternent entre l’octave supérieure et la note jouée. Chacune garde 80 % de la vélocité précédente. | 4 répétitions, intervalle 1/16, Fade 20 %, Pitch Oct PP |
| **Swell** | Les répétitions gardent la hauteur et gagnent 25 % de vélocité à chaque rebond, jusqu’à 127. Commencer doucement pour entendre la montée. | 4 répétitions, intervalle 2/16, Fade Swell, Pitch 0 |
| **Default** | L’écho d’origine de FreePlay. | 4 répétitions, intervalle 3/16, Fade 30 %, Pitch 0 |

La durée d’une répétition est la moitié de son intervalle. Si une transposition dépasse 127, les répétitions s’arrêtent. **Oct PingPong** ne fait donc aucun rebond à partir de la note MIDI 116. Il s’agit d’un changement d’octave, sans déplacement dans le panoramique.

Pour ne changer qu’un paramètre, tourner **Pitch** d’un cran au-delà de +12 pour obtenir **Oct PP**, ou **Fade** d’un cran sous 0 % pour obtenir **Swell**. Les deux peuvent se combiner. Le chargement d’un préréglage remplace les quatre valeurs du canal MIDI concerné. Il conserve les interrupteurs et les réglages de l’arpégiateur. Les pistes qui partagent le canal partagent l’effet.

## Alléger une phrase en jouant

Sur une piste MIDI ou de samples, programmer huit pas consécutifs puis resélectionner la piste. Dans **Randomize**, choisir **Thin Out** sur la ligne **Type**, entre **Action Dice** et **In Scale**. Revenir sur la ligne du haut et monter progressivement le pourcentage.

| Type | Préécoute |
|---|---|
| [![Thin Out dans la liste des types](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/thin-out.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/thin-out.png) | [![Préécoute à 50 %](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/thin-preview.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/thin-preview.png) |

- Jusqu’à 74 %, les pas 1, 5, 9, 13 et leurs équivalents sur les pages suivantes restent protégés. À 50 % sur les huit pas de l’exemple, trois des six autres pas sont écartés. Il en reste cinq.
- À partir de 75 %, tous les déclenchements éligibles participent au tirage. Le résultat peut donc changer en franchissant ce seuil. À 100 %, au moins un déclenchement éligible reste sur chaque piste qui en avait un.
- Les pads des pas écartés s’assombrissent. Revenir à 0 % pour retrouver la phrase, ou appuyer sur **Save** pour désactiver les déclenchements écartés et remettre le montant à zéro. Pour annuler après validation, quitter la page avec **Back**, puis utiliser **Shift + Back**.

Le tirage porte sur les pas sélectionnés dans la longueur de la piste. Il ignore les trous, les pas de verrouillage seuls et les pas MIDI **No Note**. Un pas qui porte une note et des contrôleurs peut être écarté avec ses contrôleurs. La protection d’un pas ne garantit pas un son à chaque tour si une condition de lecture s’applique.

Le calcul reprend les règles de densité d’envyu avec le tirage de FreePlay. La même sélection et la même graine donnent le même résultat en préécoute et après Apply. Le calcul se fait dans la boucle principale. Le séquenceur consulte un masque déjà calculé.

## Projets et retour à une version précédente

Le format du fichier de projet reste inchangé. L’état temporaire de Thin Out occupe 288 octets en mémoire vive. Les nouveaux réglages d’Echo emploient deux valeurs auparavant inutilisées. J2 interprète **Swell** comme une atténuation de 90 % et **Oct PP** comme une transposition de +12 à chaque répétition. Avant de revenir à J2, conserver une copie du projet et remettre **Default** ou des valeurs numériques sur les canaux concernés. Une modification de motif déjà appliquée reste inscrite dans le motif.

## Essais sur les trois profils

Les tests exécutent le firmware ARM sur le banc virtuel de FreePlay. Chaque série utilise une carte SD virtuelle séparée. Les mêmes images de firmware servent à tous les essais d’un profil.

| Contrôle | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Vérifications intégrées à la construction | 7/7 | 7/7 | 9/9 |
| Préréglages Echo, commandes et sortie Jack | 17/17 | 17/17 | 17/17 |
| Thin Out, écoute, LED, Apply et Undo | 31/31 | 31/31 | 31/31 |
| Thin Out, 1 024 pas actifs | 4/4 | 4/4 | 4/4 |
| Changement de motif par les pads pendant la préécoute | 4/4 | 4/4 | 4/4 |
| Autres effets MIDI, arrêt et relâchement | 33/33 | 20/20 | 20/20 |
| Sauvegarde des réglages ARP et Echo puis redémarrage | 3/3 | 3/3 | 3/3 |
| Randomize sur samples | 31/31 | 31/31 | 31/31 |
| Variations de gamme, durée et arpèges | 26/26 | 26/26 | 26/26 |
| Call & Response | 26/26 | 26/26 | 24/24 |
| Durée sur la sortie Jack | 1/1 | 1/1 | 1/1 |
| Comparaison audio au firmware officiel | 2/2 | 2/2 | 2/2 |

Les cinq écrans de J3 sont identiques au pixel près sur les trois profils. La sortie Jack virtuelle reproduit les hauteurs 60, 72, 60, 72, 60 avec Oct PingPong et les vélocités 64, 80, 100, 125, 127 avec Swell. Le test de redémarrage conserve les sept canaux MIDI, dont deux qui utilisent à la fois un mode ARP étendu et un nouveau préréglage d’Echo.

Les 12 contrôles ARM supplémentaires de la Play+ passent également. Ils couvrent notamment les limites de hauteur et de vélocité, les réglages personnalisés, la confirmation sans modification, la saturation de la file d’attente, l’arrêt et le redémarrage. Pour les deux essais audio par profil, les échantillons communs sont identiques bit à bit à la référence officielle de la même carte, avec et sans verrouillage de paramètres et sans effet actif.

### Charge et limites

Un essai remplit les 16 pistes de 64 pas. À 100 %, les 1 008 pas écartés correspondent exactement à la préécoute. Le passage au motif 2 puis le retour au motif 1 se font par les pads, transport arrêté. Un nouveau pas placé dans la même colonne du second motif reste actif et ne reprend pas le masque du premier. Le motif d’origine conserve les quatre pas saisis. Un autre contrôle lit le masque entre deux passages de la boucle principale. Le premier prototype laissait revenir des notes quand le pourcentage changeait. La version corrigée garde le dernier masque jusqu’au suivant et le désactive immédiatement à zéro.

| Instructions ARM comptées en émulation | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Premier calcul avec rafraîchissement des pads | 579 516 | 601 017 | 588 149 |
| Lecture du masque pour un pas de la dernière piste, sans verrou | 175 | 187 | 177 |
| Apply sur les 16 pistes | 200 360 | 214 361 | 210 666 |
| Partie d’Apply entre les entrées de verrouillage et de déverrouillage | 18 616 | 17 587 | 17 583 |

Ces chiffres donnent le nombre d’instructions exécutées dans ce scénario. Ils ne mesurent ni la latence ni la marge audio sur les processeurs réels. Une session prolongée avec horloge externe, des notes tenues, des changements de motif et une carte SD chargée reste à vérifier sur matériel, en particulier sur K66.

| Espace du bloc ajouté, en octets | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Capacité du bloc | 143 360 | 65 536 | 71 936 |
| Marge avant remplissage | 9 324 | 7 744 | 10 916 |

Les trois fonctions tiennent sur les trois profils. La marge de ce bloc ne représente ni la RAM libre ni toutes les zones de flash utilisables.

### Reproduire les essais

Reprendre les [commandes de construction de J1](jam-j1.fr.md#contrôles-sur-firmware-émulé) sur cette révision. Pour les tests du panneau et de la sortie Jack, utiliser un répertoire temporaire propre par suite et par image.

```sh
set -e
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66; do
    image=cfw/build/jam-play/PolyendPlay_FreePlay.ppf
    if [ "$profile" = playplus-1.3.0 ]; then
        image=cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
    fi
    for test in echo_styles thin thin_dense thin_pattern midifx arp_restart rnd generative response length; do
        VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 "cfw/tests/vdev_$test.py" "$image"
    done
done
```

Empreintes SHA-256 des fichiers de test locaux, construits avec Apple Clang en mode release.

- Play+ 1.3.0 · `f4c16fc02006bfe5ed1ade0365ee879b679b75a869a93bd79a93fde7e80f3e06`
- Play 1.6.0, RT et K66 · `19fd807f76a7137325a5847a80d3c3e87e0489f51ae643886ccd6c76beb5ca67`
