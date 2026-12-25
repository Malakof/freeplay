# J2 · Variations mélodiques et rythmiques

[English](jam-j2.en.md) · [J4 · Swap Steps, Scatter Steps, In Scale+](jam-j4.fr.md)

La [révision J2](https://github.com/Malakof/freeplay/tree/2be8c758aca6957e501f587a70bf29f9824b8ec2) ajoute six fonctions d’[envyu](https://github.com/envyuu/play-envyu/tree/f82b95f) sur **Play+ 1.3.0 et Play 1.6.0**, révisions RT1062 et K66. Elle inclut aussi [Call & Response et les correctifs MIDI de J1](jam-j1.fr.md). Beat Slicer reste propre à la Play+. Les essais sont faits sur les firmwares émulés. Il n’existe pas de version J2 publiée pour installation.

## Essayer sur une phrase

Programmer quelques notes espacées, resélectionner la piste après la saisie des pas, puis lancer la lecture. Sur la page **Randomize**, la rangée du bas choisit le type et celle du haut règle son effet. Ramener le réglage à zéro pour retrouver la phrase initiale. La touche **Save** applique la variation au motif. Quitter la page avec **Back**, puis faire **Shift + Back** une fois pour annuler.

| In Scale | Note Length |
|---|---|
| [![Variation dans la gamme de la piste](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/in-scale.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/in-scale.png) | [![Variation des durées sur MIDI 1](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length.png) |

- **In Scale** s’applique aux pistes de samples et MIDI. Le pourcentage donne la probabilité de remplacer chaque hauteur par une autre note de la gamme, dans un rayon d’une octave. Deux pistes peuvent employer des gammes et des toniques différentes. Avec Chromatic, les douze demi-tons restent disponibles. Le portage conserve ce réglage chromatique. Dans ce cas, envyu utilise la gamme majeure.
- **Note Length** fait varier les durées des notes MIDI. À 100 %, l’écart aléatoire va de −1 à +8 pas. La durée reste comprise entre 1 unité et 64 pas. À 50 %, chaque écart est divisé par deux. À la vitesse normale, un pas vaut 60 unités et une noire en vaut 240. Sur une piste de samples, le même emplacement sert au panoramique. Le type est donc masqué et l’écriture est protégée dans le moteur.
- **Call & Response** reprend la première moitié de la phrase en variant la fin. Pour conserver un résultat, l’appliquer avant de passer au type suivant.

Ces trois types préservent les pas vides, les pas « No Note » et ceux qui contiennent uniquement des verrouillages. Sur une boîte à rythmes MIDI qui attribue un instrument différent à chaque hauteur, commencer par **Note Length** si l’on veut conserver les mêmes percussions.

## Jouer les arpèges

Sur une piste MIDI, ouvrir **Repeat**, puis **Shift + touche supérieure gauche**. Activer ARP et choisir la ligne Mode avec l’encodeur. Cliquer pour l’éditer. Sur la ligne Rate, **1/2** joue une note toutes les deux noires. Les six vitesses historiques gardent leurs numéros.

| Mode | Sur quatre notes tenues, du grave à l’aigu |
|---|---|
| Converge | 1 → 4 → 2 → 3, des extrémités vers le centre |
| Diverge | 2 → 3 → 1 → 4, du centre vers les extrémités |
| Pinky | 1 → 4 → 2 → 4 → 3 → 4, rappel de la plus haute note |

| Converge à la blanche | Diverge | Pinky |
|---|---|---|
| [![Converge à la cadence 1/2](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/half-note.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/half-note.png) | [![Diverge](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/diverge.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/diverge.png) | [![Pinky](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/pinky.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/pinky.png) |

L’éditeur affiche « Conver. » pour Converge. Maintenir Shift sur la page Repeat pour voir les résumés.

| Conv | Div | Pinky |
|---|---|---|
| [![Converge sur quatre octaves](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-conv.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-conv.png) | [![Diverge sur quatre octaves](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-div.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-div.png) | [![Pinky sur quatre octaves](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-pinky.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/summary-pinky.png) |

### Revenir à un firmware antérieur

J2 sait lire les réglages historiques. Les nouveaux modes utilisent un bit auparavant libre (bit 29). Si un ancien firmware modifie le mode sans effacer ce bit, le prochain chargement dans J2 peut donner un arpège différent. **Avant de changer de version, garder une copie du projet J2.** Sur la copie destinée à l’ancienne version, remettre chaque canal concerné sur Up avec une cadence de 1/4 ou plus rapide, puis enregistrer depuis J2.

## Fiabilité

L’[accueil MIDI](https://github.com/sloppyjoo/freeplay/issues/10) affichait 1.00 pour une durée de 4.00 pas. Le correctif reprend l’unité et l’arrondi de l’éditeur. Il ne modifie ni les données enregistrées ni les événements MIDI. La jauge de 16 segments couvre toujours 64 pas.

| Même note sur l’accueil | Même note dans l’éditeur |
|---|---|
| [![LENGTH affiche 7.63](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length-home.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length-home.png) | [![NOTE LENGTH affiche 7.63](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length-page.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/jam/note-length-page.png) |

- [Octave Jump](https://github.com/sloppyjoo/freeplay/issues/9) pouvait ajouter une note à un pas silencieux, en retirer une autre et déplacer une hauteur de quatre demi-tons au lieu d’une octave. Le correctif conserve les silences et les verrouillages. Il essaie l’octave opposée en limite de registre. La reproduction sur Jack virtuel a confirmé que les notes restent sur les bons pas.
- La recherche du second pas dans Mirror est désormais bornée à 64 positions, même si la sélection change. C’est une précaution. Aucun gel n’a été observé pour ce cas.
- **Thin Out avec préécoute des pads**, le déplacement de pas complets et le synthé de batterie en direct restent hors de J2. Thin Out demande de coordonner la préécoute du déclenchement, les voyants et l’annulation sans modifier les données pendant la lecture.

## Essais et capacité

Les essais utilisent le code ARM des trois firmwares dans le banc de test virtuel de FreePlay. Les six captures des nouveaux réglages sont identiques avant et après le correctif d’affichage de la durée.

| Contrôle | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Tests intégrés à la compilation | 7/7 | 7/7 | 9/9 |
| Effets MIDI, dont relâchement et arrêt | 33/33 | 20/20 | 20/20 |
| Comparaison audio au firmware officiel | 2/2 | 2/2 | 2/2 |
| Éditeur ARP, sauvegarde automatique et redémarrage | 3/3 | 3/3 | 3/3 |
| Randomize, banque de samples | 28/28 | 28/28 | 28/28 |
| In Scale, Note Length, Octave Jump et panneau ARP | 26/26 | 26/26 | 26/26 |
| Call & Response | 26/26 | 26/26 | 24/24 |
| Accueil et éditeur, durées de 1 à 3 840 unités | 9/9 | 9/9 | 9/9 |
| Jack, durée de la note avant variation, en préécoute, après Apply, en blocs audio | 172 / 328 / 329 | 172 / 328 / 328 | 172 / 328 / 328 |
| Bloc ajouté par FreePlay, en octets | 143 360 | 65 536 | 71 936 |
| Marge avant remplissage, en octets | **10 260** | **8 624** | **11 128** |

Le test de redémarrage passe par le gestionnaire de commandes de l’éditeur pour régler sept canaux avec les quatre anciens modes et les trois nouveaux. Il lit le fichier `/workspace/cfwMod` de la carte SD virtuelle, redémarre le firmware sur la même carte et compare les sept réglages bit à bit. Ce scénario couvre la sauvegarde automatique des canaux MIDI. La réouverture d’anciens projets et les réglages propres aux synthés internes restent à tester.

Les deux séquences audio de référence, avec et sans verrouillages par pas, produisent les mêmes échantillons que le firmware officiel de chaque carte sur toute la portion comparée. Ces essais utilisent le moteur d’origine sans variation active.

Sur Play+, le Beat Slicer (24/24), les vues MIDI (12/12), la page Firmware (11/11), le démarrage sans extension (2/2) et la comparaison MIDI avec le firmware officiel (2/2) passent. Les 24 messages de notes sont identiques, au même bloc audio. Les 16 messages de fin des notes envoyés par Stop commencent un bloc plus tard, dans la tolérance de deux blocs du test.

Le budget dépend de la carte. Il correspond aux limites du bloc ajouté par FreePlay. La mémoire vive et le reste de la flash se mesurent séparément. Après [déplacement des icônes](jam-j1.fr.md#espace-disponible), la Play+ garde 8 452 octets de plus que dans la version Beat seule. Un bloc témoin de 36 Kio tient en plus dans l’espace récupéré sur les polices pour chaque profil J2. Ce test vérifie le placement de données constantes. Il ne garantit aucune capacité de calcul en temps réel.

La mesure de durée utilise 120 BPM, un bloc de 128 échantillons à 44,1 kHz, une note de 240 unités et une variation à 458. Les deux contrôles supplémentaires de Call & Response sur RT et Play+ vérifient le repli sans extension. Neuf tests ARM ciblés sur Play+ couvrent aussi les interruptions, les anciens réglages, les sept cadences, la fin des notes et les 343 transitions entre modes et cadences. La préécoute de durée sur les synthés internes, la latence avec plusieurs appareils MIDI, les sessions longues et la procédure de mise à jour restent à vérifier sur matériel.

Empreintes SHA-256 des fichiers utilisés pour ces essais, avec Apple Clang 17 en mode release.

- Play+ 1.3.0 · `aaf583be48bd387e32d0a5a21b11f1335a101791b4c0e227c044cdbdc1e70c47`
- Play 1.6.0, les deux révisions dans le même fichier · `6cd43453061f24ff7074487295714744b12171cbfccb72ee72522195b2847389`

Pour reproduire les contrôles, reprendre les [commandes de construction](jam-j1.fr.md#contrôles-sur-firmware-émulé) sur cette branche en choisissant un nouveau répertoire de sortie. Utiliser un dossier virtuel neuf par image et par profil. Les suites sont dans `cfw/tests`, notamment `vdev_generative.py`, `vdev_arp_restart.py`, `vdev_length.py`, `vdev_note_display.py`, `vdev_rnd.py`, `vdev_response.py`, `vdev_midifx.py` et, pour Play+, `midi_interrupt.py`.
