# FreePlay Jam · Play et Play+

[English](README.md) · [Captures d’écran](docs/screenshots.fr.md) · [Gestes](#choisir-un-geste) · [Guides](#guides) · [Feuille de route 1.0](docs/jam-roadmap.fr.md) · [Essais J19](docs/jam-j19.fr.md) · [CPU](docs/jam-j19.fr.md#cpu) · [Préparer la Play+](docs/jam-j19-install.fr.md) · [Licences](NOTICE.md) · [Jouer en concert et retrouver son motif](docs/jam-ergonomie-live.fr.md)

**[B2R · Essai en émulation](docs/jam-b2r.fr.md)** protège le filtre d’un pas verrouillé après une répétition. Une note ordinaire peut encore hériter du changement de filtre. Garde les effets Repeat désactivés sur les pistes qui exigent des valeurs précises à chaque note. Ne pas installer.

Pour préparer un morceau, choisis une piste de référence dans [Auto Fill](docs/jam-b01.fr.md), écoute une autre ligne avec [Vary](docs/jam-b02.fr.md) et reviens à 0 % pour comparer. Après **Back**, **Save** peut encore inscrire Vary. [Retrouver son motif](docs/jam-b2l.fr.md#retrouver-son-motif-après-vary) explique les confirmations **Session saved** et **Session recalled**.

**Anciennes versions de travail.** Sur [A01](docs/jam-a01.fr.md), B01 et B02, une action aléatoire sur un [P-Lock](docs/jam-campagne.fr.md#verrous) peut relancer une note. B2L p3 peut laisser une valeur de filtre erronée. Ces versions restent des références d’essai.

**[Sets d’usine et anciens projets](docs/jam-j44.fr.md).** Un réglage absent garde le comportement d’origine. Si **Settings unsaved** apparaît, arrête la lecture et choisis **Save Project As** avec un nom inédit. Garde une copie des originaux. Les créations qui utilisent les fonctions de Jam peuvent nécessiter ce firmware.

**En développement.** Prépare une transition avec [Pulses On Fill](docs/jam-j20.fr.md), inverse les accents et le mouvement mélodique avec [Hits Mirror](docs/jam-j21.fr.md) ou ajoute des frappes qui [suivent la mélodie d’origine](docs/jam-j22.fr.md). Essaie le [LFO unipolaire](docs/jam-j23.fr.md) sur le filtre ou change la [palette des LED Jam](docs/jam-j24.fr.md). Le [tableau de suivi](docs/jam-campagne.fr.md) distingue les essais effectués et les contrôles à faire sur machine. Avec [Fixed Sample](docs/jam-j26.fr.md), remplace la caisse claire en gardant les coups de clap. [LFO TRG](docs/jam-j27.fr.md) relance le filtre du kick sans décaler la basse.

**Prototypes du Slicer.** Sur Play et Play+, [mélange les tranches entre les frappes](docs/jam-j25.fr.md), [écoute une tranche avant Play](docs/jam-j31.fr.md) si le sample tient entièrement en RAM ou [annule une coupe](docs/jam-j32.fr.md). Sur Play+, [saute les résultats identiques de Beat](docs/jam-j33.fr.md). Ces fonctions sont absentes de la bêta J19 et du kit J24M.

**[J19 bêta 1](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) est disponible en code source uniquement.** Pour compiler la bêta publique, pars de la balise `jam-j19-beta.1` et suis [les instructions de cette version](https://github.com/Malakof/freeplay/blob/jam-j19-beta.1/docs/jam-j19.fr.md#reproduire-les-essais) avec le firmware officiel de ta machine. Le clone Git conserve les correctifs FreePlay 1.0.2 dans `patches/` pour l’ancien installateur. Les archives de sources de la bêta les excluent. Aucune image de firmware n’est distribuée.

Une seule frappe de grosse caisse suffit pour essayer **Pulses**. Sur une piste de 16 pas, saisis la frappe au premier pas. Active **Menu → Jam → Pulse Tools**, reviens à la grille et sélectionne la piste avec le pad tout à droite. Maintiens **Shift** et tourne **Track Length** de trois crans à droite. Les frappes tombent sur 1, 5, 9 et 13. Un cran de **Filter** à droite les déplace sur 2, 6, 10 et 14. Tourne **Move** à gauche pour annuler.

<p>
<a href="screens/jam/nei.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/nei.png" width="33%" align="top" alt="Décision sur la piste précédente" title="Sur le pas 1 de MIDI 2, NEI attend que la dernière décision de jeu sur MIDI 1 soit positive. Décale la réponse pour entendre le dialogue entre les pistes."></a><a
 href="screens/jam/line.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/line.png" width="33%" align="top" alt="Velocity and pitch cycles" title="Sur MIDI 1, Push 3 fait varier les accents et Rise 5 la hauteur. Avec Advance sur Grid, les silences comptent aussi dans ces deux cycles."></a><a
 href="screens/jam/pulses.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@f2da5dee9b941d3d8d77d4bb54c6a20348b211a2/screens/jam/pulses.png" width="33%" align="top" alt="Four hits in preview" title="Pulses 4 annonce quatre frappes sur MIDI 1, routée vers le canal 1 du Jack. Sur la piste entière, règle leur nombre avec Shift + Track Length."></a>
</p>

## Avant un essai

Sur Play+ et RT, [Audio CPU](docs/jam-j19.fr.md#cpu) peut afficher une valeur erronée dans J19. Sur K66, la moyenne peut masquer les pics. Un [nouveau compteur](docs/jam-audio-cpu.fr.md) est en développement.

**J19 est un firmware expérimental testé en émulation.** La mise à jour, la récupération et les délais audio sur la machine restent à vérifier. Sauvegarde la carte complète et tes projets. Garde une carte de secours séparée avec le seul fichier officiel dans `/Firmware`. Une perte de données ou une machine inutilisable restent possibles. J19 protège les échos et les notes transposées de l’arpégiateur après Stop. Consulte les [limites de la correction MIDI](docs/jam-j19.fr.md#midi).

| Machine | Version officielle nécessaire | Fichier produit sur ton ordinateur |
|---|---|---|
| Play+ | 1.3.0 | `PlayPlus_FreePlay.ppf` |
| Play RT et Play K66 | 1.6.0 | `PolyendPlay_FreePlay.ppf` commun aux deux Play |

Consulte le [protocole Play+](docs/jam-j19-install.fr.md) et les [résultats des packs d’usine](docs/jam-tests.fr.md#packs-dusine-sur-play).

## Choisir un geste

- **Générer une ligne** avec [Scale Walk](docs/jam-j5.fr.md), puis l’alléger avec [Thin Out](docs/jam-j3.fr.md).
- **Jouer en MIDI** avec le [maintien d’arpège](docs/jam-j13.fr.md), [l’écho momentané](docs/jam-j7.fr.md) et [la boucle inversée](docs/jam-j10.fr.md).
- **Faire évoluer le motif** avec les [cycles](docs/jam-j14.fr.md), les [conditions de voisinage](docs/jam-j16.fr.md) ou [Groove et Phrase](docs/jam-j17.fr.md).
- **Sur Play+**, [découper automatiquement un sample](docs/beat-slicer.fr.md) ou [moduler un synthé depuis son patch](docs/jam-j11.fr.md).

## Guides

| Lot | English | Français |
|---|---|---|
| B2R | [Repeat and filter locks](docs/jam-b2r.en.md) | [Répétitions et filtre](docs/jam-b2r.fr.md) |
| B2L | [P-Lock and Chance](docs/jam-b2l.en.md) | [P-Lock et Chance](docs/jam-b2l.fr.md) |
| B02 | [Vary one track](docs/jam-b02.en.md) | [Varier une piste](docs/jam-b02.fr.md) |
| B01 | [Auto Fill every fourth pass](docs/jam-b01.en.md) | [Une relance tous les quatre tours](docs/jam-b01.fr.md) |
| A01 | [Jam controls, note releases and project recovery](docs/jam-a01.en.md) | [Commandes Jam, fins de notes et récupération des projets](docs/jam-a01.fr.md) |
| J44a | [Older projects and Settings unsaved](docs/jam-j44.en.md) | [Anciens projets et message Settings unsaved](docs/jam-j44.fr.md) |
| J42a | [Step ARP overlap and Slicer messages](docs/jam-j42.en.md) | [Chevauchement de Step ARP et messages du Slicer](docs/jam-j42.fr.md) |
| J33 | [Compare Beat layouts on Play+](docs/jam-j33.en.md) | [Comparer les découpes de Beat sur Play+](docs/jam-j33.fr.md) |
| J32 | [Undo the last cut edit](docs/jam-j32.en.md) | [Annuler la dernière modification des coupes](docs/jam-j32.fr.md) |
| J31 | [Audition a slice before Play](docs/jam-j31.en.md) | [Écouter une tranche avant Play](docs/jam-j31.fr.md) |
| J25 | [Shuffle assigned slices](docs/jam-j25.en.md) | [Mélanger les tranches avec Shuffle](docs/jam-j25.fr.md) |
| J26 | [Fixed Sample](docs/jam-j26.en.md) | [Changer le sample commun](docs/jam-j26.fr.md) |
| J27 | [LFO retrigger per track](docs/jam-j27.en.md) | [Relancer le LFO à chaque frappe](docs/jam-j27.fr.md) |
| J24 | [Jam LED palettes](docs/jam-j24.en.md) | [Palettes des LED Jam](docs/jam-j24.fr.md) |
| J23 | [Unipolar LFO and signed routes](docs/jam-j23.en.md) | [LFO unipolaire et profondeurs signées](docs/jam-j23.fr.md) |
| Audio CPU | [Peak, overruns and lost echoes](docs/jam-audio-cpu.en.md) | [Pic, dépassements et pertes d’écho](docs/jam-audio-cpu.fr.md) |
| J22 | [Pulses Follow and Repeat confirmation](docs/jam-j22.en.md) | [Pulses Follow et confirmation avec Repeat](docs/jam-j22.fr.md) |
| J21 | [Hits Mirror during Fill](docs/jam-j21.en.md) | [Hits Mirror pendant le Fill](docs/jam-j21.fr.md) |
| J20 | [Pulses On Fill](docs/jam-j20.en.md) | [Pulses On Fill](docs/jam-j20.fr.md) |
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

[Guide FreePlay d’origine en anglais](README.md#upstream-freeplay-guide) · [Historique des essais](docs/jam-tests.fr.md) · [Dix prochaines étapes](docs/jam-roadmap.fr.md#dix-prochaines-étapes) · [Premiers prototypes](docs/jam-refinements.fr.md) · [Signaler un problème](https://github.com/Malakof/freeplay/issues)

Ce projet indépendant prolonge [FreePlay de sloppyjoo](https://github.com/sloppyjoo/freeplay) et adapte plusieurs idées et fonctions de [play-envyu](https://github.com/envyuu/play-envyu). Le code FreePlay est sous [licence MIT](LICENSE). Les données de préréglages MIDI Guide restent sous CC BY-SA 4.0. Consulte les [crédits et licences par composant](NOTICE.md). Polyend, Play et Play+ sont des marques de Polyend.
