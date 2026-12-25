# J18 · Bilan avant tout essai sur machine

> Ces résultats et propositions concernent J18. [Correction MIDI, mesures et essais de J19](jam-j19.fr.md).

[English](jam-qualification.en.md) · [Guide](../README.fr.md) · [Essais antérieurs](jam-tests.fr.md) · [CPU](jam-performance.fr.md) · [Taille du code](jam-size.fr.md) · [Retour sur Play+](jam-j18-install.fr.md)

**Résultats en émulation uniquement.** Aucun gel observé sur les parcours ci-dessous. Un défaut de fin de note reste reproductible. Les échéances audio, les prises physiques, la carte réelle, la mise à jour et la récupération restent à vérifier. Ces résultats ne valent pas autorisation de flasher.

[Suivi de la coupure MIDI sur le fork](https://github.com/Malakof/freeplay/issues/1)

## Résultats par profil

| | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Vérification ARM intégrée | 7/7 | 7/7 | 9/9 |
| Espace restant dans le bloc ajouté (octets) | 7 756 | 6 200 | 9 588 |
| Pulses et Rotate | 18/18 | 18/18 | 18/18 |
| Page Firmware | 11/11 | 11/11 | 11/11 |
| Moteur MIDI, paires en une heure simulée | 31 003 | 31 003 | 31 003 |
| Transport, paires en trois lectures de 24 s | 4608 | 4632 | 4608 |
| 300 actions, durée émulée (ms) | 78970 | 78970 | 78970 |
| Liste graphique maximale sur 8 192 octets | 4824 | 4812 | 4796 |
| Écho après Stop, avance du premier Off | 11 blocs | 9 | 9 |

### Une note peut raccourcir un écho

À 120 BPM, joue un pas MIDI 48 de 480 ticks avec ARP Up à la double croche, durée 60 %, et une répétition d’écho à la double croche, une octave plus haut. Appuie sur Stop 165 ms après le début. Sans relancer, maintiens la note 36 à partir de 355 ms sur Play+ ou de 330 ms sur Play. La fin de la note initiale arrive alors pendant l’écho 48. Elle précède la libération prévue d’environ 32 ms sur le synthé de la Play+ et de 26 ms sur le Jack des Play. L’effet audible dépend du récepteur. Aucune note bloquée dans cet essai.

**Pour éviter ce cas**, attends la fin de la durée du pas initial avant de jouer l’octave inférieure sur cette destination, ou utilise un autre canal. La relance du séquenceur sur la même note a fonctionné. Supprimer systématiquement la prochaine fin de note risquerait de laisser une autre voix tenue. La [discussion avec l’amont](https://github.com/sloppyjoo/freeplay/issues/7#issuecomment-8073618975) décrit la piste de correction. Elle reste à tester.

## Ce que les essais mesurent

- **Moteur MIDI accéléré.** Le test appelle le code ARM pour 1 240 320 blocs de 128 trames à 44,1 kHz, soit 3 600,02 s. Les 1 938 cycles alternent 90, 120, 144 et 174 BPM, sept ordres d’arpège, deux ou huit répétitions, saturation des 32 événements, Note Off, vélocité nulle, CC74 et CC123. Il provoque aussi le retour à zéro du compteur 32 bits. Par profil, 15 502 paires sur le Jack, 15 501 sur USB et 11 628 messages CC. Les appels s’arrêtent à l’entrée des pilotes. Cette heure ne simule ni les interruptions de transport, ni une heure de son sur carte.
- **Lecture avec interruptions.** Huit pistes jouent des doubles croches sur Jack et USB avec des canaux communs. La Play+ remplace une piste USB par le synthé 1. Contrôle de l’ordre, des doublons, des fins de notes, de la boucle principale et de chaque arrêt à l’entrée des pilotes. Une frontière de pas explique les petits écarts de total. Les trois lectures de 24 s utilisent des notes courtes. Un second essai de trois fois 2 s vérifie aussi CC123 sur le synthé.
- **Notes longues.** ARP et Echo actifs sur chaque sortie, arrêts à 165, 285 et 530 ms, puis deux secondes de surveillance après chaque arrêt. Les voix générées sont libérées avant CC123. Un seul Off du pas initial est toléré à sa hauteur et à son échéance. Relances à 290 ms, effets conservés puis désactivés. Le jeu manuel après Stop fait l’objet du diagnostic séparé ci-dessus.
- **Façade.** Deux samples chargés, graine 1802, 300 gestes dont 14 pressions sur Play et 27 manipulations de potentiomètre avec pad maintenu. Surveillance de la boucle principale sur les tranches courtes, des défauts, redémarrages et listes graphiques. Seuil de 1 s sans progression observée. Le contrôle d’échec d’allocation existe sur Play+ et RT. [Défaut de surveillance corrigé](https://github.com/sloppyjoo/freeplay/issues/15).
- **Autres contrôles.** 12 tests d’interruption sur Play+, 10 tests des outils, deux régressions du moniteur, Beat avec AddressSanitizer et UndefinedBehaviorSanitizer. Sur Play+ virtuelle, les [33 packs et 4 504 WAV](jam-tests.fr.md#packs-dusine-sur-play) ont été rechargés séparément après déplacement de `Kick_14.wav` dans le sous-dossier `Kick` sur une copie de travail.

## Identifier les fichiers

Les deux sorties sont reproductibles depuis [les sources du firmware](https://github.com/Malakof/freeplay/commit/f1f97d3d6e17164773a110a05784b58ec4a06272) avec Apple Clang 17.0.0 (1700.6.4.2), Python 3.13.17 et Unicorn 2.1.4. Le correctif local et la compilation produisent les mêmes octets. Aucun octet modifié hors des zones attendues selon les rapports. La ligne de version peut tronquer le suffixe J18. Les empreintes identifient les fichiers de cette campagne.

| | SHA-256 |
|---|---|
| Play+ 1.3.0 | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |
| Play+ J18 | `7fab5b7065316323c1fd18ca109befa8e8a25d3f0264bcc572550107f3772a19` |
| Play 1.6.0 | `e32ce373f67de3cdec531756f2c627f53624b83e11f3f80d5a350ddfcf65a163` |
| Play J18 RT + K66 | `372a67ed393fe9a757c92411b8696537bc3acfaf8862fc93a2b11cfeeff5a077` |

## Rejouer les essais

Prépare [l’environnement et les deux fichiers officiels](DEVELOPING.md#setting-up). Garde les cartes de symboles à côté de chaque image et utilise un répertoire temporaire par profil et test. Les démarrages à froid peuvent durer plusieurs minutes.

```sh
set -e
. .venv/bin/activate
export CC=clang CFW_RELEASE=1
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out cfw/build/j18-plus
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out cfw/build/j18-play
plus=cfw/build/j18-plus/PlayPlus_FreePlay.ppf
play=cfw/build/j18-play/PolyendPlay_FreePlay.ppf
python3 cfw/tests/test_stress_watchdog.py
python3 cfw/tests/midi_interrupt.py "$plus"
work=$(mktemp -d)
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66
do
  image=$play
  if [ "$profile" = playplus-1.3.0 ]; then image=$plus; fi
  export VPLAY_PROFILE="$profile"
  for suite in midi_soak midi_live midi_stop pulses fwpage stress
  do
    export VPLAY_DIR="$work/$profile/$suite"
    mkdir -p "$VPLAY_DIR"
    case "$suite" in
      stress) python3 cfw/tests/vdev_stress.py "$image" --steps 300 --seed 1802 ;;
      midi_soak) SOAK_SECONDS=3600 python3 cfw/tests/vdev_midi_soak.py "$image" ;;
      *) python3 "cfw/tests/vdev_$suite.py" "$image" ;;
    esac
  done
done
```

Pour isoler le défaut connu, exécute la commande suivante avec un dossier neuf. Le code 1 accompagné de `EARLY RELEASE` indique la coupure anticipée. Le code 0 indique son absence à cet instant, 2 une trace non concluante et 3 une erreur du banc ou de l’émulateur.

```sh
VPLAY_PROFILE=playplus-1.3.0 VPLAY_DIR=$(mktemp -d) python3 cfw/tests/trace_midi_collision.py "$plus"
```

Pour préparer **uniquement le kit local de référence**, utilise `python3 cfw/tools/jam_kit.py cfw/build/j18-plus --version J18`. Le script refuse toute autre empreinte, y compris si un autre compilateur produit un fichier différent. Il crée `cfw/build/PlayPlus-J18` et son ZIP, sans remplacer un kit existant. `--name` permet de choisir un nom neuf. Garde ces fichiers sur ton ordinateur. Lis les [précautions de récupération](jam-j18-install.fr.md) avant toute décision.
