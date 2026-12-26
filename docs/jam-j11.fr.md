# J11 · Options de jam et charge audio

> **J19 · Sur Play+ et Play RT, ne te fie pas à Audio CPU.** En émulation, le compteur du moteur additionne les horodatages de début des blocs. Le bandeau peut afficher `CPU --` ou un pourcentage trompeur. Sur K66, la moyenne masque les pics. [J19](jam-j19.fr.md#cpu)

[English](jam-j11.en.md) · [Feuille de route](jam-roadmap.fr.md)

Ouvre **Menu → Jam**. Clique sur la ligne à modifier, tourne l’encodeur, puis clique de nouveau. Ces réglages restent actifs pendant la session. Un redémarrage rétablit les valeurs par défaut.

- **Perform FX → Creative** conserve les pads MIDI Echo, CC-Motion et Loop. **Classic** rend ces trois groupes aux effets Polyend. Pour basculer, relâche les pads. Une scène en cours est annulée à la sortie de Perform.
- **Keep Selection → On** conserve les pistes entières entre la grille et Perform. **Off** laisse la sélection suivre le comportement d’origine.
- Sur **J19**, **Audio CPU → On** remplace le numéro de motif dans le bandeau par la part moyenne du temps disponible que prend le traitement audio. La mesure utilise les compteurs du moteur sur environ une seconde, à raison de 128 échantillons par bloc. Une moyenne fiable de 50 % correspond à environ 1,45 ms sur 2,90 ms. Deux tirets indiquent qu’une mesure fiable manque. Par défaut, l’affichage est désactivé.

Le compteur ne mesure ni les pointes isolées, ni le travail de l’écran et de la carte SD hors traitement audio. Même une moyenne faible peut cacher un décrochage. En émulation, les durées sont artificielles. Le test injecte une moyenne connue pour vérifier le calcul.

Dans **A01 (J43a)**, [Audio CPU](jam-audio-cpu.fr.md) se trouve entre **Pulse Tools** et **LED palette**. Choisis **Average** pour la moyenne, **Peak** pour le pic, **Overruns** pour les blocs en retard ou **Echo Loss** pour les répétitions MIDI rejetées. **Off** rétablit le numéro du motif.

## Où trouver les LFO ?

Les quatre LFO de **Menu → LFO / Matrix** ciblent les huit pistes de samples. Pour agir sur un synthé Play+, sélectionne sa piste, reviens à l’accueil et appuie sur **PATCH** avec la touche du bas.

**Essai sur VAP**

1. Tourne l’encodeur jusqu’à **SHAPE**. Règle la vitesse et la forme de LFO 1.
2. Appuie sur **MATRIX** avec la touche du bas. Sur la rangée inférieure, tourne **Source** (quatrième potentiomètre) jusqu’à **LFO 1**.
3. Tourne **Cutoff**, premier potentiomètre de la deuxième rangée. La liaison occupe un des six emplacements du patch.
4. Passe à **LFO 2** pour ajouter une autre modulation. Pour supprimer seulement la liaison de la source affichée, maintiens **Shift** et touche **Cutoff**.

WTFM propose aussi deux LFO et une matrice. Sur FAT et ACD, regarde **MOD**. Sur DIRT, regarde **SHAPE**. Les destinations dépendent du moteur. PERC organise ses pages par voix de percussion. Pour un synthé externe, voir [CC-Motion](jam-j8.fr.md).

Les palettes d’envyu renforcent la distinction rouge/vert ou bleu/jaune sur les LED. Le mode [Norns](https://github.com/envyuu/play-envyu/tree/f82b95f/fw/norns) transforme les pads en grille de contrôle et les potentiomètres en commandes d’un appareil monome norns séparé. Dans A01, les [palettes Jam](jam-j24.fr.md) s’appliquent aux repères Jam. Le mode Norns reste à étudier.

| VAP · SHAPE | LFO 1 → Cutoff | LFO 2 → Cutoff |
|---|---|---|
| [![VAP SHAPE](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-shape.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-shape.png) | [![LFO 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-lfo1.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-lfo1.png) | [![LFO 2](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-lfo2.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/synth-lfo2.png) |

Charge simulée pour le test du bandeau

[![CPU 50%](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/cpu-sim.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@56d2ec3ef6d35c8590bd3c12518b65be8e2c689d/screens/jam/cpu-sim.png)
