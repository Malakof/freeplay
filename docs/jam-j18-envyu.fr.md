# Ce qu’envyu apporterait encore à la Play+

[English](jam-j18-envyu.en.md) · [Feuille de route](jam-roadmap.fr.md) · [Essais](jam-tests.fr.md)

Pour une session MIDI, je commencerais par les **palettes lisibles** et la **modulation unipolaire**. Pour enchaîner des variations de batterie, je choisirais **Fixed**. Pour transformer le son, **Granular** est l’ajout le plus distinctif. Sa charge audio devra être mesurée avant de généraliser son usage.

Comparaison du fork J18 avec [envyu 0.3.0-beta](https://github.com/envyuu/play-envyu/tree/f82b95f), son [historique](https://github.com/envyuu/play-envyu/blob/f82b95f/CHANGELOG.md) et la [Play+ 1.3.0](https://polyend.com/downloads/play-plus-downloads/). Les priorités reflètent le jeu en direct sur Play+. Envyu cible la Play Rev A K66. Son fichier ne convient pas à la Play+.

## Les ajouts qui changeraient le jeu

| Ajout | Intérêt concret sur Play+ | Coût et premier essai |
|---|---|---|
| Palettes accessibles et repères de moteur | Très élevé sur scène. Différencier une frappe protégée, une sélection et une piste muette sans dépendre d’un couple rouge/vert ou bleu/jaune. Les couleurs de piste de FreePlay et les témoins J6 ne couvrent pas toute la grille. | Faible à moyen. Tester deux palettes avec plusieurs intensités sous l’éclairage réel, y compris les pads de J17 et J18. |
| LFO unipolaire, Drift et affectation rapide | Élevé. Ouvrir un filtre à partir du réglage courant sans descendre en dessous. Faire dériver doucement une texture. | Faible à moyen. Préserver les anciens projets et les raccourcis Shift. Commencer par une option de polarité. |
| Fixed | Élevé. Remplacer la caisse claire sur toute une piste en plein jam, y compris sur les futurs pas, sans perdre les vélocités et les décalages de J18. | Moyen. Prévisualiser le remplacement, protéger les changements de sample voulus et prévoir Undo. |
| Huit LFO et affectation par piste | Moyen à élevé pour de longues évolutions. Quatre sources communes existent déjà, chacune avec des profondeurs distinctes par piste et destination. Huit permettraient plus de vitesses indépendantes. | Moyen à élevé. Mesurer huit pistes, conserver les quatre anciens réglages et chiffrer la mémoire. L’extension de la matrice aux macros de synthés et aux CC serait une idée propre au fork. |
| Granular | Très élevé pour les textures. Transformer une voix ou un accord court en nappe que l’on peut déplacer pendant qu’une ligne MIDI tourne. | Très élevé. Une piste, un petit échantillon résident, un plafond de grains, puis mesures avec streaming, effets et MIDI. |
| Filtres Notch, Ladder, MS‑20, Vowel | Moyen à élevé. Creuser une bande dans un break ou créer un formant sur une boucle. FreePlay couvre déjà les passes bas, haut et bande, le mode bipolaire et les pentes 12/24 dB. | Élevé. Commencer par Notch. Comparer les niveaux, la résonance et les pics de charge sur huit pistes. |

## Batterie, contrôleurs et ergonomie

- **DS en temps réel** a un intérêt plus ciblé sur Play+ grâce à PERC. DS proposerait une autre synthèse sur les pistes de samples, avec mutation et rappel par projet. Ses huit modèles sont Kick, Kick 2, Snare, Snare 2, Hat, Clap, Cowbell et Tom. Le [générateur de kit J1](jam-j1.fr.md) fournit des sons rendus sur ordinateur. Pour juger la valeur du moteur embarqué, comparer Kick et Snare à PERC sur une même grille avant de porter les six autres et la gestion de bibliothèque.
- **Norns Mode** serait très utile avec un monome norns équipé de [play-norns](https://github.com/envyuu/play-norns). La Play+ servirait de grille et de commandes pour les scripts. Sans norns, ce mode n’apporte pas de nouveau séquenceur autonome. Vérifier la libération des notes et la restitution des pads à la sortie.
- **Menus à onglets, réglages par projet et raccourcis** auraient un intérêt croissant avec le nombre d’options Jam. Priorité au rappel explicite des réglages et au retour à un état neutre lors d’un changement de morceau. Les pages graphiques de FreePlay existent déjà.
- **USB** a un intérêt complémentaire pour certains routages et pour Windows. Tester séparément les sorties pré/post-fader, le retour d’effets et les appareils audio séparés. La Play+ dispose déjà du stockage et de l’audio multipiste USB. Le fork gère le niveau, la réverbération, le délai et la prise USB avec attente de signal et pause sur silence. Les correctifs de démarrage et le transfert de firmware propres à envyu nécessiteraient une étude par carte.

## Ce qui existe déjà et les limites qui comptent

- Les [variations génératives](jam-j5.fr.md) couvrent entre autres le mouvement mélodique, les accents et le placement. Call & Response, Octave Jump, Note Length, Swap, Scatter et Thin Out sont disponibles. Les plages, banques et gestes varient selon le mode. Les [effets Perform](jam-j7.fr.md) comprennent Echo, CC Motion et Loop, avec des limites de voix et d’historique.
- Le [découpage automatique](beat-slicer.md) repère les attaques sur Play+ avec 32 tranches au maximum. Il exige moins de 256 Kio de PCM résident. À 44,1 kHz, une boucle stéréo de deux secondes dépasse la limite. Le découpage manuel reste disponible jusqu’à 64 tranches. Étendre l’analyse aux longues boucles aurait plus d’intérêt pour cette Play+ que de porter le détecteur sur une autre carte.
- Les [LFO des synthés](jam-j11.fr.md) dépendent du moteur. VAP et WTFM ont leurs propres modulations. Pour une machine externe, [CC Motion](jam-j8.fr.md) envoie des mouvements de contrôleurs. La matrice à quatre LFO concerne les samples.
- L’indicateur de charge J11 suit la moyenne audio. Une moyenne faible ne permet pas d’exclure des pics, une interruption MIDI tardive ou un blocage de la carte. La priorité avant les nouveaux moteurs reste de mesurer ces cas sur machine.
