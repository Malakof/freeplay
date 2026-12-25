# J19 · Stop MIDI, processeur et place disponible

[English](jam-j19.en.md) · [Guide](../README.fr.md) · [Préparer la Play+](jam-j19-install.fr.md) · [Mesures J18](jam-qualification.fr.md)

**[Bêta 1](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) · Sources uniquement.** J19 garde les gestes, les 17 lignes du menu Jam et le format des projets de J18. Les essais portent sur trois machines virtuelles. Le chargeur, la récupération, la carte physique, les délais audio et le résultat audible restent à vérifier sur l’instrument.

## MIDI

Quand Stop interrompt un pas long, le séquenceur peut encore envoyer sa fin de note à l’échéance initiale. Si tu joues une octave plus bas entre-temps, cette fin peut couper une répétition ou une note transposée de l’arpégiateur. [Signalement et trace J18](https://github.com/Malakof/freeplay/issues/1).

Pour reproduire, règle le tempo à 120 BPM. Au premier pas de la première piste MIDI, place la note 48 à vélocité 95 pour 480 ticks. Active ARP Up à la double croche, durée 60 %. Appuie sur Stop à 165 ms. Sans relancer la lecture, maintiens la note 36 sur le clavier isométrique pendant 1 050 ms, en commençant à 355 ms depuis Play sur Play+ et à 330 ms sur Play. Essaie une répétition à +12 après une double croche, puis ARP sur deux octaves sans écho.

| Destination | Écho, début → fin | ARP transposé, début → fin | Ancienne fin en entrée | Sortie J19 |
|---|---:|---:|---:|---|
| Play+, synthé 1 | 400 → 421 | 399 → 425 | 410 | deux fins à 421 ou 425 |
| Play RT, Jack 1 | 391 → 412 | 390 → 416 | 403 | deux fins à 412 ou 416 |
| Play K66, Jack 1 | 391 → 412 | 390 → 416 | 403 | deux fins à 412 ou 416 |

Les nombres sont des blocs de 128 trames à 44,1 kHz. J19 reporte la fin tardive à la première fin d’écho déjà actif de même sortie, canal et hauteur. En l’absence d’écho actif, la note transposée en cours peut aussi la prendre en charge. La fin du pad, la fin de la note d’arpège ou un nouveau Stop libèrent les messages attachés à la voix concernée. Les répétitions en attente ne comptent pas. Le test exige toutes les fins attendues, y compris les unissons. Les fins reportées prennent une vélocité de zéro. Un synthé sensible à la vélocité de relâchement peut réagir différemment.

**Limites.** La mémoire conserve quatre groupes de huit notes d’ARP interrompues pendant 2 757 blocs, soit environ huit secondes. Le plus ancien groupe cède sa place si nécessaire. Une nouvelle attaque à la hauteur initiale annule la correspondance. Au-delà des limites, avec Echo seul au moment du Stop ou sans correspondance, la fin suit son chemin normal. Deux attaques identiques sur le même canal peuvent rester ambiguës. Pour les isoler, utilise des canaux distincts ou attends la fin du pas précédent.

L’inscription de la paire d’écho revérifie les deux places sous masque d’interruption. Si l’une vient d’être prise, toute la nouvelle paire est abandonnée. Les appels aux pilotes restent hors de cette section. Les 32 places d’événements sont conservées. L’état MIDI occupe 496 des 512 octets réservés sur K66, soit 52 octets de plus que J18.

## CPU

[La sonde](../cfw/tests/vdev_jam_cost.py) compte les passages dans le rappel d’instruction de Unicorn sur le code ARM. Chaque case va de J18 à J19. Les nombres décrivent le travail de ces chemins isolés. Ils ne donnent ni la charge globale de la Play+, ni le nombre de cycles matériels.

| Chemin | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Mise à jour LFO sans affectation | 4845 → 2765 | 5026 → 2945 | 5017 → 2936 |
| Mixage USB, indicateurs ouverts | 33872 → 26707 | 27257 → 21630 | 5197 → 4687 |
| Mixage USB, indicateurs fermés | 2984 → 2986 | 2987 → 2991 | 2987 → 2989 |
| Bloc MIDI après la première note | 484 → 365 | 506 → 386 | 495 → 375 |
| 32 événements en attente | 580 → 461 | 602 → 482 | 591 → 471 |
| Première série de répétitions | 638 → 545 | 662 → 574 | 651 → 563 |
| Attaque avec huit répétitions | 1982 → 2109 | 2054 → 2150 | 2010 → 2106 |
| CC123 avec deux notes actives | 564 → 604 | 572 → 621 | 561 → 610 |

Sur Play+, les trois baisses les plus utiles sont de 43 % pour la recherche LFO sans affectation, 21 % pour les indicateurs USB actifs et 25 % pour le bloc MIDI après la première note. La publication des événements et l’arrêt coûtent davantage. Le contrôle de chaque paire d’écho masque les interruptions pendant 50 passages dans cette mesure. Aucun envoi au pilote dans cette fenêtre. Les comparaisons J18/J19 couvrent 1 792 combinaisons LFO et 1 536 blocs USB par profil, avec contrôle du mixage, de l’état et du tampon d’enregistrement.

**J19 · Sur Play+ et Play RT, ne te fie pas à Audio CPU.** En émulation, le compteur du moteur additionne les horodatages de début des blocs. Le bandeau peut afficher `CPU --` ou un pourcentage trompeur. Sur K66, la moyenne masque les pics. À 10 000 ms, un bloc simulé de 1 ms ajoute 10 000 000 au cumul sur les deux M7 et 1 000 sur K66. Le test de J11 injectait les compteurs directement. Il vérifiait le calcul du pourcentage sans tester la production de ces valeurs. Ces essais ne mesurent aucune durée physique.

## Place disponible

Le menu Jam utilise une table constante. Les fichiers d’affichage de la Play utilisent la même option de compilation sans pointeur de trame que sur Play+. La compression des polices passe à une fenêtre de 1 Kio. Avant toute écriture de l’image, le décodeur ARM lié doit restituer les cinq polices et Inter à l’octet près, même avec `--no-verify`. Deux essais négatifs par profil couvrent une distance trop longue et une police Inter tronquée.

| Octets | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Gain des [trois optimisations isolées sur J18](jam-size.fr.md) | 614 | 2515 | 2515 |
| Gain net après correctif MIDI, optimisations CPU et placement | −306 | +1571 | +1568 |
| Bloc ajouté libre, J18 → J19 | 7756 → 6836 | 6200 → 5864 | 9588 → 10476 |
| Zone de code principale libre | 3599 | 2912 | dans le bloc ajouté |
| Auto Name libre | 261 | 3199 | 1421 |
| Logos libres | 1331 | 5514 | 1805 |
| Polices libres, somme des espaces | 151966 | 132885 | 85354 |

Le gain net inclut l’alignement dans les zones de flash. Une section doit tenir d’un seul tenant. Les espaces ne sont donc pas interchangeables. Sur Play+, la version complète occupe 306 octets de plus. Le budget de l’état MIDI en RAM est distinct.

## Mémoire

Les deux compilations de la bêta reproduisent les empreintes ci-dessous. Avec Apple Clang 17 en configuration release, les 146 fichiers objets recompilés avec `-fstack-usage` restent identiques. Les valeurs de pile concernent une fonction à la fois. Les appels imbriqués et interruptions s’y ajoutent.

| Octets | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| État Jam dans sa réserve | 4 072 / 4 120 | 4 072 / 4 120 | 4 072 / 4 120 |
| Plus grand espace continu des polices | 92 232 | 92 232 | 68 740 |
| Pile de `cfw_mod_tick` | 2 696 | 2 704 | 2 704 |
| Pile de `cfw_mfx_msg` | 120 | 128 | 128 |
| Pile de `cfw_mod_block` | 88 | 96 | 96 |
| Pile de `cfw_jam_audio` | 56 | 56 | 56 |

La structure de modulation de 9 504 octets inclut la réserve Jam. Sur K66, il reste 16 octets dans la zone MIDI FX et 28 dans la zone USB. Les trois profils ne gardent que deux octets dans la zone de code réservée à la réverbération. Ces marges sont indépendantes. La profondeur maximale de pile et les pics de charge audio restent à mesurer sur les cartes.

## Essais

| | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| ARM | 7/7 | 7/7 | 9/9 |
| Paires en une heure simulée | 31 003 | 31 003 | 31 003 |
| Paires en 3 × 24 s | 4608 | 4632 | 4608 |
| 300 gestes, durée en ms | 78970 | 78970 | 78970 |
| Liste graphique maximale sur 8192 octets | 4824 | 4852 | 4796 |
| Echo | 17/17 | 17/17 | 17/17 |
| Perform Echo | 21/21 | 21/21 | 21/21 |
| Motion | 56/56 | 56/56 | 56/56 |
| Pulses | 18/18 | 18/18 | 18/18 |
| Firmware | 11/11 | 11/11 | 11/11 |
| USB Audio | 38/38 | 38/38 | 35/35 |
| Démarrage sans extension | 2/2 | 2/2 | 2/2 |

- **Endurance MIDI.** Par profil, 1 938 cycles et 1 240 320 blocs, soit 3 600,02 s. Les sept ordres d’ARP, les tempos 90, 120, 144 et 174, la file pleine, la vélocité zéro, CC74, CC123 et le débordement de l’horloge 32 bits sont exercés. Le moteur produit 15 502 paires sur Jack, 15 501 sur USB et 11 628 CC. Les appels s’arrêtent à l’entrée des pilotes.
- **Transport et façade.** Les trois lectures de 24 s font jouer huit pistes avec interruptions, Jack et USB sur des numéros de canaux communs et un synthé sur Play+. Un pas à la frontière d’arrêt peut modifier le total. Les essais séparés interrompent les notes longues à 165, 285 et 530 ms et surveillent les deux secondes suivantes. La façade utilise deux samples et la graine 1802. Aucun gel ni redémarrage observé. La sauvegarde et la réouverture d’un pas sont vérifiées sur carte virtuelle.
- **Non-régression.** Les deux traces d’octave échouent sur J18 puis passent sur J19. Sur K66, le pilote UART4 émulé évacue 48 fins de note, soit 144 octets à échéance ou 147 avec un deuxième CC123. Sur Play+, les 15 tests d’interruption couvrent notamment une place prise entre recherche et écriture. Les quatre contrôles LFO du synthé passent. Les dix tests d’outillage, les deux tests de surveillance et les essais natifs de Beat avec AddressSanitizer et UndefinedBehaviorSanitizer passent.
- **Packs Play+.** 33 packs et 4 504 WAV chargés un pack à la fois sur carte virtuelle, avec le [rangement du fichier Kick_14.wav](jam-tests.fr.md#packs-dusine-sur-play) sur copie de travail. Cette vérification exclut la lecture audio continue et les performances d’une carte physique.
- **Revue Fable high.** Relecture statique du moteur et des changements de compilation. La seconde octave de l’ARP de canal et la concurrence sur les places d’écho ont fait l’objet de tests supplémentaires. Aucune correction bloquante signalée sur la version finale. Deux répétitions superposées de même hauteur peuvent encore être interprétées différemment selon le récepteur. Un [cas distinct de Step ARP pendant la lecture](https://github.com/Malakof/freeplay/issues/2) peut raccourcir une note transposée quand deux accords se chevauchent. Pour l’éviter, raccourcis le premier accord ou sépare les canaux.

## Reproduire les essais

[Sources du firmware](https://github.com/Malakof/freeplay/commit/696d8cd23979957e7d3e17d7a6e7082b322306eb) · [Environnement de compilation](DEVELOPING.md). Apple Clang 17.0.0 (1700.6.4.2), Python 3.13.17 et Unicorn 2.1.4. La reconstruction depuis les sources et l’application des correctifs produits localement ont chacune redonné les deux fichiers à l’octet près. Aucune modification hors zones prévues. La version affichée peut être tronquée.

| | SHA-256 |
|---|---|
| Play+ 1.3.0 | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |
| Play+ J19 | `63a9a0e1d68320b3488eb12a612572053cb7fb921e184b5e15bf7f0db9ed5f94` |
| Play 1.6.0 | `e32ce373f67de3cdec531756f2c627f53624b83e11f3f80d5a350ddfcf65a163` |
| Play J19 RT + K66 | `ca34784b56cf98a1836ea4555f5f3c35d02bc5742dce4da324245fba01c1fa03` |

Depuis la racine du dépôt, active l’environnement Python et conserve les fichiers de symboles à côté de chaque image. La commande de comparaison audio facultative attend aussi deux répertoires de compilation de J18. Utilise des cartes virtuelles neuves pour chaque suite.

```sh
set -eu
export CC=clang CFW_RELEASE=1
plus=cfw/build/j19-plus
play=cfw/build/j19-play
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out "$plus"
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out "$play"
python3 cfw/tests/test_tools.py
python3 cfw/tests/test_stress_watchdog.py
python3 cfw/tests/check_jam_fonts.py "$plus" "$play"
python3 cfw/tests/midi_interrupt.py "$plus/PlayPlus_FreePlay.ppf"
work=$(mktemp -d)
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66
do
  image="$play/PolyendPlay_FreePlay.ppf"
  if [ "$profile" = playplus-1.3.0 ]; then image="$plus/PlayPlus_FreePlay.ppf"; fi
  export VPLAY_PROFILE="$profile"
  for suite in midi_overlap echo octave midi_soak midi_live midi_stop jam_cost \
               arp_unison echo_styles scene_echo motion steps_dense pulses fwpage \
               usbaudio safestart jam_project stress
  do
    export VPLAY_DIR="$work/$profile/$suite"
    mkdir -p "$VPLAY_DIR"
    case "$suite" in
      echo) ARP_OCTAVE=0 python3 cfw/tests/trace_midi_collision.py "$image" ;;
      octave) ARP_OCTAVE=1 python3 cfw/tests/trace_midi_collision.py "$image" ;;
      midi_soak) SOAK_SECONDS=3600 python3 cfw/tests/vdev_midi_soak.py "$image" ;;
      stress) python3 cfw/tests/vdev_stress.py "$image" --steps 300 --seed 1802 ;;
      *) python3 "cfw/tests/vdev_$suite.py" "$image" ;;
    esac
  done
  case "$profile" in
    playplus-1.3.0) VPLAY_DIR=$(mktemp -d) python3 cfw/tests/vdev_synth_lfo.py "$image" ;;
    play-1.6.0-k66) VPLAY_DIR=$(mktemp -d) python3 cfw/tests/test_j19_midi_uart.py "$image" ;;
  esac
done
```

J18 → J19

```sh
python3 cfw/tests/compare_jam_audio.py cfw/build/j18-plus cfw/build/j18-play cfw/build/j19-plus cfw/build/j19-play
```

Pour le kit local, lance `python3 cfw/tools/jam_kit.py cfw/build/j19-plus`. Le script vérifie les empreintes des deux images et le rapport, puis refuse tout remplacement. Le dossier `cfw/build/PlayPlus-J19` et son ZIP sont privés. Ne décompresse jamais l’archive sur la carte. Lis les [précautions d’essai et de retour](jam-j19-install.fr.md).
