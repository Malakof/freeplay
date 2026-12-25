# J11 · Options de jam et charge audio

[English](jam-j11.en.md) · [Feuille de route](jam-roadmap.fr.md)

Ouvre **Menu → Jam**. Clique sur la ligne à modifier, tourne l’encodeur, puis clique de nouveau. Ces réglages restent actifs pendant la session. Un redémarrage rétablit les valeurs par défaut.

- **Perform FX → Creative** conserve les pads MIDI Echo, CC-Motion et Loop. **Classic** rend ces trois groupes aux effets Polyend. Pour basculer, relâche les pads. Une scène en cours est annulée à la sortie de Perform.
- **Keep Selection → On** conserve les pistes entières entre la grille et Perform. **Off** laisse la sélection suivre le comportement d’origine.
- **Audio CPU → On** remplace le numéro de motif dans le bandeau par la part moyenne du temps disponible que prend le traitement audio. La mesure utilise les compteurs du moteur sur environ une seconde, à raison de 128 échantillons par bloc. À 50 %, le moteur a utilisé environ 1,45 ms sur 2,90 ms. Deux tirets indiquent qu’une mesure fiable manque. Par défaut, l’affichage est désactivé.

Le compteur ne mesure ni les pointes isolées, ni le travail de l’écran et de la carte SD hors traitement audio. Même une moyenne faible peut cacher un décrochage. En émulation, les durées sont artificielles. Le test injecte une moyenne connue pour vérifier le calcul.

## Où trouver les LFO ?

La matrice générale **Menu → LFO / Matrix** affecte les quatre LFO aux huit pistes de samples. Sur Play+, ouvre **PATCH** depuis la piste de synthé. VAP et WTFM proposent deux LFO dans SHAPE et une matrice accessible avec la touche du bas. Les pages MOD de FAT et ACD et la page SHAPE de DIRT dépendent du moteur. Ces paramètres appartiennent au patch. Pour piloter un synthé externe, voir [CC-Motion](jam-j8.fr.md).

Les palettes d’envyu renforcent la distinction rouge/vert ou bleu/jaune sur les LED. Le mode [Norns](https://github.com/envyuu/play-envyu/tree/f82b95f/fw/norns) transforme les pads en grille de contrôle et les potentiomètres en commandes d’un appareil monome norns séparé. Ces deux fonctions restent à étudier.
