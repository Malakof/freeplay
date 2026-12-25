# Essais de J5 à J10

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
