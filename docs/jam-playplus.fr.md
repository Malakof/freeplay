# Quels ports d’envyu pour jouer en direct sur Play et Play+ ?

**[Après J18 · envyu, Torso T‑1 et Elektron](jam-roadmap.fr.md)**

[English](jam-playplus.en.md) · [J4 · Swap Steps, Scatter Steps, In Scale+](jam-j4.fr.md)

Ce classement concerne la branche expérimentale J2, basée sur [FreePlay 1.0.2](https://github.com/sloppyjoo/freeplay/tree/217be18) et [envyu f82b95f](https://github.com/envyuu/play-envyu/tree/f82b95f). **[J2](jam-j2.fr.md) inclut les cinq premières entrées du classement sur les trois profils** et conserve les [correctifs MIDI de J1](jam-j1.fr.md#correctifs-midi). Beat Slicer reste propre à la Play+. Les 13 fonctions du classement existent dans les sources d’envyu. Les idées inspirées d’autres machines figurent à part.

## Plan de travail

| Étape | Résultat attendu | Comment le vérifier |
|---|---|---|
| 1. Fiabiliser le MIDI | J1 corrige l’affichage ARP et l’arrêt de l’écho en émulation. | Relâcher la dernière note pendant le dessin. Arrêter puis rejouer aussitôt la même note. Aucun départ tardif, aucune coupure de la nouvelle note, aucune note bloquée. |
| 2. Varier une phrase | Call & Response, In Scale et Note Length sont disponibles dans J2. | Sur 16 pas, conserver la question, écouter plusieurs réponses puis faire varier la durée de la relance. Vérifier la concordance entre aperçu et résultat, puis le retour au motif initial avec Undo. |
| 3. Faire évoluer un accord | J2 ajoute la cadence 1/2 et les modes Converge, Diverge et Pinky. | Recharger un ancien projet, tenir un accord, changer de vitesse et de mode en lecture, puis relâcher toutes les notes. |
| 4. Jouer les effets MIDI | Porter CC-Motion, puis Loop MIDI si l’arrêt reste fiable sous charge. | Relâcher le pad en plein changement de motif. Retrouver la valeur de CC initiale et couper la boucle sans perturber un second port. |

Chaque étape conserve les commandes FreePlay existantes autant que possible. Mesurer la place restante après compilation, tester sur Play+ virtuelle et soumettre le code et les captures à Fable high. La latence, les décrochages audio et la récupération après un échec au démarrage restent à vérifier sur matériel.

## Ce que je jouerais en premier après les essais matériels

1. **Call & Response** pour varier une phrase en conservant sa première moitié. Sur une sélection, Randomize règle la proportion de réponses. La dernière note peut changer d’un ou deux degrés. La réponse doit être identique entre la préécoute et la validation.
2. **In Scale** à faible dose pour varier une ligne mélodique dans sa gamme. Appliquer le résultat, puis essayer **Note Length** sur une piste MIDI pour faire varier le phrasé sans changer les hauteurs.
3. **Arp Converge, Diverge et Pinky** avec la vitesse 1/2 pour transformer des accords tenus sur un synthé externe. Avant tout essai en concert, vérifier que Stop interrompt la génération sur le bon port et le bon canal.

Lors du classement J2, **Thin Out** restait à étudier. [J3](jam-j3.fr.md) l’a ajouté avec préécoute, affichage sur les pads et annulation. [J4](jam-j4.fr.md) y ajoute les variations de placement et les notes hors gamme. La synthèse de batterie en direct est également différée. Le [générateur de kit DS](jam-j1.fr.md#batterie-ds-sans-changer-de-firmware) fonctionne déjà sur ordinateur.

Pour un jam avec les deux mains sur la grille, **CC-Motion** et **Loop MIDI** sont les objectifs les plus intéressants à plus long terme. Les deux dépendent d’une gestion fiable de l’arrêt et du relâchement des pads.

## Comparaison des deux classements indépendants

Le tableau va du port estimé le plus simple au plus difficile. Le plan de travail tient aussi compte de l’intérêt en jeu et des dépendances MIDI. Les deux dernières colonnes donnent les rangs de difficulté attribués séparément par Fable high et le sous-agent Codex. Un tiret signifie que l’évaluateur n’a pas classé cette fonction séparément. Les estimations restent qualitatives jusqu’à la compilation.

| Ordre | Fonction présente dans envyu | Difficulté estimée et test décisif | Fable | Codex |
|---|---|---|---:|---:|
| 1 | [Arp 1/2](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L70-L78) | Faible. Ajouter une cadence à la table et conserver les index enregistrés. | 1 | — |
| 2 | [Randomize Note Length](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L111-L120) | Faible. Vérifier les durées extrêmes et chaque fin de note sur MIDI. | 4 | 1 |
| 3 | [In Scale](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L458-L483) | Faible à moyenne. Respecter les gammes de deux pistes simultanées. Reporter le mode « + » qui peut sortir de la gamme. | — | 2 |
| 4 | [Call & Response](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L403-L416) | Faible à moyenne. Tester une sélection impaire et discontinue, puis Undo. | 6 | 3 |
| 5 | [Arp Converge, Diverge, Pinky](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L199-L224) | Moyenne. Les quatre valeurs historiques occupent les deux bits du mode. Vérifier le rechargement des anciens projets. | 2 | 4 |
| 6 | [Écho Oct PingPong et Swell](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L70-L77) | Moyenne. Tester la hauteur alternée, la vélocité limitée à 127 et Stop avant la première répétition. | 3 | — |
| 7 | [Thin Out avec aperçu des pads](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L629-L659) | Moyenne à élevée. Protéger les temps forts sous 75 % et conserver un pas. Fable a évalué la variante sans aperçu. | 5 | 6 |
| 8 | [Keep Selection](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/pf.c#L18-L49) | Moyenne à élevée. Retrouver la sélection Pattern au retour de Perform, dans les deux banques. L’accès aux événements de la Play+ reste à vérifier. | 11 | 5 |
| 9 | [Écho momentané dans Perform](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L239-L261) | Moyenne à élevée. Maintenir un pad Delay puis le relâcher. Tester deux pistes partageant le même canal. | — | 7 |
| 10 | [Swap Steps et Scatter Steps](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L579-L628) | Élevée. Déplacer chaque pas avec ses conditions, ses CC et ses verrouillages. Le format mémoire du donneur ne convient pas à la Play+. | 8 | 8 |
| 11 | [CC-Motion](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L434-L474) | Élevée. Maintenir un pad Reverb pour animer un CC. Restaurer la valeur au relâchement, même quand les sorties sont saturées. | 9 | 9 |
| 12 | [Strum et arpège par pas](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L194-L231) | Très élevée. Suivre plusieurs notes simultanées et leurs fins à travers un changement de motif. | 7 et 11 | 10 |
| 13 | [Loop MIDI de Perform](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L263-L305) | Très élevée. Rejouer des fragments des quatre derniers pas. Vérifier boucle longue, courte, longue, puis arrêt sans note résiduelle. | 10 | 11 |

Fable privilégie musicalement Loop MIDI, CC-Motion et les nouveaux modes d’arpège. Codex recommande Call & Response, Thin Out puis CC-Motion. Mon ordre de départ privilégie une variation audible, réversible et exploitable sans ajouter une nouvelle file de messages MIDI.

## Idées d’autres machines à essayer au passage

La priorité reste aux ports d’envyu. Ces trois idées sont des pistes à chiffrer quand on touche déjà au module concerné. Aucune n’est incluse dans B1.

| Idée et inspiration | Adaptation proposée pour FreePlay | Coût et limite |
|---|---|---|
| **PLACE → Shuffle** inspiré de [Mutate sur Circuit Rhythm](https://userguides.novationmusic.com/hc/en-gb/articles/25494352385810-Using-Circuit-Rhythm-s-patterns) | Garder les pas de batterie en place et redistribuer les tranches de Beat entre eux. Prévoir un aperçu numéroté stable, Back pour abandonner et un seul Undo après validation. | Première piste à essayer. Réutiliser [le placement sur les pas existants](https://github.com/Malakof/freeplay/blob/2be8c758aca6957e501f587a70bf29f9824b8ec2/cfw/src/slicer.c#L307-L349). Vérifier que les silences, les accents et les coupes restent intacts. |
| **ARP Latch** inspiré du [Novation SL MkIII](https://userguides.novationmusic.com/hc/en-gb/articles/25626813121298-Using-the-SL-MkIII-s-Arpeggiators-Arp) | Jouer un accord, lâcher les pads pour tourner les contrôleurs, puis remplacer l’accord au prochain appui. | Après la correction de Stop uniquement. [L’arpège reçoit aussi les notes du séquenceur](https://github.com/Malakof/freeplay/blob/2be8c758aca6957e501f587a70bf29f9824b8ec2/cfw/src/midifx.c#L223-L279). Différer si on ne peut pas isoler le jeu aux pads. |
| **LFO TRG** inspiré du [Digitakt, § 11.7.7](https://www.elektron.se/media/2026/10/Digitakt-User-Manual_ENG_OS1.54_260930.pdf#page=49) | Relancer le mouvement du filtre à chaque frappe sur une piste de samples. | [La phase du LFO est partagée](https://github.com/Malakof/freeplay/blob/2be8c758aca6957e501f587a70bf29f9824b8ec2/cfw/src/mod.c#L211-L226). Différer si une frappe de caisse claire déplace aussi le filtre de la basse. |

Pour la modulation, essayer d’abord le [mode unipolaire d’envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/lfo.c#L319-L325). Avec une profondeur positive, le filtre peut s’ouvrir à partir de sa valeur de départ sans redescendre en dessous. Vérifier que les projets existants conservent leur modulation bipolaire.

## Ce que FreePlay fait déjà

- [Maintenir un pas et tourner un potentiomètre](https://github.com/sloppyjoo/freeplay#parameter-locks-and-lock-trigs) verrouille une valeur sur ce pas. Un clic sur l’encodeur en maintenant le pas permet d’envoyer uniquement les CC verrouillés sur une piste MIDI, sans rejouer la note.
- [Trois paires condition/action](https://github.com/sloppyjoo/freeplay#three-chance-pairs-per-trig) et les modes Fill et Randomize donnent déjà des variations. Melodic Walk, Humanize, Accent et Octave Jump sont présents.
- Sur la page [Repeat](https://github.com/sloppyjoo/freeplay#arp-and-echo), Shift et la touche du haut ouvrent ARP, Shift et celle du bas ouvrent ECHO. Les effets suivent le canal. Les quatre LFO de FreePlay concernent les pistes de samples.
- [Les préréglages CC](https://github.com/sloppyjoo/freeplay#midi-knob-pages-and-cc-presets) couvrent notamment des synthés Elektron. Chaque canal dispose de huit emplacements.

## Limites et anomalies à traiter

Sur Play+, [J2 laisse 10 260 octets](jam-j2.fr.md#essais-et-capacité) dans le bloc ajouté, contre 10 476 pour J1 et 1 808 pour B1. [Voir aussi les mesures sur le moteur DS](jam-j1.fr.md#espace-disponible). Le tableau ne promet pas que tous les ports tiendront ensemble. Il faudra mesurer chaque modification, y compris les ressources d’affichage et les données de sauvegarde. Les adresses utilisées par le firmware de la Play d’origine ne sont pas transposables à la Play+.

- [FreePlay #5](https://github.com/sloppyjoo/freeplay/issues/5) décrit une division par zéro dans l’affichage ARP en simulant le relâchement de la dernière note pendant le dessin. Le gel physique reste à confirmer.
- [FreePlay #7](https://github.com/sloppyjoo/freeplay/issues/7) documente quatre nouveaux départs de notes après Stop sur la sortie Jack virtuelle. Les corrections MIDI sont intégrées et testées dans J1 avec le slicer. La validation matérielle reste à faire.
- [FreePlay #9](https://github.com/sloppyjoo/freeplay/issues/9) et [FreePlay #10](https://github.com/sloppyjoo/freeplay/issues/10) décrivent les sauts d’octave qui altéraient les silences et les durées erronées sur l’accueil. Les deux correctifs sont dans J2.
- [envyu #6](https://github.com/envyuu/play-envyu/issues/6) et [envyu #7](https://github.com/envyuu/play-envyu/issues/7) documentent la restauration des CC sous charge et une note déjà prête à partir au moment de Stop.

Avant les essais de jam, tester séparément Jack, USB et synthés internes, puis deux ports actifs sur le même numéro de canal. Contrôler le relâchement pendant un changement de motif, l’arrêt suivi d’une reprise immédiate et la restauration des contrôleurs. L’émulateur ne mesure pas la latence du matériel.
