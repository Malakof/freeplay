# FreePlay Jam · Feuille de route après J19

[English](jam-roadmap.en.md) · [Guide du fork](../README.fr.md) · [Vérifications sur machine](TESTING.md) · [Prototypes](jam-refinements.fr.md) · [Comparaison avec envyu](jam-j18-envyu.fr.md)

**Priorité au jeu en direct sur Play+ et au MIDI.** La bêta J19 traite les fins de notes après Stop et réduit le travail de certaines routines audio et MIDI. J20 à J24 sont en développement. Le [tableau de suivi](jam-campagne.fr.md) détaille les essais pour chaque lot. Les prototypes couvrent J25 à J27 et J31 à J33. La validation sur machine reste à faire.

## Ordre conseillé

Commencer par les gestes réversibles de J20 à J25. Passer ensuite au changement de son et à la modulation de J26 à J30. Traiter les limites du sampler avant le moteur granulaire. Mesurer les pics audio et le débit MIDI en parallèle dès J19.

| Lot | Fonction et usage | Difficulté estimée | Essai décisif |
|---|---|---|---|
| [J20](jam-j20.fr.md) | **Pulses On Fill**. Préparer cinq frappes sur 16 pas pendant que le kick d’origine joue. Maintenir Shift et toucher Chance pour entendre la variation. | Faible | Au relâchement, retrouver le rythme au pas suivant sans redémarrage. Vérifier les conditions No Fill, les notes longues, Echo et Strum. |
| [J21](jam-j21.fr.md) | **Hits Mirror**. Pendant Fill, inverser les écarts de hauteur et les accents de la basse. | Faible | Conserver la phase sur un silence et un accord. Libérer la hauteur réellement jouée. Essayer aussi avec J20 actif. |
| [J22](jam-j22.fr.md) | **Repeat et Pulses Follow**. Confirmer une seule copie par contact. Avec Follow et Fill Follow, les nouvelles frappes reprennent le dernier pas jouable non protégé. | Faible à moyenne | Deux crans rapides donnent une seule copie. Une nouvelle prise réarme Repeat. Vérifier les silences protégés, les verrous et Undo. |
| [J23](jam-j23.fr.md) | **LFO unipolaire** inspiré d’[envyu][lfo]. Ouvrir un filtre à partir de sa valeur de base, ou le fermer avec une profondeur négative. | Faible | Tester les deux sens avec Drift et une sinusoïde. Un ancien projet garde sa modulation bipolaire. |
| [J24](jam-j24.fr.md) | **Palettes des LED Jam** inspirées d’[envyu][settings]. Distinguer les frappes et silences protégés, les préécoutes et les témoins Perform. La sélection et les couleurs des moteurs restent à traiter. | Faible à moyenne | Tester les variantes rouge/vert et bleu/jaune sur les LED physiques, y compris les indications de Groove et Pulses. |
| [J25](jam-j25.fr.md) | **Slice Shuffle** inspiré de [Circuit Rhythm][mutate]. Dans PLACE, redistribuer les numéros de tranche entre les pas joués. | Faible à moyenne | Comparer les propositions avec REROLL et vérifier que silences, accents et coupes restent intacts. Annuler le mélange en un geste puis rétablir le même tirage. |
| [J26](jam-j26.fr.md) | **[Fixed Sample][fixed]**. Changer la caisse claire sur les pas existants et futurs d’une piste. | Moyenne | Prévisualiser les changements, signaler les exceptions de sample et préserver les vélocités et microdécalages. Tester Undo et le rechargement. |
| [J27](jam-j27.fr.md) | **[LFO TRG][trg]** inspiré du Digitakt. Relancer le mouvement du filtre à chaque frappe de kick. | Moyenne à élevée | Isoler la phase de cette piste pour ne pas déplacer la modulation d’une basse qui partage le LFO. Garder les modes Off et Play. |
| J28 | **[Temporary Control][temp]** inspiré du Torso T‑1. Raccourcir les notes et augmenter la vélocité de plusieurs pistes tant que la commande est tenue. | Moyenne | Au relâchement, à Stop ou au changement de page ou de motif, restaurer les écarts et les éditions volontaires. Une sauvegarde pendant le geste garde la base. Seule une copie explicite sur variation libre conserve l’effet. |
| J29 | **LFO vers MIDI CC**. Faire évoluer le filtre d’un synthé externe en continu. Commencer par un CC sur une seule sortie. | Moyenne à élevée | Limiter les messages par seconde, éliminer les doublons, donner priorité aux Note Off et rétablir la dernière valeur connue. Tester Jack et USB sur le même canal. |
| J30 | **LFO vers les macros de synthé Play+**. Relier une source globale à une première destination interne. | Élevée | Vérifier les verrous de pas, le retour à la valeur manuelle, le changement de patch et la charge audio. Vérifier que les deux profils de la Play d’origine restent inchangés. |

**Premiers prototypes.** On Fill, Hits Mirror et le verrou de Repeat ont été [compilés ensemble sur J18](jam-refinements.fr.md). Ils ajoutaient 154 octets sur Play+, 144 sur RT et 148 sur K66. Ces chiffres excluent Follow. Pour les nouveaux [scénarios de grille en lecture](../cfw/tests/vdev_fill_live.py), utiliser l’image correspondante et une carte virtuelle neuve par profil et par suite.

## Limites de FreePlay à traiter

### Modulation et MIDI

- **Quatre LFO globaux.** La [matrice de FreePlay](../README.md#lfos-and-matrix) cible les samples. Drift, le geste MAP et le redémarrage avec Play existent déjà. Sustain et Release concernent aussi les samples. Les [synthés de la Play+](jam-j11.fr.md) ont leurs propres modulations selon le moteur. J23, J27, J29 et J30 ajoutent des usages distincts.
- **Huit emplacements CC par canal.** Essayer des banques supplémentaires. En changeant de banque, conserver les numéros de contrôleur associés aux verrous CC existants et éviter tout envoi involontaire. [CC Motion](jam-j8.fr.md) pilote déjà jusqu’à quatre canaux par port. La machine connaît les valeurs qu’elle envoie, pas la position des commandes du synthé externe.
- **[Loop MIDI](jam-j10.fr.md).** Les 32 dernières attaques du séquenceur sur le dernier temps sont partagées entre les pistes audibles. Les notes du clavier, CC et arpèges générés restent hors capture. Évaluer une capture par sélection, puis un historique plus long. Mesurer la RAM et le débit avant d’empiler les effets Perform actuellement exclusifs.
- **Après Stop.** Dans la [bêta J19](https://github.com/Malakof/freeplay/blob/696d8cd23979957e7d3e17d7a6e7082b322306eb/cfw/src/midifx.c), la protection contre une fin de note tardive couvre un écho ou une octave d’arpège déjà sonore après interruption d’un arpège. Elle garde quatre groupes de huit notes au plus pendant environ huit secondes. Une nouvelle attaque à la même hauteur sur la même destination annule la protection. Tester séparément la réattaque, Echo seul, les notes très longues et la vélocité de relâchement ramenée à zéro sur les fins différées.

### Sampler et découpage

| Ordre | Limite actuelle | Prochaine amélioration et contrôle |
|---|---|---|
| 1 | Dans J19, un pad de tranche demande une première lecture de la piste. Le déplacement d’une coupe et APPLY échappent à Undo. | [J31](jam-j31.fr.md) permet la préécoute avant Play uniquement si le sample est entièrement en RAM. Refaire l’essai après rechargement. [J32](jam-j32.fr.md) utilise **Shift + Back** pour restaurer la dernière coupe et les limites des pas concernés. Vérifier aussi APPLY sur Play+. Shuffle ne modifie que les affectations. |
| 2 | Plusieurs des 16 seuils de Beat peuvent produire les mêmes coupes. | [J33 sur Play+](jam-j33.fr.md) fait passer **Sample Start** au prochain résultat distinct dans les deux sens. Les 26 contrôles stéréo passent sur Play+ virtuelle. Vérifier le retour de 16 à 1, le zoom et le délai avant APPLY sur machine. |
| 3 | [Beat sur Play+](beat-slicer.fr.md) accepte au plus 32 tranches et moins de 256 Kio de PCM résident, soit environ 1,49 s en stéréo à 44,1 kHz. Le découpage manuel va jusqu’à 64 tranches. | Analyser par blocs avec une mémoire bornée et un arrêt immédiat. Essayer une boucle stéréo de deux secondes, puis des fichiers longs pendant la lecture. Évaluer ensuite le portage RT et K66. |
| 4 | De longs samples stéréo très transposés, au-delà d’environ la note 105, peuvent décrocher sur Play+. | Mesurer les lectures SD et les manques de données avec effets et MIDI actifs. Comparer plusieurs cartes avant d’ajuster la mémoire tampon. |
| 5 | Les [samples longs](../README.md#known-limits) n’ont pas de points de boucle réglables. | Ajouter Loop Start et Loop End, puis envisager un fondu croisé court. Écouter les raccords et vérifier le rappel des points par projet. |

## Écarts restants avec envyu

Les treize entrées de la [première sélection](jam-playplus.fr.md) ont une adaptation. [envyu 0.3.0-beta][env] cible la Play Rev A K66. Son fichier ne convient pas à la Play+. Les lignes suivantes complètent J23, J24 et J26. Les priorités portent sur les usages de la Play+.

| Fonction | Intérêt en live et première étape | Difficulté estimée |
|---|---|---|
| Menus à onglets et préférences par projet | Accéder rapidement aux moteurs et à l’USB. Rappeler explicitement les options Jam, avec des valeurs sûres pour les anciens projets. Vérifier Back et le changement de morceau en lecture. | Moyenne |
| Huit LFO et Multi LFO | Donner des vitesses indépendantes à davantage de pistes. Essayer une seconde banque, l’affectation par piste et la réutilisation de la dernière source. Contrôler les quatre réglages historiques et la charge des huit sources. | Moyenne à élevée |
| **[Granular][granular]** | Priorité sonore après le sampler. Transformer une voix en nappe sur une seule piste avec un sample court et un nombre de grains plafonné. Tester densité, position, dispersion et sens pendant le streaming et le MIDI. | Très élevée |
| [Filtres][filter] | Commencer par Notch, puis évaluer Ladder, MS‑20 et Vowel séparément. Comparer niveaux, résonance et pics sur huit pistes avec les filtres 12/24 dB existants. | Élevée |
| Routage USB | Comparer les départs avant et après fader, les retours d’effets et les modes Windows. Réutiliser l’audio et le stockage USB de la Play+. Examiner démarrage, intégrité et transfert carte par carte. | Élevée |
| Norns Mode | Utiliser la grille et les potentiomètres avec un monome norns équipé de [play-norns](https://github.com/envyuu/play-norns). À la sortie, libérer les notes et rendre les pads au séquenceur. | Élevée, matériel externe |
| [Batterie DS en temps réel][ds] | Priorité moindre sur Play+ avec PERC et le [générateur de kit sur ordinateur](jam-j1.fr.md#batterie-ds-sans-changer-de-firmware). Comparer Kick et Snare à PERC, puis étudier Kick 2, Snare 2, Hat, Clap, Cowbell et Tom, la mutation, Undo et le rappel par projet. | Très élevée |

## Autres machines

| Inspiration | Piste à explorer après les premiers lots | Point à vérifier |
|---|---|---|
| [Torso T‑1, Time et Pace][pace] et [Repeats et Ramp][ramp] | Accélérer ou ralentir six rebonds indépendamment de leur vélocité. | Garder les fins de notes et couper la traîne au prochain pas ou à Stop. |
| [Torso T‑1, Harmony][harmony] et [Cycles][cycles] | Déplacer une seule voix dans la gamme après renversement. Essayer ensuite un degré ou un CC par cycle. | Éviter les doublons et les hauteurs hors plage. Contrôler deux pistes de 15 et 16 pas. |
| [Torso T‑1, piste FX MIDI][fx] | Transformer un accord entrant en impulsions vers une sortie choisie. | Séparer entrée et sortie, éviter les boucles de retour et gérer la perte d’horloge. |
| [Digitakt, modulation par pas][trg] | Après J27, verrouiller une profondeur ou un déclenchement de LFO sur un pas. | Revenir au réglage de la piste dès le pas suivant sans déplacer une autre piste. |
| [Octatrack, scènes][octa] | Interpoler entre deux états de quatre CC à l’encodeur. Ouvrir le filtre pendant que la réverbération baisse. | Garantir les deux extrêmes, limiter le débit et restaurer les valeurs au relâchement. |
| [Ableton Live, Follow Actions][follow] | Après quatre tours, pondérer le choix entre répéter et changer de variation. | Donner priorité à la sélection manuelle et exclure les variations vides. |

## Avant d’installer ou d’élargir le périmètre

**Mesurer sur la Play+.** [Audio CPU sur J19](jam-j19.fr.md#cpu) peut donner une valeur erronée sur les deux M7. Le [compteur en développement](jam-audio-cpu.fr.md) distingue moyenne, pic, dépassements et répétitions d’écho refusées. Avant de valider J27, J29 et J30 sur machine, relever le temps maximal de traitement d’un bloc et compter les dépassements. Avant J29, mesurer aussi le débit sur câble et la latence des Note Off sous charge. Répéter ces mesures avant de généraliser huit LFO, de nouveaux filtres ou Granular. Les comptages d’instructions en émulation ne mesurent pas la marge CPU réelle. Sur une copie de projet, contrôler redémarrage, rappel SD, Stop et reprise, changement de motif, CC, Jack et USB simultanés. La sonde K66 avec interruptions UART a transmis 831 octets en émulation. Le débit réel reste à mesurer.

| Profil | Bloc ajouté libre sur [J18](jam-size.fr.md) | Bloc ajouté libre sur la bêta J19 |
|---|---:|---:|
| Play+ | 7 756 octets | 6 836 octets |
| Play RT | 6 200 octets | 5 864 octets |
| Play K66 | 9 588 octets | 10 476 octets |

Marges relevées dans les rapports de compilation J19, images SHA-256 `63a9a0e1d683` et `ca34784b56cf` (préfixes Play+ et Play). Le premier fichier cible la Play+. Le second réunit les images RT et K66 de la Play d’origine. Les espaces libres des polices sont discontinus et séparés du bloc ajouté. Mesurer aussi la RAM et la pile sur chaque carte. Privilégier un moteur commun avec un plafond de voix ou de grains par profil avant d’envisager une exclusivité Play+.

**À chaque lot.** Faire relire le geste, la conception et le code par Fable high. Tester les trois profils, y compris les longues sessions MIDI, les interruptions, la façade et l’ouverture d’anciens projets. Vérifier la reproductibilité, l’annulation et les fins de notes. Actualiser les deux guides et distinguer les essais virtuels des essais matériels.

## Ce qui existe déjà

| Base | Fonctions à réutiliser |
|---|---|
| Play+ | [Fill euclidien et aléatoire][fill], [Repeat avec Fade et Raise][repeat], [Chance, Group With Last et séquences de boucles][chance], [variations de pistes][variations], [Perform MIDI, jeu de batterie et accès USB][poly]. |
| FreePlay | [Verrous sans note, trois couples Chance/Action, gammes par piste, Harmonize, matrice de quatre LFO, arpège, écho, forme d’onde, enregistrement USB et Tap Tempo](../README.md#upstream-freeplay-guide). |
| Fork | [Détection de transitoires sur Play+](beat-slicer.fr.md), [Call & Response](jam-j1.fr.md), [gamme et durée](jam-j2.fr.md), [Thin Out](jam-j3.fr.md), [déplacement des pas](jam-j4.fr.md), [accents, placement et marche mélodique](jam-j5.fr.md), [sélection](jam-j6.fr.md), [échos](jam-j7.fr.md), [CC-Motion](jam-j8.fr.md), [arpège et Strum par pas](jam-j9.fr.md), [boucle MIDI réversible](jam-j10.fr.md). |

Voir le [manuel Play+ OS 1.3.0 a][manual13] et les [notes officielles de la 1.3][poly].

### Lots testés en émulation

| Lot | Fonction | État ou difficulté |
|---|---|---|
| [J11](jam-j11.fr.md) | Menu Jam, retour aux effets d’origine, conservation de sélection et charge audio | Testé en émulation |
| [J12](jam-j12.fr.md) | Durée et vélocité MIDI en boucle, avec choix du motif et annulation | Testé en émulation |
| [J13](jam-j13.fr.md) | Maintien d’arpège au clavier isométrique | Testé en émulation |
| [J14](jam-j14.fr.md) | Quatre cycles de durée et vélocité par piste MIDI | Testé en émulation |
| [J15](jam-j15.fr.md) | Renversements par pas, plaqués ou égrenés | Testé en émulation |
| [J16](jam-j16.fr.md) | Conditions de piste voisine et Fill momentané | Testé en émulation |
| [J17](jam-j17.fr.md) | Groove et Phrase sur la grille ou par attaque | Testé en émulation |
| [J18](jam-j18.fr.md) | Pulses et Rotate, frappes et silences protégés, confirmation sur une variation vide | Testé en émulation |
| [J19](jam-j19.fr.md) | Stop MIDI, charge audio et place disponible | Bêta 1 testée en émulation |

Les adaptations du Torso T‑1 couvrent déjà [Random et Rate][random] en J12, [Cycles][cycles] pour la durée et la vélocité en J14, [Voicing][voicing] en J15, [Groove][groove] et [Phrase][phrase] en J17, [Pulses et Rotate][pulses] avec [protections][manual] en J18. Les contours de trois et cinq attaques se rejoignent toutes les 15 attaques, puis avec une grille pleine de 16 pas après 240 pas. J13 s’inspire du [Latch du SL MkIII][latch] et J16 des [conditions NEI et FILL du Digitakt II][nei].

[manual13]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf
[poly]: https://polyend.com/downloads/play-plus-downloads/
[fill]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=152
[repeat]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=72
[chance]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=173
[variations]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=169
[random]: https://docs.torsoelectronics.com/t1/parameter-reference/setup/random-rate/
[cycles]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/cycles/
[voicing]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/voicing-style/
[harmony]: https://docs.torsoelectronics.com/t1/parameter-reference/tonal/pitch-harmony/
[groove]: https://docs.torsoelectronics.com/t1/parameter-reference/groove/accent-groove/
[phrase]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/range-phrase/
[pulses]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/pulses-rotate/
[manual]: https://docs.torsoelectronics.com/t1/core-concepts/per-step-editing/
[temp]: https://docs.torsoelectronics.com/t1/miscellaneous/temporary-control/
[pace]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/time-pace/
[ramp]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/repeats-ramp/
[fx]: https://docs.torsoelectronics.com/t1/tracks-patterns-banks/tracks/
[settings]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/usbmenu.c
[lfo]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/lfo.c
[fixed]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fixed.c
[env]: https://github.com/envyuu/play-envyu/blob/f82b95f/CHANGELOG.md
[filter]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/filter.c
[ds]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/ds.c
[granular]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/granular.c
[mutate]: https://userguides.novationmusic.com/hc/en-gb/articles/25494352385810-Using-Circuit-Rhythm-s-patterns
[latch]: https://userguides.novationmusic.com/hc/en-gb/articles/25626813121298-Using-the-SL-MkIII-s-Arpeggiators-Arp
[nei]: https://elektron.se/wp-content/uploads/2025/03/Digitakt-2-User-Manual_ENG_OS1.10_250320.pdf#page=48
[trg]: https://www.elektron.se/media/2026/10/Digitakt-User-Manual_ENG_OS1.54_260930.pdf#page=49
[octa]: https://www.elektron.se/wp-content/uploads/2024/09/Octatrack-User-Manual_ENG-OS1.40A_220204.pdf#page=54
[follow]: https://www.ableton.com/en/live-manual/12/launching-clips/
