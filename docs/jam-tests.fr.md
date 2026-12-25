# Essais de J5 à J18

> Ces résultats et propositions concernent J18. [Correction MIDI, mesures et essais de J19](jam-j19.fr.md).

> **Historique des lots.** Pour les empreintes des fichiers identifiés J18, les essais MIDI longs et les limites matérielles, voir le [bilan final](jam-qualification.fr.md). Les empreintes antérieures ci-dessous identifient les versions testées à chaque étape.

[English](jam-tests.en.md)

Chaque ligne correspond à une compilation distincte et à une revue de conception et de code par Fable high. Les chiffres comptent les assertions des scénarios exécutés sur le firmware ARM émulé. Une même régression peut revenir dans plusieurs lignes.

| Lot | Play+ 1.3.0 | Play 1.6.0 RT | Play 1.6.0 K66 | Vérifications |
|---|---:|---:|---:|---|
| [J5](jam-j5.fr.md) | 78 | 78 | 78 | Trois variantes, préécoute, application, annulation et régressions de J4 |
| [J6](jam-j6.fr.md) | 11 | 11 | 11 | Aller-retour dans les deux banques, indicateurs, pistes distinctes sur le même canal |
| [J7](jam-j7.fr.md) | 32 | 32 | 32 | Seize échos, douze voix occupées et coupure en pleine note |
| [J8](jam-j8.fr.md) | 56 | 56 | 56 | Seize mouvements de CC, pistes partagées, changements de pad et restauration |
| [J9](jam-j9.fr.md) | 32 | 29 | 29 | Accord plaqué, Strum, arpège, superposition, données étrangères et synthé Play+ |
| [J10](jam-j10.fr.md) | 179 | 176 | 179 | Boucles dans les deux sens, découpe, Stop, réouverture de projet, régressions J5 à J9 et mémoire |
| [J11](jam-j11.fr.md) | 101 | 101 | 101 | Menu Jam, retour aux commandes d’origine, moyenne audio injectée et tests de Perform |
| [J12](jam-j12.fr.md) | 108 | 108 | 108 | Durée et vélocité périodiques, changement de lettre, annulation et régressions Randomize |
| [J13](jam-j13.fr.md) | 24 | 24 | 24 | Maintien au clavier, réattaque, unisson sur deux pads, changement d’accord et arrêt |
| [J14](jam-j14.fr.md) | 39 | 38 | 38 | Cycles sur 15 et 16 pas simulés, cinq tours sur le séquenceur, synthé Play+ et allocation avec le menu ouvert |
| [J15](jam-j15.fr.md) | 116 | 102 | 105 | Renversements, notes communes, limites MIDI, réouverture de projet, mémoire et tests de Perform, du menu et des LFO du VAP |
| [J16](jam-j16.fr.md) | 74 | 70 | 70 | NEI, Not NEI, Fill, No Fill, lecture sans effacement, verrou seul, Chance, accords et cycles |
| [J17](jam-j17.fr.md) | 70 | 67 | 67 | Grid et Hits, vélocités et hauteurs, Note On et Note Off appariés, redémarrage, synthé interne Play+, boucles |
| [J18](jam-j18.fr.md) | 199 | 192 | 195 | Répartition, rotation, protections, refus en lecture et sur cible occupée, écriture, annulation et démarrage sans extension |

À chaque étape s’ajoutent les vérifications de construction, 7 essais intégrés sur Play+, 7 sur RT, 9 sur K66 et 12 essais d’interruptions MIDI sur Play+. La Play RT et la K66 partagent une image universelle qui contient deux exécutables.

## Espace restant et images testées

Octets libres dans le bloc ajouté au firmware. Les autres zones de code et la RAM ont leurs propres limites. Les deux dernières colonnes donnent les douze premiers caractères des empreintes SHA-256.

| | Play+ | RT | K66 | Play+ SHA-256 | Play SHA-256 |
|---|---:|---:|---:|---|---|
| J5 | 9204 | 7624 | 9920 | `421573d78cc6` | `d6613e33c0cd` |
| J6 | 9108 | 7544 | 9848 | `87d076cc7dd1` | `5067c0c5d3b3` |
| J7 | 8988 | 7424 | 9832 | `27ef198c4b69` | `07b15f981080` |
| J8 | 8924 | 7360 | 9832 | `1a7a1af64bc4` | `bf19f132a076` |
| J9 | 8916 | 7344 | 9808 | `e147ced8cb75` | `e0e9b493dcf0` |
| J10 | 8892 | 7320 | 9808 | `4a78974b740c` | `e4566eccbf20` |
| J11 | 8900 | 7320 | 9808 | `3d6c244f6915` | `7f4da4efd68c` |
| J12 | 8900 | 7320 | 9604 | `23884a4ee0c0` | `8a8bc09b48cd` |
| J13 | 8100 | 6560 | 9556 | `be2cbaa12372` | `8bde451156ae` |
| J14 | 8100 | 6560 | 9548 | `94ee2149505f` | `d760ddd78a77` |
| J15 | 8076 | 6528 | 9548 | `1a189810e7c0` | `f7ab3fe86b9d` |
| J16 | 8020 | 6488 | 9548 | `30212cf17740` | `cec4029afcc4` |
| J17 | 7940 | 6392 | 9532 | `fd0b31769c67` | `fd0d5d598bf5` |
| J18 | 7756 | 6200 | 9588 | `8d56ae667477` | `06f4bb0e796d` |

Après le démarrage de J10, l’espace mémoire réservé aux états FreePlay dispose encore de 51 392 octets sur Play+ et de 51 480 sur RT. Sur K66, l’allocateur accepte une demande supplémentaire de 4 096 octets. Cette dernière mesure donne une borne basse.

## Portée de la vérification

- **Projet sur carte virtuelle.** La première réouverture en J9 remettait le paramètre MIDI 11 à zéro. J10 corrige sa plage de lecture. Save Project, changement du mode en mémoire et Open Project restituent Strum et son accord sur les trois profils.
- **Panneau et MIDI.** Les tests actionnent les boutons et les encodeurs virtuels et observent les messages aux entrées des pilotes. Les rafales accélérées remplacent la sortie Jack par un enregistreur après la séquence normale. Une sonde K66 séparée a transmis les 831 octets des 277 messages au pilote émulé en servant les interruptions UART entre les rafales.
- **Corrections vérifiées.** La sélection de Perform distingue les pistes sur un même canal. Une note jouée pendant CC-Motion ne lit plus la table des échos. L’arpégiateur par pas laisse passer les fins de notes entrantes, même sur une hauteur commune.
- **Arpèges.** Le test alterne arpège, note ordinaire différente et nouvel arpège. Il couvre aussi un accord plaqué suivi du même accord arpégé, puis arpège, accord plaqué et arpège sur les mêmes notes. Les quatre attaques du dernier arpège apparaissent dans la trace MIDI dans les deux cas. Des pistes ou un clavier qui partagent canal et hauteur restent difficiles à distinguer.
- **Limites.** Le test de changement de tampon provoque la transition dans l’émulateur. Il ne couvre pas toutes les opérations de chargement depuis la carte. La charge soutenue du port physique, la latence, le rendu musical, le redémarrage avec projet et le processus de mise à jour restent à vérifier sur matériel. Aucune image expérimentale n’est distribuée.

## Rejouer J10

Utilise les [commandes de construction de J1](jam-j1.fr.md#contrôles-sur-firmware-émulé), sur la branche expérimentale à la révision J10. Chaque scénario utilise sa propre carte virtuelle.

```sh
set -e
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66; do
    image=cfw/build/jam-play/PolyendPlay_FreePlay.ppf
    if [ "$profile" = playplus-1.3.0 ]; then
        image=cfw/build/jam-playplus/PlayPlus_FreePlay.ppf
        python3 cfw/tests/midi_interrupt.py "$image"
    fi
    if [ "$profile" = play-1.6.0-k66 ]; then
        VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 cfw/tests/vdev_jam_uart.py "$image"
    fi
    for test in grooves jam scene_echo motion chord loop steps_memory jam_project; do
        VPLAY_PROFILE="$profile" VPLAY_DIR="$(mktemp -d)" python3 "cfw/tests/vdev_$test.py" "$image"
    done
done
```

## J11–J15

Les scénarios comptent des contrôles fonctionnels, parfois regroupés. En J11, le compteur à 50 % est une valeur simulée. En J14, les pistes 15/16 sollicitent les fonctions ARM directement. Un second scénario fait jouer cinq tours de deux pas au séquenceur avec le premier pas vide. En J15, le test sur carte virtuelle enregistre puis recharge Inv Down Strum. Les deux modes de Strum renversé sont aussi vérifiés sur le pilote synthé Play+. Le fonctionnement acoustique reste à vérifier sur la machine.

Le [défaut d’unisson signalé en amont](https://github.com/sloppyjoo/freeplay/issues/11) est reproduit sur Play+ à la révision J11. Après deux Note On identiques, le premier Note Off arrêtait tout. Sur les trois profils J15, la première extinction laisse quatre attaques pendant les 160 blocs suivants. La seconde arrête le jeu. Le test intercepte le pilote Jack avant la transmission physique.

| Lot | Scénarios supplémentaires sur chaque profil |
|---|---|
| J11 | `options`, `jam`, `loop`, `motion` |
| J12 | `random_loop`, `steps`, `grooves`, `thin` |
| J13 | `latch`, `jam` |
| J14 | `cycles`, `random_loop`, `jam` |
| J15 | `voicing`, `chord`, `latch`, `cycles`, `jam_project`, `steps_memory`, `options`, `jam`, `arp_unison` |

Pour rejouer les essais, utilise la révision du lot et remplace la liste après `for test in` dans le script J10 par les noms de la ligne correspondante. En J15, ajouter `jam_uart` sur K66 et `synth_lfo` sur Play+.

## J16–J18

Chaque version a fait l’objet d’une revue Fable high puis d’une seconde lecture des corrections. Le test J16 de verrou seul utilise les fonctions ARM de lecture et d’écriture de Chance. J17 intercepte les messages MIDI avant la sortie Jack et à l’entrée du pilote synthé Play+. J18 vérifie les quatre frappes et leurs fins, la protection du premier pas et du silence suivant, la copie dans une variation vide et le retour à l’original. Le test de démarrage retire le bloc ajouté dans l’émulateur et contrôle l’avertissement unique. Il ne simule ni la mise à jour physique ni le bouton Reset.

| Lot | Scénarios supplémentaires sur chaque profil |
|---|---|
| J16 | `gates`, `gate_lock`, `chance`, `chord`, `cycles` |
| J17 | `line`, `gates`, `cycles`, `loop` |
| J18 | `pulses`, `gates`, `gate_lock`, `line`, `cycles`, `loop`, `steps_memory`, `jam_project`, `safestart`, `steps`, `thin`, `grooves` |

Utilise la révision du lot avec les noms ci-dessus dans le script J10. En J18 ajoute `jam_uart` sur K66 et `synth_lfo` sur Play+. Restent à vérifier sur la machine les couleurs des pistes synthé, les décalages de jeu, les pics audio, les connexions réelles et la récupération.

## Vérifications après J18

Les deux firmwares reconstruits depuis une archive des sources de [J18](https://github.com/Malakof/freeplay/commit/d112a3b91a256642e048c37dd7d39f4eb8893437) sont identiques octet par octet aux fichiers testés. Aucun octet du firmware existant n’a changé hors des zones prévues. Les chiffres suivants sont **en plus** de ceux du tableau.

- **89 contrôles par profil.** Unisson de l’arpégiateur (2), écho avec saturation des voix et arrêt (21), mouvements de CC (56), séquences denses (10). Les 12 tests d’interruptions MIDI sur Play+ passent également sur la copie du kit. Après rotation, le premier pas masqué reste silencieux et les quatre attaques sont suivies de quatre fins de note.
- **Stabilité.** Une séquence de 64 gestes par profil (environ 15 secondes simulées), avec deux samples chargés, sans blocage détecté, faute, redémarrage ni dépassement de la liste d’affichage. Pour la reproduire, lance `vdev_stress.py` avec `--seed 18 --steps 64` sur chaque cible, dans des dossiers séparés. Place le fichier de symboles de la cible à côté du firmware sous le nom `link.map`. Une seule séquence ne couvre pas une longue session en studio.
- **Outils.** Dix tests réussis, dont la comparaison des octets de `slice.o` produits par les deux éditeurs de liens sur chaque profil. Le [correctif du test isolé](https://github.com/sloppyjoo/freeplay/issues/14) utilise un second fichier objet pour tester les références entre modules. Les tests natifs du détecteur de transitoires passent avec AddressSanitizer et UndefinedBehaviorSanitizer. Voir aussi le [signalement Randomize](https://github.com/sloppyjoo/freeplay/issues/12).

## Packs d’usine sur Play+

Chaque pack a été chargé séparément sur une carte virtuelle propre. **33 packs sur 33 et 4 504 WAV sur 4 504** après un seul déplacement de fichier. Dans **Stereo 90s Mom Pack**, déplace `Kick_14.wav` de la racine du pack vers son sous-dossier `Kick` s’il est encore à la racine et si la destination est libre. L’aperçu comptait 91 fichiers, mais la version officielle 1.3.0 et le fork en chargeaient 90. Après déplacement, J18 en charge 91. [Signalement et correctif proposé](https://github.com/sloppyjoo/freeplay/issues/13).

Le [test](../cfw/tests/vdev_factory_pack.py) compare le nombre de trames et de canaux de chaque WAV avec les entrées en mémoire et les copies du projet, en tenant compte des doublons. Il ne vérifie ni chaque valeur PCM ni le rendu sonore. Avec plus de 255 dossiers, le navigateur simulé s’arrête à 255 sur les deux firmwares. Les noms visibles peuvent dépendre de l’ordre des dossiers sur la carte.

[![Aperçu de Jungle Kit avant chargement](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/jungle-pack.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/jungle-pack.png)
