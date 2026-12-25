# J1 · Jouer avec Call & Response

[English](jam-j1.en.md) · [J4 · Swap Steps, Scatter Steps, In Scale+](jam-j4.fr.md)

La [révision J1](https://github.com/Malakof/freeplay/tree/33ec72fdde344f2e27f33a63fc2377f086f465ba) ajoute **Call & Response** et deux correctifs MIDI à la Play+ 1.3.0 et aux deux révisions de la Play 1.6.0. [Beat Slicer](beat-slicer.md) reste réservé à la Play+. Les images J1 ont été testées en émulation. Aucun appareil physique n’a été flashé et les fichiers d’installation 1.0.2 du dépôt ne contiennent pas J1.

Les chiffres ci-dessous correspondent à J1. La [révision J2](jam-j2.fr.md) reprend ces fonctions et ajoute les variations de gamme et de durée ainsi que trois arpèges et la cadence 1/2.

| Sélectionner le type | Écouter la réponse |
|---|---|
| [![Le réglage Type de la piste MIDI 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/response.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/response.png) | [![Randomize à 100 %](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/amount.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/amount.png) |

1. Programmer quatre ou huit notes sur une piste MIDI ou de samples. **Resélectionner la piste après la saisie des pas**. En l’absence de sélection, les valeurs restent vides.
2. Ouvrir **Randomize**, choisir la rangée **Type** et tourner jusqu’à **Call & Response**. Sur les pistes de samples, le type suivant est Start Scatter.
3. Revenir à la rangée du haut et écouter en lecture. À 100 %, sur huit notes, les notes 5 à 7 reprennent les hauteurs 1 à 3. La huitième reprend la quatrième avec une variation d’un ou deux degrés dans la gamme de la piste. Le rythme, les vélocités et les contrôleurs restent en place.
4. Redescendre à 0 % pour réentendre la phrase intacte. Appuyer sur **Save** dans Randomize pour écrire la préécoute, puis **Back** pour quitter la page et **Shift + Back** pour annuler.

Chaque piste est traitée séparément dans l’ordre des pas sélectionnés. Les silences, les pas de verrouillage seuls et les pas MIDI « No Note » sont exclus. Sur cinq notes, la troisième reste intacte. Le pourcentage règle la probabilité de remplacer chaque note de réponse, y compris la dernière. La graine reste fixe entre préécoute et application. Aux limites de hauteur, le moteur peut repartir dans l’autre sens. [Algorithme d’origine dans envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L403-L416).

**Avec une boîte à rythmes MIDI**, chaque numéro de note peut désigner un instrument différent. Dans ce cas, le changement de hauteur peut déclencher une autre percussion. Pour conserver strictement l’instrument, privilégier les variations de vélocité, de probabilité ou de répétition.

## Batterie DS sans changer de firmware

[Le générateur pour ordinateur](../cfw/tools/ds_kit.py) appelle les modèles et les mutations d’[envyu DS](https://github.com/envyuu/play-envyu/tree/f82b95f/fw) dans une copie locale du projet. Il utilise un compilateur C et Python 3.

```sh
python3 cfw/tools/ds_kit.py ../play-envyu DS-Jam.zip --seed 42
```

Extraire l’archive et copier le dossier **DS Jam** dans **Samples** sur la carte SD. Charger les WAV comme des samples ordinaires. Chaque modèle produit trois versions. A conserve les paramètres initiaux, B applique une mutation légère (60/255), C une mutation plus marquée (160/255). Le rendu est en mono, 16 bits, 44,1 kHz. Une autre graine produit de nouvelles variations. Choisir un nouveau nom d’archive à chaque export.

Le premier kick a été chargé et joué sur une Play+ virtuelle avec le firmware officiel 1.3.0. Les 24 sons couvrent Kick, Kick 2, Snare, Snare 2, Hat, Clap, Tom et Cowbell. Ils ne contiennent aucun en-tête de preset DS. On peut les séquencer, les filtrer et les découper avec le lecteur existant. L’édition du modèle, la mutation sur la machine, ses huit niveaux d’annulation et les modulations de synthèse restent à porter.

## Correctifs MIDI

- [FreePlay #5](https://github.com/sloppyjoo/freeplay/issues/5) · L’affichage de l’arpégiateur s’arrête si la dernière note est relâchée entre la recherche de l’accord et sa lecture. Le test ARM force ce cas de concurrence. Aucune panne physique n’a été reproduite.
- [FreePlay #7](https://github.com/sloppyjoo/freeplay/issues/7) · Quand le pilote reçoit All Notes Off (CC123), il libère l’arpège et les échos actifs du port et du canal concernés, annule les répétitions à venir et transmet le CC d’origine. La file est modifiée sous protection contre les interruptions. Les envois aux pilotes ont lieu après restauration du masque initial.

## Espace disponible

Le tableau mesure le bloc ajouté par FreePlay, en octets, en-tête compris. Chaque révision possède sa propre carte mémoire. Ces chiffres ne mesurent ni la RAM ni la capacité totale de la mémoire flash.

| Cible | Budget retenu | Occupé J1 | Marge |
|---|---:|---:|---:|
| Play+ 1.3.0 | 143 360 | 132 884 | **10 476** |
| Play 1.6.0 RT1062 | 65 536 | 56 672 | **8 864** |
| Play 1.6.0 K66 | 71 936 | 60 448 | **11 488** |

Sur Play+, B1 laissait 1 808 octets. J1 déplace les icônes dans les zones que FreePlay récupère en compressant les polices. La même disposition convient à la Play RT. La K66 y stockait déjà ses icônes. Les limites restent inchangées. Sur Play+, la marge est mesurée avant remplissage du bloc à 140 Kio. Le type Randomize y occupe un autre emplacement, dans l’espace récupéré sur les listes Auto Name.

**Essai d’édition de liens.** Un bloc témoin de 36 Kio (36 864 octets, alignement 4) a été ajouté aux ressources des polices dans trois constructions temporaires, puis retiré. Il tient sur les trois profils. Ce test prouve le placement d’une constante. L’exécution d’un synthé nécessite aussi les fonctions de calcul, la mémoire des voix et la tenue des délais audio.

À titre indicatif, les objets ARM des cinq fichiers DS du donneur pèsent 34 191 octets sur M7 Play+ et 35 549 sur M4 K66 à `-Oz`, avant édition de liens, hors dessin de page et LFO. Le moteur seul pèse respectivement 17 490 et 18 250 octets. Le pilote de voix suppose la disposition du lecteur K66. Il faudra adapter les gains, les enveloppes et les références aux buffers de chaque carte. La prochaine étape proposée est une préécoute calculée en RAM par petits lots, puis un éditeur Mutate / Undo, une sauvegarde asynchrone et enfin un essai du moteur en direct sous charge.

## Contrôles sur firmware émulé

| Suite | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Vérifications ARM de la construction | 7/7 | 7/7 | 9/9 |
| MIDI FX | 33/33 | 20/20 | 20/20 |
| Randomize, tous types | 26/26 | 26/26 | 26/26 |
| Call & Response | 26/26 | 26/26 | 24/24 |

Deux contrôles de repli concernent uniquement les cartes avec une extension distincte. Les tests incluent une vraie séquence de commandes du panneau virtuel, la sortie du pilote Jack, les gammes par piste, les bornes, la préécoute, Apply et l’annulation. Le scénario MIDI FX étendu sur Play+ couvre aussi USB, les synthés internes et une reprise immédiate de la même hauteur.

Sur Play+, 5/5 cas d’interruption MIDI, 24/24 cas Beat, 12/12 contrôles de vues MIDI, 11/11 contrôles de la page Firmware et 2/2 contrôles de démarrage dégradé passent. Les deux comparaisons audio sont identiques au firmware officiel. Les deux comparaisons MIDI passent, avec les mêmes 24 messages de notes et un décalage d’un bloc sur le premier CC123 de Stop, dans la tolérance de deux blocs du test.

Construction avec Apple Clang 17 et les images officielles locales. Exécuter depuis la racine après [installation des dépendances](DEVELOPING.md), avec un répertoire de test distinct par binaire et par profil.

```sh
export CC=clang CFW_RELEASE=1
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/jam-playplus
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/jam-play
python3 cfw/tests/midi_interrupt.py cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
VPLAY_PROFILE=playplus-1.3.0 VPLAY_DIR="$(mktemp -d)" python3 cfw/tests/vdev_response.py cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
for profile in play-1.6.0-rt play-1.6.0-k66; do
    VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 cfw/tests/vdev_response.py cfw/build/jam-play/PolyendPlay_FreePlay.ppf
done
```

**Reste à mesurer sur appareil** · La latence sous charge, une reprise au moment exact de Stop, le comportement d’une carte SD lente, la stabilité sur une session longue et le chargement effectif du firmware. Aucun résultat virtuel ne garantit la récupération après une mise à jour interrompue.
