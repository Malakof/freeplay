# J27 · Relancer un LFO à chaque frappe

[English](jam-j27.en.md) · [Guide](../README.fr.md) · [Polarité](jam-j23.fr.md) · [Audio CPU](jam-audio-cpu.fr.md) · [Suivi](jam-campagne.fr.md)

**Prototype pour Play+ 1.3.0 et Play 1.6.0 (RT et K66).** Avec **TRG**, le filtre d’une grosse caisse peut repartir au même point à chaque frappe pendant qu’une basse suit le même LFO sans interruption. Le choix se fait par LFO et par piste de samples. La bêta J19 et le kit J24M ne proposent pas cette fonction.

[![LFO TRG sur la piste 1 · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1537f813d84de1961b383277285bca91ad71920a/screens/jam/lfo-trg.png)](../screens/jam/lfo-trg.png)

## Essayer avec deux pistes

1. Dans une copie du projet, place une grosse caisse avec une longue résonance aux pas 1, 6 et 12 de la piste 1. Sur la piste 2, place une basse tenue. Règle leurs filtres passe-bas à mi-course.
2. Dans **Menu → LFO**, choisis **LFO 1** avec la touche du haut. Règle **Sine**, une vitesse lente, **DEPTH 100 %**, **POL Uni** et **RETRG Off**. Pour modifier une case, clique sur l’encodeur, tourne puis clique à nouveau.
3. Maintiens le pad tout à droite de la piste 1 et touche celui de la piste 2. Relâche les pads. Maintiens **MAP**, touche **Filter** et relâche le potentiomètre. Une liaison neuve commence à +50. Relâche **MAP**. Les deux filtres suivent maintenant le même cycle.
4. Appuie sur le seul pad de sélection de la piste 1. Dans la vue **LFO**, place le curseur sur **RETRG**, la cinquième case. Maintiens **Shift** et clique sur l’encodeur. La case indique **TRG**. Dans **Matrix**, ce même geste efface une liaison.
5. Lance la lecture. À chaque frappe, le filtre de la grosse caisse doit repartir du minimum de la courbe unipolaire. La basse doit continuer son mouvement. Le point sur la courbe montre le cycle commun. Pour écouter de nouveau les deux pistes synchronisées, refais **Shift + clic** sur **RETRG** pour la piste 1.

## Lire RETRG

Un clic simple ouvre le réglage commun **Off / Play**. Un autre clic referme la case et réaffiche l’état de la sélection.

| Affichage | Comportement |
|---|---|
| **Off** | Le cycle commun avance librement. |
| **Play** | Le cycle commun repart au démarrage de la lecture. |
| **TRG** | Les pistes sélectionnées repartent chacune sur leurs propres attaques. Le cycle commun reste libre. |
| **P+T** | **Play** relance le cycle commun. Chaque piste avec TRG actif conserve sa phase locale jusqu’à sa prochaine attaque. |
| **Mix** | Une partie de la sélection utilise TRG. **Shift + clic** l’active pour toute la sélection. Répète le geste pour le retirer de toutes ces pistes. |

**Shift + pad de sélection** choisit les huit pistes audio. Le projet conserve les choix TRG. Pour retrouver les réglages de départ, désactive TRG sur les pistes concernées et remets **Off** ou **Play** comme avant. Pour retirer une liaison créée pendant l’essai, maintiens **MAP**, touche le potentiomètre puis relâche-le sans tourner.

## Ce qui repart à chaque frappe

- TRG relance toutes les liaisons continues du LFO sur la piste concernée. Cela inclut Volume, Pan, Note, Microtune, Filter, Resonance, Overdrive, Bit Depth, Delay et Reverb. La vitesse, la forme, la profondeur et la polarité restent communes.
- **Sample Start**, **Sample End**, **Attack** et **Decay** lisent la source commune au début de la note. Les modulations de vitesse entre LFO restent communes. Sans liaison continue, TRG peut s’afficher sans effet audible. Les pistes MIDI et les LFO de patch Play+ restent indépendants.
- La relance intervient à la prochaine mise à jour de la modulation. Plusieurs attaques sur une même piste avant cette mise à jour ne produisent qu’une relance. Avec **Rand** ou **Drift**, la valeur de départ peut changer à chaque frappe.

## Mesures en émulation

Sur J27-c, le [test ARM](../cfw/tests/test_j27_trg.py) a comparé deux voix sur 490 blocs par profil, avec sept formes et les deux polarités. La [façade virtuelle](../cfw/tests/vdev_trg.py) a vérifié l’activation et le retrait sur Play+ et RT. Sur les trois profils, un essai distinct a montré que **Drift** pouvait reprendre le compteur du projet précédent lors de la création d’un projet neuf avec J27-b. La correction J27-c ramène la première frappe au cycle 1 après Nouveau et Ouvrir. Chaque LFO a sa propre graine par piste. Le test vérifie aussi le redémarrage avec Play en cours de cycle et les pauses de 100 ms ou plus.

Sur J27-c, **Drift** pouvait sauter après 65 535 cycles sans nouvelle attaque, soit environ 23 minutes au réglage de vitesse 79. J27-d utilise un compteur de 32 bits. Le test vérifie les passages aux limites de 16 et 32 bits. Les pistes utilisent des points de départ différents dans la même suite pseudo-aléatoire.

Le tableau compte les instructions ARM observées par Unicorn pour les quatre lectures de cible de chacune des huit attaques simultanées, puis le passage des huit lecteurs dans le calcul de gain et de modulation. Le reste du traitement audio et le DMA sont exclus. Les quatre LFO **Drift** unipolaires modulent chacun les huit filtres à +10. Seul le nombre de couples LFO/piste avec TRG actif change entre les colonnes J27-d.

| Profil | J26-c | J27-d sans TRG | J27-d avec 1 TRG | J27-d avec 32 TRG |
|---|---:|---:|---:|---:|
| Play+ | 14 708 | 16 600 | 16 862 | 21 480 |
| Play RT | 15 231 | 17 097 | 17 374 | 22 265 |
| Play K66 | 15 239 | 17 105 | 17 382 | 22 273 |

La structure de modulation passe de 9 508 à 9 844 octets, soit 336 octets supplémentaires. Le banc couvre des routines isolées. La charge CPU réelle, la marge de pile et le respect des échéances restent à mesurer.

## Protocole sur machine à réaliser

1. Pour chaque profil, noter la carte, la version exacte, l’empreinte de l’image, le projet, le tempo et les sorties actives. Conserver une copie du projet. Enregistrer les deux pistes de l’exemple en séparant les panoramiques.
2. Comparer **Off**, **TRG**, **Play** et **P+T**. Essayer une frappe rejetée par Chance, deux frappes simultanées et une reprise après Stop avec la première grosse caisse décalée au pas 6. Vérifier que la basse ne repart pas au rythme de la grosse caisse. Contrôler le premier bloc de chaque attaque et écouter les clics.
3. Tester **Mix**, changer de motif, sauvegarder et rouvrir le projet. Contrôler chaque piste séparément. Créer ensuite un projet vide, rétablir les mêmes réglages de Drift et comparer sa première attaque à celle d’un démarrage à froid.
4. Reproduire les trois charges J27 du tableau pendant une minute chacune. Avant chaque passage, remettre [Audio CPU](jam-audio-cpu.fr.md) sur **Off**, puis **Average**. Relever **Average**, **Peak** et **Overruns** sans repasser par **Off**. Un bloc de 128 trames à 44,1 kHz dispose d’environ 2,90 ms. Mesurer aussi la durée totale de l’interruption audio et le plus grand intervalle entre deux blocs avec une sonde externe.
5. Refaire le passage le plus chargé avec le trafic MIDI Jack et USB, puis avec la lecture sur carte. Relever séparément les pertes d’écho et les fins de notes manquantes. En cas de décrochage, de dépassement ou de note bloquée, arrêter l’essai et consigner le premier geste qui reproduit le défaut.
