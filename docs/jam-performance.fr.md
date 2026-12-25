# J18 · Charge audio et priorités d’optimisation

> **J19 · Sur Play+ et Play RT, ne te fie pas à Audio CPU.** En émulation, le compteur du moteur additionne les horodatages de début des blocs. Le bandeau peut afficher `CPU --` ou un pourcentage trompeur. Sur K66, la moyenne masque les pics. [J19](jam-j19.fr.md#cpu)

> Ces résultats et propositions concernent J18. [Correction MIDI, mesures et essais de J19](jam-j19.fr.md).

[English](jam-performance.en.md) · [Essais fonctionnels](jam-tests.fr.md) · [Préparer la Play+](jam-j18-install.fr.md)

**Garde l’image J18 testée pour le premier essai.** Les mesures ci-dessous permettent de choisir quoi optimiser. Elles ne démontrent ni la tenue des délais sur la machine, ni la fiabilité d’une mise à jour. Aucun essai physique n’a été réalisé dans cette étude.

## Ce que tu peux faire sans changer le firmware

- **Reviens à la grille après avoir consulté USB Audio → Outputs.** Sur Play+, la page des vumètres parcourt 28 canaux de 128 trames, soit 3 584 valeurs supplémentaires par bloc. La fermer coupe ce calcul sans couper le mixage USB.
- **Teste d’abord une piste, puis ajoute les effets un à un.** Sur le même canal, trois notes dans le même bloc avec huit répétitions d’écho chacune demandent 48 événements. La file en contient 32, car chaque répétition occupe deux places, attaque et fin. Dans notre essai, les trois attaques d’origine passent et seules les deux premières notes ont des répétitions. Un écho absent peut donc s’expliquer par la capacité de la file.
- **Observe Menu → Jam → Audio CPU** sur le même motif, d’abord sans puis avec USB, synthés, filtres, réverbération et lecture de samples longs. [Ce compteur](jam-j11.fr.md) donne une moyenne sur environ une seconde. Un bloc de 128 trames à 44,1 kHz dure environ 2,90 ms. Même une moyenne basse peut masquer un bloc en retard. Écoute les coupures, vérifie Stop puis la reprise sur la même note. Arrête l’essai au premier décrochage ou à la première note bloquée.

## Mesures isolées sur le code ARM

Images étiquetées J18, SHA-256 abrégé `7fab5b706531` pour Play+ 1.3.0 et `372a67ed393f` pour le fichier universel Play 1.6.0. Les deux colonnes Play exécutent chacune le code de leur carte. Les premières constructions de [J18](jam-tests.fr.md) avaient une autre chaîne de version.

La [sonde](../cfw/tests/vdev_jam_cost.py) compte les notifications d’instruction `UC_HOOK_CODE` d’Unicorn 2.1.4 pour chaque appel. Elle exécute les fonctions compilées sur une machine virtuelle démarrée, avec des entrées contrôlées. Ces comptes ne donnent ni cycles, ni temps, ni pourcentage de CPU. Les lignes portent sur des appels distincts et ne s’additionnent pas pour estimer un bloc complet.

| Appel | Play+ | RT | K66 |
|---|---:|---:|---:|
| Bloc MIDI, avant toute note | 227 | 246 | 235 |
| Bloc MIDI, après une note, file vide | 484 | 506 | 495 |
| Attaque sans effet | 421 | 445 | 401 |
| Fin de note sans historique | 950 | 978 | 934 |
| Écho, première attaque | 1 982 | 2 054 | 2 010 |
| Écho, deuxième attaque | 3 005 | 3 077 | 3 033 |
| Écho, troisième attaque, file pleine | 3 086 | 3 150 | 3 106 |
| Bloc MIDI, 32 événements à venir | 580 | 602 | 591 |
| Bloc MIDI, deux répétitions à émettre | 638 | 662 | 651 |
| CC123 avec deux répétitions actives | 564 | 572 | 561 |
| Premier bloc MIDI après CC123 | 1 119 | 1 181 | 1 170 |
| Lecteur de sample, sans mise à jour des LFO | 113 | 116 | 105 |
| Même lecteur, mise à jour des LFO, aucune affectation | 4 845 | 5 026 | 5 017 |
| Mixage USB, vumètres de sortie désactivés | 2 984 | 2 987 | 2 987 |
| Même mixage, vumètres de sortie activés | 33 872 | 27 257 | 5 197 |

Le test appelle directement `cfw_mfx_msg` et `cfw_mfx_tick` à 120 BPM. Un enregistreur remplace le pilote Jack. Les interruptions sont autorisées à l’entrée de chaque appel simulé. Le décompte sous masque utilise le bit I de CPSR, qui représente PRIMASK dans [la machine virtuelle](../cfw/vdev/vplay.py). La sonde avance l’horloge de 42 blocs sans en exécuter le traitement avant les premières répétitions. Elle vérifie les deux fins d’écho au CC123.

Les essais LFO comparent deux appels sur le même lecteur sans modulation affectée. La sonde vérifie aussi les 16 combinaisons d’affectation des quatre LFO sur la dernière cible de la dernière piste de samples. Le test USB injecte des valeurs fixes avec une entrée hôte silencieuse, puis vérifie la sortie stéréo et les niveaux. Aucun de ces essais ne reproduit le transport USB, le coût des pilotes, les conflits de cache ou la concurrence des interruptions.

## Ordre des essais de développement

Deux copies de travail indépendantes ont servi à tester le déroulage de boucles. Le compilateur regroupe plusieurs itérations pour économiser des branchements. **Aucune modification de ces copies n’est intégrée à J18.** Les résultats Play+ indiquent le nombre de notifications par appel. Avec A, le bloc MIDI à file vide après la première note passe aussi de 506 à 386 sur RT, et de 495 à 375 sur K66. B a été testée sur Play+ uniquement.

| Essai | J18 | Variante | Taille de la fonction |
|---|---:|---:|---:|
| A · [MIDI FX](../cfw/src/midifx.c), file vide après la première note | 484 | 364 | +128 octets |
| A · Même calcul, 32 événements à venir | 580 | 460 | même fonction |
| B · [LFO](../cfw/src/mod.c), mise à jour sans affectation | 4 845 | 2 765 | +4 octets pour `any_amt` |
| B · [USB](../cfw/src/usbaudio.c), vumètres actifs | 33 872 | 26 707 | +80 octets |
| B · Même mixage, vumètres désactivés | 2 984 | 2 986 | même fonction |

1. **Commencer par les LFO quand des samples jouent.** Lorsqu’une mise à jour est due, `lfo_write` vérifie 10 paramètres sur 8 pistes, jusqu’à 4 affectations par paire. La variante B ajoute `#pragma clang loop unroll(full)` devant la boucle de `any_amt`. Conserver l’avance des phases à vide et la restitution de la valeur initiale après suppression de la dernière affectation.
2. **Cibler les vumètres si la page Outputs doit rester ouverte.** B ajoute aussi `#pragma clang loop unroll_count(4)` devant la boucle des 128 trames qui lit `USB_STEM` dans `cfw_usb_mix`. Ne pas ignorer le retour USB à volume nul. Les départs d’effets, l’enregistrement et la détection du silence peuvent en dépendre. Cette variante ajoute deux notifications page fermée.
3. **Réduire le travail MIDI régulier avant de modifier la file.** A applique seulement `#pragma clang loop unroll_count(4)` à la boucle des 32 événements de `cfw_mfx_tick`. Le parcours reste ordonné. Les 12 [tests d’interruptions MIDI](../cfw/tests/midi_interrupt.py) passent sur cette copie Play+. Le bloc ajouté perd 136 octets libres avec A et 80 avec B. L’effet des changements de placement en mémoire reste à mesurer.
4. **Traiter les rafales séparément.** `later` peut examiner jusqu’à 8 × 32 cases par note quand la file est pleine. Avant de raccourcir ce traitement, tester une libération concurrente de cases et les files fragmentées. Une fin de note ordinaire traverse ici trois sections protégées, dont les comptes Play+ sont 296 pour l’historique, 173 pour les accords et 59 pour les fins différées. Un cache de places libres mal synchronisé peut laisser une note tenue.

La revue croisée avec Claude Fable (effort élevé) a conduit à vérifier le code machine Play+. Clang sort déjà `fld(c, ECHO_COUNT)` de la boucle dans `play`. Dans cette construction, le champ `ch` est écrit en dernier pour chaque événement. Cela ne garantit pas que l’attaque et sa fin soient publiées ensemble si deux contextes interviennent.

## Ce qu’il faut préserver

- [Pulses](../cfw/src/jam.c) prépare jusqu’à 64 positions au geste du musicien. Le séquenceur consulte une table. Conserve cette séparation et le verrou qui protège la mise à jour de la table. Cycles doit avancer au premier pas, même s’il est vide.
- Si l’écran ralentit, mesure séparément le [clavier isométrique](../cfw/src/iso.c). Ses 128 pads utilisent seulement 37 rangs de gamme possibles, de 0 à 15 + 7 × 3. Une table temporaire pourrait éviter les recherches répétées lors du rafraîchissement. Il faudrait la recalculer au changement de piste, de gamme, de tonique ou de note de départ. Cette hypothèse reste à tester.
- [Loop](../cfw/src/jam_loop.c) autorise par bloc deux attaques sur chaque sortie MIDI externe et quatre sur les synthés. Ce plafond local ne limite pas les autres effets ni les fins de notes. Préserve l’ordre des paires et la libération au Stop. Évite de mettre les appels aux pilotes sous masque.
- Play+ et RT ont un Cortex-M7. Leurs chemins USB diffèrent, avec 28 et 22 canaux respectivement. La K66 utilise un Cortex-M4, un flux USB stéréo et une zone fixe pour l’état MIDI FX. Les marges du bloc ajouté sont de 7 756, 6 200 et 9 588 octets. La RAM, la pile et les zones imposées du filtre et de la réverbération ont chacune leurs propres limites.
- Sur Play+, la mesure de développement `audio_render` commence après `fw_usb_push` et finit avant `cfw_usb_mix` dans [hooks.c](../cfw/src/hooks.c). Pour qualifier une variante, mesure aussi le délai de l’interruption entière et le plus long intervalle entre blocs. Compare à projet, tempo et connexions identiques. Vérifie les attaques, les fins de note, le rendu audio et le comportement pendant les lectures de carte.

## Reproduire

Depuis la racine, installe les [dépendances](DEVELOPING.md), puis exécute ce script avec les deux firmwares officiels locaux. Il conserve les images et leurs fichiers de symboles dans un dossier temporaire et lance chaque profil sur une carte virtuelle distincte. Ces mesures utilisent les sources du firmware à la révision `f1f97d3`, Apple Clang 17.0.0 et `-Oz`. Une autre version du compilateur peut changer les résultats.

```sh
(
set -e
unset VPLAY_DIR VPLAY_DROP_APPENDED CFW_MEASURE CFW_TEST
export CC=clang CFW_RELEASE=1
work=$(mktemp -d)
python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out "$work/plus"
python3 cfw/tools/build.py cfw/targets/play-1.6.0-k66/target.json --out "$work/play"
for profile in playplus-1.3.0 play-1.6.0-rt play-1.6.0-k66; do
    image="$work/play/PolyendPlay_FreePlay.ppf"
    if [ "$profile" = playplus-1.3.0 ]; then
        image="$work/plus/PlayPlus_FreePlay.ppf"
    fi
    VPLAY_PROFILE="$profile" python3 cfw/tests/vdev_jam_cost.py "$image"
done
)
```
