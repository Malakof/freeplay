# Après J18 · Trois raffinements pour le jeu en direct

> Ces résultats et propositions concernent J18. [Correction MIDI, mesures et essais de J19](jam-j19.fr.md).

[English](jam-refinements.en.md) · [Guide J18](jam-j18.fr.md) · [Feuille de route](jam-roadmap.fr.md) · [Essais](jam-tests.fr.md)

**Propositions pour Play+ et les deux Play, absentes de J18.** Après une revue indépendante de Fable et une vérification du code, **On Fill** arrive en tête. Prépare une transition pendant que le rythme d’origine joue, puis lance-la du bout du doigt.

## 1. Déclencher Pulses le temps d’un Fill

Choisis **Jam → Pulse Tools → On Fill**. Sur 16 pas, place une grosse caisse au premier, sélectionne la piste entière et tourne **Shift + Track Length** de quatre crans à droite. Les pads montrent les cinq frappes préparées. Seule la grosse caisse d’origine joue.

Sans tenir de pas, maintiens **Shift**, touche **Chance** sans tourner, puis lâche Shift. Tant que tu touches Chance, tu entends **1, 5, 8, 11, 14**. Lâche Chance et le séquenceur retrouve le motif d’origine dès le prochain pas, sans repartir au début. **Move à gauche avec Shift** abandonne la préparation.

Dans [`cfw_pulse_source`](../cfw/src/jam.c), le [Fill de J16](jam-j16.fr.md) choisit entre le pas d’origine et la répartition déjà calculée. Les protections et Rotate restent utilisables. **On** garde la préécoute continue. Attention, une condition **No Fill** copiée depuis la frappe d’origine peut rendre le roulement muet. Vérifier les fins de notes en relâchant pendant une note longue, puis avec écho et Strum.

## 2. Faire répondre la basse en miroir

Sur [une ligne MIDI](jam-j17.fr.md), choisis **Advance → Hits Mirror**, **Groove → Push 3** et **Phrase → Rise 5**. Joue cinq fois la note 60 en do majeur, à vélocité 80. Compare deux départs après Stop, le second avec Chance maintenu comme ci-dessus.

| | Hauteurs MIDI | Vélocités |
|---|---|---|
| Libre | 60, 62, 64, 59, 60 | 104, 68, 80, 104, 68 |
| Fill tenu | 60, 59, 57, 62, 60 | 56, 92, 80, 56, 92 |

En cours de phrase, le geste inverse les écarts à partir de la prochaine attaque, sans remettre le compteur à zéro. `cfw_jam_trigger` lit Fill une fois par pas et `cfw_line_param` inverse les accents et les degrés. **Grid** et **Hits** restent inchangés. Comme en Hits, aucun nouvel affichage de phase. Tester un accord, un silence, Stop et la libération de la hauteur réellement émise. Si tu actives aussi On Fill, le même geste commande les deux effets et les conditions J16.

## 3. Confirmer une seule fois avec Repeat

Après avoir armé une variation vide avec **Shift + Move**, tourne **Shift + Repeat** à droite. Le premier cran enregistre. Les suivants sont ignorés jusqu’à ce que tu lâches Repeat. Dans J18, [un deuxième cran peut rouvrir la préécoute](jam-j18.fr.md). Un bit libre de `pulse.touched` suffit pour reconnaître le même contact. Vérifier deux crans rapides, une nouvelle prise, puis **Shift + Back** et l’intégrité de l’original.

## Place mesurée

Les trois prototypes ont été compilés séparément puis ensemble, hors dépôt, depuis [J18 d112a3b](https://github.com/Malakof/freeplay/commit/d112a3b91a256642e048c37dd7d39f4eb8893437) avec Apple Clang 17, `-Oz` et `CFW_RELEASE=1`. Les valeurs indiquent les octets après édition de liens. Les marges de départ sont identiques sur [J18 f1f97d3](https://github.com/Malakof/freeplay/commit/f1f97d3d6e17164773a110a05784b58ec4a06272).

| Flash | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| On Fill | +22 | +20 | +16 |
| Hits Mirror | +62 | +64 | +68 |
| Repeat | +74 | +60 | +64 |
| **Les trois ensemble** | **+154** | **+144** | **+148** |
| Libre avant ajout dans les cinq zones de polices utilisées par Jam | 151 352 | 132 114 | 85 142 |
| Libre dans le bloc ajouté, inchangé | 7 756 | 6 200 | 9 588 |

Les ajouts tiennent dans les zones libérées par la compression des polices. Ces cinq zones sont discontinues. [`struct jam`](../cfw/src/jam.h) reste à 4 072 octets sur 4 120. Aucun champ de projet, écran, temporisateur ou message de contrôle MIDI supplémentaire. Les frappes de Pulses peuvent augmenter le nombre de notes émises.

Les essais de fonctions ARM avec état simulé ont vérifié sur les trois profils le choix 1 → 5 → 1, les deux sens du miroir sur 210 positions et le verrou de contact de Repeat. Les neuf essais complémentaires de grille virtuelle des prototypes ont été interrompus avant la fin et sont exclus de ce bilan. Latence, charge audio, débit Jack et USB et gestes sur machine restent à mesurer.

## Deux autres pistes, coûts estimés

- **Pulse Tools → Follow** sur les trois profils. Avec do, mi, sol aux pas 1, 5, 9 et six frappes, jouer **do, do, mi, sol, sol, sol** aux pas 1, 4, 7, 9, 12, 15. Dans `distribute`, mémoriser le dernier pas d’origine jouable et libre avant de redistribuer. Avant le premier, garder la source habituelle. Tester les protections, les conditions copiées et les pas sans note. Environ 30 à 100 octets de flash pour le choix et la branche dans la boucle existante, sans état durable.
- **[Beat](beat-slicer.md) sur Play+**. Dans la préécoute, un cran de **Sample Start** passerait au prochain découpage différent. L’encodeur garderait les 16 niveaux et Shift + encodeur le zoom. Avec quatre pics internes de 30 000, 29 000, 12 000 et 2 500, [`beat_pick`](../cfw/src/beat.c) donne 3, 4 puis 5 tranches aux niveaux 1, 7 et 13. Vérifier jusqu’à 15 niveaux par geste, chacun sur 31 pics au plus, sans relire le son. Compter 60 à 160 octets de flash pour la boucle et ses bornes. Tester le silence, les deux sens, Cancel et la protection de 500 ms avant Apply.
