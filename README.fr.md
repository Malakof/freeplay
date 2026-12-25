# FreePlay Jam · J19

[English](README.md) · [Essais et limites](docs/jam-j19.fr.md) · [Charge du processeur](docs/jam-j19.fr.md#cpu) · [Préparer la Play+](docs/jam-j19-install.fr.md) · [Licences](NOTICE.md)

Une seule frappe de grosse caisse suffit pour essayer **Pulses**. Sur une piste de 16 pas, saisis la frappe au premier pas. Active **Menu → Jam → Pulse Tools**, reviens à la grille et sélectionne la piste avec le pad tout à droite. Maintiens **Shift** et tourne **Track Length** de trois crans à droite. Les frappes tombent sur 1, 5, 9 et 13. Un cran de **Filter** à droite les déplace sur 2, 6, 10 et 14. Tourne **Move** à gauche pour annuler.

| Piste voisine | Phrase | Pulses |
|---|---|---|
| [![Décision sur la piste précédente](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/nei.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/nei.png) | [![Velocity and pitch cycles](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/line.png) | [![Four hits in preview](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/pulses.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d112a3b91a256642e048c37dd7d39f4eb8893437/screens/jam/pulses.png) |

## Avant un essai

**J19 est un firmware expérimental testé en émulation.** La mise à jour, la récupération et les délais audio sur la machine restent à vérifier. Sauvegarde la carte complète et tes projets. Garde une carte de secours séparée avec le seul fichier officiel dans `/Firmware`. Une perte de données ou une machine inutilisable restent possibles. J19 protège les échos et les notes transposées de l’arpégiateur après Stop. Consulte les [limites de la correction MIDI](docs/jam-j19.fr.md#midi).

| Machine | Version officielle nécessaire | Fichier produit sur ton ordinateur |
|---|---|---|
| Play+ | 1.3.0 | `PlayPlus_FreePlay.ppf` |
| Play RT et Play K66 | 1.6.0 | `PolyendPlay_FreePlay.ppf` commun aux deux Play |

Le dépôt contient les sources de J19. L’installateur web et les correctifs du dossier `patches/` produisent encore FreePlay 1.0.2 d’origine. Pour J19, consulte les [commandes de construction](docs/jam-j19.fr.md#reproduire-les-essais), le [protocole Play+](docs/jam-j19-install.fr.md) et les [résultats des packs d’usine](docs/jam-tests.fr.md#packs-dusine-sur-play).

## Choisir un geste

- **Générer une ligne** avec [Scale Walk](docs/jam-j5.fr.md), puis l’alléger avec [Thin Out](docs/jam-j3.fr.md).
- **Jouer en MIDI** avec le [maintien d’arpège](docs/jam-j13.fr.md), [l’écho momentané](docs/jam-j7.fr.md) et [la boucle inversée](docs/jam-j10.fr.md).
- **Faire évoluer le motif** avec les [cycles](docs/jam-j14.fr.md), les [conditions de voisinage](docs/jam-j16.fr.md) ou [Groove et Phrase](docs/jam-j17.fr.md).
- **Sur Play+**, [découper automatiquement un sample](docs/beat-slicer.fr.md) ou [moduler un synthé depuis son patch](docs/jam-j11.fr.md).

## Guides

| Lot | English | Français |
|---|---|---|
| J19 | [Stop, CPU, space and stress tests](docs/jam-j19.en.md) | [Stop, CPU, place et tests de charge](docs/jam-j19.fr.md) |
| J18 | [Long MIDI tests and limits](docs/jam-qualification.en.md) | [Endurance MIDI et limites](docs/jam-qualification.fr.md) |
| Flash | [Space by board](docs/jam-size.en.md) | [Place par carte](docs/jam-size.fr.md) |
| CPU | [Performance and options](docs/jam-performance.en.md) | [Mesures et optimisations](docs/jam-performance.fr.md) |
| Beat | [Automatic slicing on Play+](docs/beat-slicer.md) | [Découpe automatique sur Play+](docs/beat-slicer.fr.md) |
| Play+ | [Remaining envyu features and their value](docs/jam-j18-envyu.en.md) | [Intérêt des fonctions manquantes d’envyu](docs/jam-j18-envyu.fr.md) |
| Play+ | [Test image and recovery](docs/jam-j19-install.en.md) | [Essai et retour au firmware officiel](docs/jam-j19-install.fr.md) |
| J18 | [Live Pulses and Rotate](docs/jam-j18.en.md) | [Pulses et Rotate en direct](docs/jam-j18.fr.md) |
| J17 | [Groove and Phrase](docs/jam-j17.en.md) | [Groove et Phrase](docs/jam-j17.fr.md) |
| J16 | [Neighbour conditions and Fill](docs/jam-j16.en.md) | [Piste voisine et Fill](docs/jam-j16.fr.md) |
| J15 | [Chord inversions and Strum](docs/jam-j15.en.md) | [Renversements et Strum](docs/jam-j15.fr.md) |
| J14 | [Four cycles per track](docs/jam-j14.en.md) | [Quatre cycles par piste](docs/jam-j14.fr.md) |
| J13 | [ARP Latch](docs/jam-j13.en.md) | [Maintien d’arpège](docs/jam-j13.fr.md) |
| J12 | [Loop Gate and Loop Velocity](docs/jam-j12.en.md) | [Durée et vélocité en boucle](docs/jam-j12.fr.md) |
| J11 | [Jam options, audio load and synth LFOs](docs/jam-j11.en.md) | [Menu Jam, charge audio et LFO des synthés](docs/jam-j11.fr.md) |
| J10 | [MIDI Loop and reverse](docs/jam-j10.en.md) | [Boucle MIDI et lecture inversée](docs/jam-j10.fr.md) |
| J9 | [Strum and per-step arpeggios](docs/jam-j9.en.md) | [Strum et arpèges par pas](docs/jam-j9.fr.md) |
| J8 | [CC Motion on Reverb pads](docs/jam-j8.en.md) | [CC-Motion sur les pads Reverb](docs/jam-j8.fr.md) |
| J7 | [Momentary MIDI echo](docs/jam-j7.en.md) | [Écho MIDI momentané](docs/jam-j7.fr.md) |
| J6 | [Perform track selection and mute lights](docs/jam-j6.en.md) | [Sélection des pistes et témoins de Perform](docs/jam-j6.fr.md) |
| J5 | [Beat Accent, Loose Timing and Scale Walk](docs/jam-j5.en.md) | [Beat Accent, Loose Timing et Scale Walk](docs/jam-j5.fr.md) |
| J4 | [Swap Steps, Scatter Steps and In Scale+](docs/jam-j4.en.md) | [Swap Steps, Scatter Steps et In Scale+](docs/jam-j4.fr.md) |
| J3 | [Echo and Thin Out](docs/jam-j3.en.md) | [Echo et Thin Out](docs/jam-j3.fr.md) |
| J2 | [Scale, note length and arpeggios](docs/jam-j2.en.md) | [Gamme, durée et arpèges](docs/jam-j2.fr.md) |
| J1 | [Call & Response and MIDI fixes](docs/jam-j1.en.md) | [Call & Response et correctifs MIDI](docs/jam-j1.fr.md) |
| MIDI | [Original ranking and trade-offs](docs/jam-playplus.en.md) | [Classement initial pour le jam](docs/jam-playplus.fr.md) |

## Pour aller plus loin

[Guide FreePlay d’origine en anglais](README.md#upstream-freeplay-guide) · [Historique des essais](docs/jam-tests.fr.md) · [Idées Torso T‑1 et Elektron](docs/jam-roadmap.fr.md) · [Petites améliorations proposées](docs/jam-refinements.fr.md) · [Signaler un problème](https://github.com/Malakof/freeplay/issues)

Ce projet indépendant prolonge [FreePlay de sloppyjoo](https://github.com/sloppyjoo/freeplay) et adapte plusieurs idées et fonctions de [play-envyu](https://github.com/envyuu/play-envyu). Le code FreePlay est sous [licence MIT](LICENSE). Les données de préréglages MIDI Guide restent sous CC BY-SA 4.0. Consulte les [crédits et licences par composant](NOTICE.md). Polyend, Play et Play+ sont des marques de Polyend.
