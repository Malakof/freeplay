# Après J10 · Qu’ajouter à la Play+ pour le jeu en direct ?

[English](jam-roadmap.en.md) · [Essais J5 à J10](jam-tests.fr.md) · [Classement initial](jam-playplus.fr.md) · [Guide du fork](../README.md)

**Je commencerais par un hasard que l’on peut rejouer.** Sur une basse de 16 pas, faire varier la durée de seulement cinq attaques, écouter la même variation à chaque tour, figer celle qui marche, puis ne retirer au sort que les durées. C’est le principe du T‑1 qui apporterait le plus à la Play+ avec peu de commandes supplémentaires.

Les numéros après J10 sont des propositions. Les treize lignes du classement initial d’envyu ont une adaptation dans le fork. Cela ne couvre ni tout envyu ni tous ses réglages. Le code de référence est [envyu f82b95f](https://github.com/envyuu/play-envyu/tree/f82b95f), destiné à la Play K66. Les comportements ont été comparés aux guides et au code, sans essai physique. La difficulté estime le travail et le risque sur les trois profils, sans engagement de calendrier.

## Ce qui existe déjà

| Base | Fonctions à réutiliser |
|---|---|
| Play+ | [Fill euclidien et aléatoire][fill], [Repeat avec Fade et Raise][repeat], [Chance, Group With Last et séquences de boucles][chance], [variations de pistes][variations], [Perform MIDI, jeu de batterie et accès USB][poly]. |
| FreePlay | [Verrous sans note, trois couples Chance/Action, gammes par piste, Harmonize, matrice de quatre LFO, arpège, écho, forme d’onde, enregistrement USB et Tap Tempo](../README.md#upstream-freeplay-guide). |
| Fork | [Détection de transitoires sur Play+](beat-slicer.md), [Call & Response](jam-j1.fr.md), [gamme et durée](jam-j2.fr.md), [Thin Out](jam-j3.fr.md), [déplacement des pas](jam-j4.fr.md), [accents, placement et marche mélodique](jam-j5.fr.md), [sélection](jam-j6.fr.md), [échos](jam-j7.fr.md), [CC-Motion](jam-j8.fr.md), [arpège et Strum par pas](jam-j9.fr.md), [boucle MIDI réversible](jam-j10.fr.md). |

La comparaison utilise le [manuel Play+ OS 1.3.0 a][manual13] et les [notes officielles de la 1.3][poly]. « À ajouter » signifie qu’aucun équivalent direct n’a été identifié dans ces références ni dans cette branche. Les gestes proposés restent à vérifier sur la grille.

## Ordre conseillé

| Lot proposé | Contenu et résultat attendu | Difficulté |
|---|---|---|
| J11 | Finir les options Perform d’envyu. Rétablir les pads d’origine à la demande et rendre la conservation de sélection facultative. | Faible à moyenne |
| J12 | Random en boucle sur la durée puis la vélocité MIDI. Figer, renouveler, appliquer et annuler. | Moyenne |
| J13 | ARP Latch pour avoir les mains libres. Limiter la première version au clavier de la grille si sa provenance est certaine. | Moyenne |
| J14 | Cycles. Quatre variations de paramètres au-dessus d’une piste, sans copie des pas. | Moyenne à élevée |
| J15 | Voicing. Transformer l’accord de départ avant le jeu plaqué ou Strum. | Moyenne à élevée |
| J16 | Piste voisine et Fill momentané dans Chance. Deux gestes pour faire interagir les pistes de batterie. | Élevée |
| J17 | Groove et Phrase de longueurs différentes. D’abord en préécoute sur la grille, puis en lecture continue. | Moyenne en préécoute, très élevée en continu |
| J18 | Pulses et Rotate en direct, avec des pas protégés. Appliquer le résultat dans une variation libre, après confirmation. | Élevée |

Fable high classe **Latch, Random, Cycles, Voicing** en tête des pistes MIDI après validation sur appareil. Je place les options d’envyu en premier pour permettre un retour aux gestes d’origine et Random avant Latch pour privilégier la génération. Si les notes du clavier ne peuvent pas être séparées de celles du séquenceur, passer directement à Cycles. Les fonctions de batterie en synthèse restent après ces priorités.

## Ce qu’on peut reprendre du Torso T‑1

Les tailles et gestes ci-dessous sont proposés pour FreePlay. Les liens indiquent le principe documenté par Torso.

| Idée | Comment la jouer sur Play+ | Différence utile et essai décisif |
|---|---|---|
| [Random et Rate][random] · J12 | Dans Randomize, choisir **Loop Random**, la cible et une longueur de 1 à 16 valeurs. Tourner pour doser. Une action renouvelle uniquement la cible choisie. | Une graine fixe par cible rejoue le même contour. Sur dix tours, même résultat. À 0 %, motif exact. Save imprime la préécoute, Undo la retire. D’abord sans nouveau message MIDI. |
| [Cycles][cycles] · J14 | Donner quatre états à la basse. À chaque tour de piste, jouer la base, raccourcir, revenir à la base, puis ouvrir le filtre externe ou monter d’un degré. | Les variations existantes dupliquent des pas. Les cycles ne stockent que des écarts. Commencer par durée et vélocité, puis tester le CC. Une édition du motif doit se propager aux quatre états. Tester une piste de 15 pas contre une de 16, Stop et changement de motif. |
| [Voicing et Style][voicing] · J15 | Sur un accord résolu, monter la note la plus basse d’une octave ou descendre la plus haute. Alterner les renversements avant Strum. [Harmony][harmony] pourrait ensuite déplacer une seule voix dans la gamme. | Harmonize forme déjà les accords. Ici, leurs voix changent de registre. Contrôler les notes 0 et 127, les doublons, les fins de notes et le synthé interne. |
| [Groove][groove] et [Phrase][phrase] · J17 | Programmer trois accents et cinq déplacements en degrés sur une ligne de 16 pas. Laisser les deux compteurs avancer sur les attaques effectivement jouées. | Beat Accent et Scale Walk produisent déjà des variations. Ici, les contours ont des longueurs indépendantes. Avec une attaque à chaque pas, les deux contours se rejoignent toutes les 15 attaques, puis avec la grille après 240 pas. Vérifier les silences et la capture J10. |
| [Pulses et Rotate][pulses] · J18 | Garder le premier kick et un silence imposé. Passer de 3 à 7 frappes réparties sur 16 pas et décaler les frappes libres pendant la lecture. | L’intérêt par rapport à Fill est le recalcul réversible pendant le jeu. Les [pas manuels][manual] inspirent les protections. Borner la densité aux places libres et conserver les verrous des pas protégés. |
| [Temp][temp] · Moyen | Tenir un bouton de la page pour raccourcir les notes et augmenter la vélocité de plusieurs pistes en proportion. Relâcher pour revenir, ou conserver sur une variation libre. | Étendre l’aperçu à plusieurs paramètres. Restaurer les écarts par piste et la dernière édition volontaire en cas de changement de page, Stop ou retrait d’une piste. |
| [Time et Pace][pace] + [Repeats et Ramp][ramp] · Élevé | Sur une frappe, faire six rebonds de plus en plus proches en diminuant leur force. Pouvoir couper la traîne au prochain pas. | Fade, Raise et Swell couvrent déjà la dynamique. C’est la courbe d’espacement indépendante qui manque. Mesurer le débit maximal, garantir les fins de notes et couper au Stop. |
| [Piste FX MIDI][fx] · Très élevé | Recevoir un accord d’un clavier externe, le découper selon les impulsions et l’envoyer sur un canal de sortie choisi. | Un prototype doit commencer avec une entrée et une sortie distinctes, sans retour vers l’entrée. Tester les doubles chemins USB/Jack et la perte d’horloge. À différer tant que la charge du port est inconnue. |

## Écarts restants avec envyu

| Difficulté | Port ou adaptation | Usage et contrainte à vérifier |
|---|---|---|
| Faible | [Keep Selection][settings] et témoins J6 | Ajouter un interrupteur. Quand il est coupé, laisser la sélection suivre le comportement Polyend. Revoir la couleur des témoins selon le moteur, même en mute. |
| Faible | [LFO unipolaire][lfo] | Partir du réglage du filtre et ne l’ouvrir que vers le haut, ou uniquement vers le bas avec une profondeur négative. Garder la réponse bipolaire des anciens projets. |
| Faible à moyenne | [FX Mode Classic / Creative][envfx] · J11 | Rendre les pads Delay, Reverb et Loop au mode de base, au choix. Si une scène est tenue, couper ses notes et restituer ses CC avant la bascule. Conserver le mode J10 par défaut pour ce fork. |
| Faible à moyenne | [Color Mode et CPU Meter][settings] | Deux palettes accessibles et un témoin de charge. Préserver la différence sélection, mute et lecture par la luminosité. Mesurer le coût du témoin lui-même. |
| Moyenne | [Fixed][fixed] | Choisir un sample de caisse claire pour tous les pas existants et futurs, en conservant vélocité et placement. Aperçu, annulation et règle explicite pour les changements de sample déjà verrouillés. |
| Moyenne | [Huit LFO et Multi LFO][env] | Étendre les quatre LFO du fork par une seconde banque. Affecter par piste ou utiliser le dernier LFO. Tester la migration des quatre premiers et la charge avec les huit actifs. |
| Moyenne | [Menus, moteurs et préférences][env] | Raccourcis vers moteurs et USB, rappel des options du projet et lecture sûre des anciens fichiers. Conserver les pages graphiques de FreePlay. Vérifier les retours avec Back et le changement de projet pendant la lecture. |
| Moyenne à élevée | [Beat Slicer sur Play](beat-slicer.md) | Étendre la détection automatique de la Play+ à RT et K66. Mesurer temps d’analyse, mémoire temporaire et annulation pendant la lecture d’un long sample. Le découpage manuel reste disponible. |
| Élevée | [Filtres][filter] | Évaluer Notch puis Ladder, MS‑20 et Vowel un par un. Low‑Pass, High‑Pass, Band‑Pass et les pentes 12/24 dB existent. Comparer niveaux, résonance et charge sur huit pistes. |
| Élevée | [USB et Norns][env] | Auditer les écarts de routage pré/post-fader et de retour d’effets selon le profil. Le mode contrôleur Norns requiert aussi [play-norns](https://github.com/envyuu/play-norns). Vérifier que la sortie du mode restitue les pads. Ne pas dupliquer le stockage USB de la Play+. |
| Très élevée | [DS en temps réel][ds] | Le [générateur de kit sur ordinateur](jam-j1.fr.md#batterie-ds-sans-changer-de-firmware) existe. Pour la machine, commencer avec Kick et Snare, puis Kick 2, Snare 2, Hat, Clap, Cowbell et Tom. Prévoir réglage, mutation, rappel par projet et comparaison de charge avant d’ajouter les modulations. |
| Très élevée | [Granular][granular] | Une piste, un échantillon court, un plafond fixe de grains. Régler densité, position, dispersion et sens, puis dessiner la vue. Tester une rafale en même temps que le streaming et le MIDI. |

Les fonctions de démarrage, de contrôle d’intégrité et de transfert propres à envyu nécessitent un examen séparé par carte. Les corrections USB signalées pour son firmware ne constituent pas des défauts reproduits sur FreePlay. Les réglages de capacité des deux implémentations diffèrent aussi. Élargir la mémoire de boucle J10 ou empiler les effets attendra les mesures de débit.

## Autres machines

| Inspiration | Adaptation musicale | Difficulté et test |
|---|---|---|
| [Circuit Rhythm, Mutate][mutate] | **PLACE → Shuffle** redistribuerait uniquement les numéros de tranche entre les pas joués. Faire varier un break sans bouger la caisse claire ni ses accents. | Faible à moyenne. Préécoute stable et un Undo, coupes intactes. |
| [SL MkIII, Latch][latch] · J13 | Tenir un accord, le lâcher pour manipuler la machine, le remplacer à la prochaine prise d’accord. | Moyenne. Le maintien d’un effet Perform existe déjà. Seules les notes du clavier seront retenues. Stop et changement de projet doivent libérer Jack et USB même au même numéro de canal. |
| [Digitakt II, NEI et FILL][nei] · J16 | Une percussion répond seulement si la dernière condition de la piste précédente a réussi, ou a échoué. Un Fill tenu autorise les roulements de fin de mesure. | Élevée. Définir l’ordre des événements simultanés et la remise à zéro sur Stop. Ne pas confondre avec Group With Last de la même piste ou le bouton qui écrit un motif Fill. |
| [Digitakt, LFO TRG][trg] | Redémarrer une enveloppe de filtre à chaque kick. | Moyenne à élevée. Réserver un LFO à la piste ou isoler sa phase. La frappe ne doit pas relancer la modulation d’une autre piste. |
| [Octatrack, scènes][octa] | Deux états A/B de quatre CC choisis, interpolation à l’encodeur, retour au relâchement. Exemple, ouvrir le filtre en réduisant la réverbération. | Élevée. Dédupliquer les destinations par port et canal, limiter le débit et garantir les deux extrêmes. |
| [Live, Follow Actions][follow] | Au bout de quatre tours, choisir entre répéter la variation ou partir vers une autre avec deux poids réglables. | Élevée. Priorité à la demande manuelle de l’utilisateur, aucune sélection de variation vide. |

## Avant d’installer ou d’élargir le périmètre

- **Mesures physiques.** Sur projet copié, tester en priorité Stop et reprise, alimentation et redémarrage, rappel SD, Jack et USB simultanés, CC en cours et changement de motif. Un blocage du banc de test K66 venait des interruptions UART absentes pendant l’accélération. La sonde avec interruptions transmet les 831 octets attendus en émulation. La saturation sur câble reste à mesurer.
- **Place.** Le [rapport](jam-tests.fr.md) distingue la RAM du bloc de code ajouté. Les marges de ce bloc sont de 8 892 octets sur Play+, 7 320 sur RT et 9 808 sur K66. Chaque zone a sa propre limite. Chiffrer le delta réel à chaque compilation. Conserver un tronc commun, puis réduire le nombre de voix ou de grains sur la carte qui le nécessite avant de réserver une fonction à la Play+.
- **Pour chaque lot.** Comparer le geste avec les commandes existantes, faire relire conception et code, lancer les trois profils, mettre à jour les deux guides. Pour tout générateur, vérifier la reproductibilité, l’annulation, les projets antérieurs et la libération des notes. Aucune des idées après J10 n’est incluse dans le firmware testé.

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
[envfx]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c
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
