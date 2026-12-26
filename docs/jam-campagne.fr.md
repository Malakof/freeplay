# FreePlay Jam · Suivi après J19

[Feuille de route](jam-roadmap.fr.md) · [Roadmap](jam-roadmap.en.md) · [Référence J19](jam-j19.fr.md) · [Bêta 1](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1)

La branche de développement part de `ed6a426`, avec les galeries corrigées après la publication de `f2da5de`. La bêta J19 garde le même code que `723df04`. Chaque lot reste expérimental jusqu’aux essais sur la carte correspondante. Le verdict musical se consigne séparément.

La [revue d’intégration](jam-integration.fr.md) précise les gestes à conserver, les dépendances et la première adaptation utile à chaque module. La [priorisation bilingue](jam-roadmap.fr.md#priorités-par-lot) couvre les 62 lignes J20 à J80 avec J24M. Les priorités portent sur la prochaine tranche ou sa validation. Les contrôles plus larges décrivent la cible à terme. Les [fiches ergonomiques](jam-ergonomie-live.fr.md#tranches) distinguent les essais isolés et les développements prévus.

États possibles — Absorbé · À étudier · Conception validée · Prototype · Implémenté · Testé sur les trois profils · Validation matérielle requise · Validé sur matériel · Bloqué avec justification.

| Lot | Priorité | Fonction | État | Contrôle déterminant |
|---|---|---|---|---|
| J19 | — | Référence | Testé sur les trois profils | Deux images identiques aux empreintes publiées, 23 contrôles ARM et 31 003 paires MIDI par profil en une heure simulée et 300 gestes de façade par profil (graine 1802) |
| J24M | P0 | Audio CPU, saturation MIDI, RAM et pile | Validation matérielle requise | Chronométrage synthétique sur les trois profils. Mesurer l’interruption complète, la pile et la dérive sur carte |
| J20 | P0 | Pulses On Fill | Implémenté | Une frappe, cinq frappes pendant Fill, retour au prochain pas. Conserver Rotate et les protections |
| J21 | P0 | Hits Mirror | Implémenté | Inversion sans perdre la phase après un accord ou un silence. Vérifier chaque fin de note |
| J22 | P0 | Repeat et Follow | Implémenté | Un contact, une écriture. Source précédente jouable, y compris si sa frappe est déplacée |
| J23 | P0 | LFO unipolaire et profondeur signée | Implémenté | Sinus, Drift, MAP et Retrig. Relire les anciennes affectations |
| J24 | P2 | Palettes accessibles | Prototype | [Fiche J24](slices/j24.fr.md) · Implémentée pour les repères Jam. La lisibilité sur appareil reste à vérifier. |
| J31 | P0 | Préécoute et placement, prérequis de J25 | Prototype | Initialiser les pads avant Play et après rechargement. Annuler PLACE, puis vérifier Undo |
| J25 | P0 | Slice Shuffle | Prototype | Préécoute stable et Undo unique des affectations, sans changer les pas ni les coupes |
| J26 | P0 | [Fixed Sample](jam-j26.fr.md) | Prototype | Pas existants et futurs, exceptions, préécoute, Undo et rappel |
| J27 | P0 | [LFO TRG](jam-j27.fr.md) | Prototype | Deux pistes, une source, une seule phase relancée |
| J28 | P1 | Temporary Control | À étudier | [Fiche J28](slices/j28.fr.md) · La branche de préparation change le libellé de version. Aucun facteur de durée testé. Accès bloqué par le contrôle de Shift. |
| J29 | P2 | LFO vers CC | À étudier | [Fiche J29](slices/j29.fr.md) · Extension reportée. Motion reste momentané, sur des contrôleurs et destinations connus. |
| J30 | P3 | LFO vers macros internes Play+ | À étudier | Une destination, puis autres moteurs. Tester verrous, patch, modulation interne et retour manuel |
| J32 | P0 | Undo des coupes et d’APPLY | Prototype | Restaurer ensemble les limites et les pas associés |
| J33 | P0 | Sensibilités Beat distinctes | Prototype | Parcours dans les deux sens sans relire le PCM, conserver les 16 niveaux et la garde de 500 ms |
| J34 | P2 | Beat progressif au-delà de 256 Kio | À étudier | [Fiche J34](slices/j34.fr.md) · Extension reportée. Beat sur sample résident reste disponible sur Play+. |
| J35 | P3 | Beat sur Play RT et K66 | À étudier | Comparer les coupes au même signal Play+ et mesurer le budget par carte |
| J36 | P3 | Streaming transposé | À étudier | Comparer les lectures manquantes au-delà de la note 105 sur plusieurs cartes |
| J37 | P3 | Loop Start, Loop End et fondu | À étudier | Raccords sans clic et rappel des points par projet |
| J38 | P4 | Banques de CC supplémentaires | À étudier | Aucun envoi au changement de banque, préserver les numéros verrouillés |
| J39 | P2 | Sélection à la prise Loop | À étudier | [Fiche J39](slices/j39.fr.md) · Essai de priorité à la sélection. La boucle courante reste une prise éphémère. |
| J40 | P3 | Historique MIDI étendu | À étudier | Dépasser 32 attaques sans perdre de fin de note. Mesurer la mémoire |
| J41 | P2 | Combinaisons Perform | À étudier | [Fiche J41](slices/j41.fr.md) · Reportée jusqu’aux mesures de charge et de fins MIDI. Aujourd’hui le dernier pad de scène prend la main. |
| J42 | P0 | Fins de notes et limites J19 | Prototype | [Step ARP](#j42a) puis [renversements dans A01](#a01). Séparer les canaux si le récepteur coupe les notes identiques. |
| J43 | P0 | Ergonomie du menu | Prototype | [Identification](#j43), groupes de commandes et messages contextuels [A01](#a01). |
| J44 | P0 | Compatibilité puis préférences | Prototype | [Anciens formats](#j44a), défauts neutres et [protection des projets](#a01). J44b attend le premier rappel justifié. |
| J45 | P3 | Huit LFO et Multi LFO | À étudier | Deux banques, mémoriser la source par piste et vérifier les quatre LFO historiques |
| J46 | P4 | Granular | À étudier | Une piste résidente, grains bornés. Densité, position, dispersion, sens, longueur, enveloppe et modulation |
| J47 | P3 | Notch, Ladder, MS-20, Vowel | À étudier | Mesurer séparément la résonance, les niveaux et les pics de chaque filtre sur huit pistes |
| J48 | P4 | Routages USB et Windows | À étudier | Pré/post-fader, effets, périphériques séparés et intégrité des transferts |
| J49 | P4 | Norns Mode | À étudier | Compatibilité play-norns et restitution des pads et notes à la sortie |
| J50 | P4 | DS embarqué | À étudier | Comparer Kick et Snare à PERC avant Kick 2, Snare 2, Hat, Clap, Cowbell et Tom. Mutation, Undo, sauvegarde et bibliothèque |
| J51 | P3 | Time, Pace, Repeats, Ramp | À étudier | Six rebonds accélérés ou ralentis indépendamment de la vélocité. Couper la traîne au prochain pas ou à Stop |
| J52 | P1 | Degré par tour puis harmonisation | À étudier | [Fiche J52](slices/j52.fr.md) · Conception simplifiée. Le comptage du premier pas reste à fiabiliser avant de décaler les hauteurs. |
| J53 | P4 | Transformation MIDI entrante | À étudier | Impulsions sans boucle de retour, arrêt sur perte d’horloge |
| J54 | P3 | LFO par pas | À étudier | Déclenchement et profondeur temporaires sans déplacer les autres phases |
| J55 | P2 | Scènes A/B | À étudier | [Fiche J55](slices/j55.fr.md) · Étude réduite à une source manuelle de Matrix sur une piste Sample. |
| J56 | P3 | Follow Actions | À étudier | Pondérer après quatre tours, ignorer le vide, priorité aux changements manuels |
| J57 | P1 | [Fill périodique](jam-b01.fr.md) | Prototype | [Fiche J57](slices/j57.fr.md) · [Ordre de traitement et limites](#j57a). Le Fill manuel reste disponible au quatrième tour. |
| J58 | P1 | Vary · Randomize | Prototype | [Fiche J58](slices/j58.fr.md) · Étude B02. Save reprend la carte publiée, même si la molette vient de bouger. |
| J59 | P1 | Déjà Vu dans Line avec J72 | À étudier | [Fiche J59](slices/j59.fr.md) · Conception réduite à des suites reproductibles dans Line. Une configuration, des positions distinctes par piste. |
| J60 | P1 | Step Evolve dans Vary | À étudier | [Fiche J60](slices/j60.fr.md) · Conception limitée à Randomize. L’évolution autonome reste reportée. |
| J61 | P2 | Liens rythmiques dans Pulses | À étudier | [Fiche J61](slices/j61.fr.md) · Conception modifiée, après Stack. Réserver les positions d’une source pour dégager la cible. |
| J62 | P2 | Densité par rôle de batterie | À étudier | [Fiche J62](slices/j62.fr.md) · Conception modifiée. Ajouter des frappes sans déplacer celles déjà proposées. |
| J63 | P4 | Carte XY de rythmes | À étudier | Vérifier les quatre coins, le centre et les densités indépendantes de kick, caisse claire et charleston. À chaos nul, le trajet inverse retrouve le motif |
| J64 | P3 | Markov · transitions de notes | À étudier | Apprendre sur une phrase monodique. À fidélité maximale, suivre les transitions observées. Définir la fin de chaîne et le cas d’une seule note |
| J65 | P1 | Shuffle par rôle de tranche | À étudier | [Fiche J65](slices/j65.fr.md) · Tranche proposée. Épingler une tranche d’origine dans PLACE. |
| J66 | P2 | Réponse mélodique entre pistes | À étudier | [Fiche J66](slices/j66.fr.md) · Essai reporté. Distinguer une note entendue d’une position occupée dans la grille. |
| J67 | P2 | Energy · entrée progressive des pistes | À étudier | [Fiche J67](slices/j67.fr.md) · Reportée. Utiliser d’abord Mute et Solo pour les entrées et les retraits de pistes. |
| J68 | P3 | Wander · mouvement des scènes | À étudier | Déplacer des paramètres bornés puis revenir avec Home immédiatement ou en 1, 2, 4 ou 8 mesures. Reprendre la main en cours de trajet |
| J69 | P2 | Capture rétrospective MIDI | À étudier | [Fiche J69](slices/j69.fr.md) · Étude reportée. Sauver les paramètres d’un tour complet sur une variation vide. |
| J70 | P4 | Forme et tension · Follow Actions | À étudier | Respecter répétitions minimales et mémoire des sections. Un choix manuel à la frontière gagne. Ignorer toute destination vide |
| J71 | P4 | Acid par paramètre | Absorbé | Vérifier les types Randomize existants champ par champ. Aucun menu dédié |
| J72 | P1 | Cycles de longueurs indépendantes | À étudier | [Fiche J72](slices/j72.fr.md) · Validation de l’existant à mener. Arch 7 et Skip 5 donnent déjà deux périodes différentes. |
| J73 | P4 | Réponse à une phrase MIDI entrante | À étudier | Attendre le silence après la fin des notes, interrompre la réponse au retour du jeu humain et exclure tout retour MIDI |
| J74 | P4 | Parcours cartésien 4 × 4 | À étudier | Croiser deux divisions de la même horloge. Au même instant, changer les deux coordonnées avant une lecture unique. Stop retrouve l’origine |
| J75 | P4 | Automate cellulaire rythmique | À étudier | Avancer d’une génération à la fois sur 15 et 16 pas, avec protections. Vérifier retour à la graine et absence de modification hors longueur |
| J76 | P3 | Ripple · réponse à un accent | À étudier | Une attaque forte peut produire une réponse retardée. Interdire tout redéclenchement par cette réponse, tester file pleine et Stop |
| J77 | P2 | Mélodie issue de LFO | À étudier | [Fiche J77](slices/j77.fr.md) · Étude limitée à une lecture par attaque. La cadence en MIDI seul reste à qualifier. |
| J78 | P3 | Variantes de timbre sur pads | À étudier | Écouter des variantes, choisir un parent et repartir de celui-ci. Annuler sans changer le patch, valider une seule édition |
| J79 | P1 | Previous dans Vary | À étudier | [Fiche J79](slices/j79.fr.md) · Comparaison reportée jusqu’à preuve d’un accès sans perte de sélection. |
| J80 | P3 | Transformations de phrase | À étudier | Mirror à 100 % couvre le rétrograde. Éprouver le renversement des intervalles avant les opérations à collisions |

## Revues et essais

- **J20 à J22.** Revue de conception Fable high avant le code. Garder le calcul de la grille hors audio, mémoriser le sens à l’attaque et réarmer Repeat par contact. Le premier avis sur J20 a demandé de tenir compte des protections rétablies par Undo. Le correctif compare la longueur et le type des pas avant Fill et la copie. Les contacts commencés sur la grille restent à la grille, même au-dessus de Matrix.
- **J21.** Avis favorable sous réserve des essais dans les deux modes. Le sens tient dans un octet, la phase est commune aux deux variantes Hits. Le menu temporaire fournit trois valeurs. Un changement de mode pendant une note, les limites de tessiture et les gammes non chromatiques restent à éprouver sur machine.
- **J23 et J24.** Fable high préconise de conserver le format des projets et les profondeurs signées par affectation. Pour les palettes, réserver les couleurs alternatives aux indications de Jam, garder les intensités d’origine par défaut et vérifier le contraste sur de vraies LED.
- **Slicer.** Revue préalable Fable high. Avant Shuffle, vérifier le lecteur complet, les tranches hors mémoire, l’annulation de PLACE et la cohérence entre Undo et les coupes. Une analyse sur émulateur ne permet pas de conclure sur les délais de la carte.

## Images de travail

Les compilations release utilisent Clang et les images officielles vérifiées par le constructeur local. Chaque paire couvre Play+ 1.3.0 et les deux cartes de Play 1.6.0. Les colonnes de temps donnent les durées murales sous charge, en secondes. Les octets libres concernent uniquement le bloc ajouté de chaque cible, dans l’ordre Play+, RT1062, K66. Une fonction placée à une adresse fixe peut manquer de place bien avant l’épuisement de ce bloc.

| Lot | Code | Construction Play+ / Play (s) | Octets libres | SHA-256 Play+ puis Play universelle |
|---|---|---|---|---|
| J19 | `723df04` | — / — | 6836 / 5864 / 10476 | `63a9a0e1d68320b3488eb12a612572053cb7fb921e184b5e15bf7f0db9ed5f94`<br>`ca34784b56cf98a1836ea4555f5f3c35d02bc5742dce4da324245fba01c1fa03` |
| J20 | `422d1b8` | 32,8 / 74,0 | 6836 / 5864 / 10452 | `52d3c740bcc5bdf03c8aa890c8f7e5f33142d1ea7557a4b14ae6b00138a4d158`<br>`d96589b8c9ab77306c9a8f15fe8c5d84521a85e9aa2fa0719032e992756c333a` |
| J21 | `902bb8b` | 33,0 / 72,1 | 6836 / 5864 / 10452 | `a6d03cace47ff898b17ccaca75c0b922d21b754776cba97204a57600de6f3ded`<br>`ea90d231ff7f235c7600cb1434dd267f22cfb635981ec4d079cdbe919ff7d648` |
| J22 | `e643c5a` | 31,5 / 71,6 | 6836 / 5864 / 10396 | `24b2c4d83b5e89f138c36f5764a5f7f5b8daffcc55ab3c9742bd3389b93f1d41`<br>`20b32e76889763fcd7233891f11ad7e8bcb1d20b42de5341442fdec5d458d285` |
| J23 | `9f0f404` | 30,8 / 72,8 | 6700 / 5728 / 10332 | `633c1ae1d054b0fd78448b767463849f961d2a0a11bc1f3435ac2f2d82105e16`<br>`4be5cedc6cd34b9840f16f5ec180d69929be2ab2d6974fa89bd7b8bd58b228d3` |
| J24 | `d17e16f` | 40,5 / 93,0 | 6708 / 5744 / 10332 | `424bd27d288b2e28f571f5ab6b000376af1c1a93003379d8b671ddcfe6504120`<br>`7ac8eeb0beb51d0d71aa5affa8cbe40aea5c58cf4470dde005f6826ed339089c` |
| J24M | `3280afd` | 42,1 / 86,5 | 6676 / 5712 / 10244 | `8f082854adfde5318068b09431c4faf6d9700e02604cd93e84a13f545ba2d447`<br>`d7ebd984172488b368b8956a12cecee5c436a78f1aea14fb6e6a84d2218e20c9` |
| J25 | `fa12e67` | 26,6 / 63,6 | 4072 / 3428 / 10212 | `ccf881daed6811117dec85bdc503ad018baa9b29d22f5eb5ffbbc0952e943ce9`<br>`df908eca2a3ed34fd6a67ee46ad79d9c1e94ddd8adacec0eed10315e5c031529` |
| J25 | `23f4a24` | 24,0 / 54,7 | 3384 / 2980 / 9580 | `eca1c2eee6aa4cc997249003941ce6d66b343756fdf488c1b9ae5859a6e65e0c`<br>`5ff74d365a89bbb1aff992687f55aa55fc87cc4659f970bb54707fc28a8ffb67` |
| J26 | `29ef868` | 26,6 / 59,6 | 3616 / 3276 / 9836 | `dc9ca08deec49f23824b0eb054414a392d8b37156358f131d0b255de94cc2cc1`<br>`3331db85ffa66f7992f492569e105c373c4fec6a4883b55bfe6752ddd1657eb1` |
| J26 | `2dc1a01` | 26,5 / 64,9 | 3048 / 2980 / 9132 | `30c2c503f6e27d5909226fab583565750825298e1cc1530871b44e3f0b3b91b1`<br>`0626da2aec4437f91d6526115a4cc9e292be0e4f3fd294a39b1c7430af7b4c50` |
| J27 | `d71642b` | 26,3 / 58,5 | 2880 / 2532 / 9228 | `de81f4b1ae096a5448c7c3f3b9c1661350660128a572f643d7321c78002c1672`<br>`dd00caf53b9194bc0e8b3c3f55fd30032372df8ac4b72176e8ccf9c7859a2e85` |
| J27 | `10b0009` | 31,0 / 71,6 | 2264 / 2148 / 8468 | `e07578c6e03a47694a51b44b795f3811b9dd8c1938ed3d0bfe10235c7734fc03`<br>`08bb2acfc3d1ac1af24a2031fdfdd1db730ddc3d9277993430758a51a75b5b51` |
| J25 | `fe81192` | 35,7 / 79,1 | 3576 / 3036 / 9596 | `dd0cd056f0b54b4bd7e9ca327a42736cf03dcaa5c0cb1923d2dc38bf93c9d6c9`<br>`fb12be335b9c60c7141a4cf4a262d96cb8fc0b89615510f6f6d8a88f9d2d3f8f` |
| J27 | `b8fa81b` | 35,7 / 90,1 | 2568 / 2196 / 8668 | `c23359ad04cb99ba45dc6e0bf8d13d3695f7c1a8d361444b56e201191d11a024`<br>`b7fb1c4d31ab4ed2aded48b0f37de6769e987a16192f9b39ebdf83983f5d87fe` |
| J42A | `9abeaf5` | 23,5 / 53,6 | 2456 / 2052 / 8620 | `3913ff3920c28472a6d632ce596f8a5f0b5b186d50d3dfb661c4f20a7c260983`<br>`619f866a902c4f5eed8bd6a82055c4672cd7db68d81f6a865ce3da9bb41d4ee5` |
| J44 | `55b0a03` | 16,6 / 36,5 | 2312 / 1636 / 8396 | `884cf0c29e72ed120ddef14560ef9e1480420547bc130ffd0e8b55efc95bda97`<br>`d32a60345826ac21318e6aef269e56f9d93d79a6d4dad0911eb466f9fb544421` |
| J43 | `ca37ea0` | 32,0 / 69,4 | 2312 / 1636 / 8372 | `0f10512fea9f83069fa55a55d644889e4ab92a5db190b9ae5f72f6a5ca109ff7`<br>`4f294654325369dc26f7b0d2dec200038778d7a0a588798b8e433425c5182648` |
| A01 | `9ae180b` | 24,4 / 83,1 | 1904 / 1404 / 8092 | `c1e0cedfe35bfeb2bd986bb6e39d0f9a0fbe3bcf0658b68e47dd739445193582`<br>`87b35c47667bcebe219a5e96eb3c6876d3953bdaa09fae52d56ce9ed7d027fd4` |
| B01 | `603202f` | 35,4 / 80,9 | 1888 / 1388 / 8084 | `f17aca69cff0a071a02913d4d4a31a01c5267f452309dff6bd8df8b485af6f3f`<br>`7a0da01dfa5497df180862d7884b1a2958133d0b41d6136499a053067339f013` |

Pour chaque paire J20 à J27, le rapport donne zéro octet modifié hors zones autorisées et 7 + 7 + 9 contrôles ARM réussis. Chaque profil passe aussi la comparaison avec J19 sur 1 792 configurations LFO existantes et 1 536 blocs USB. Ces comparaisons ne mesurent ni la charge physique ni la musicalité. Les contrôles de façade, les essais d’endurance et les redémarrages ont leur propre verdict.

- **J20.** Le test `--stale` échoue sur la première image Play+ et passe sur la seconde pour le verrou et la note invalide. Après relecture, Fable high a levé sa réserve principale. Un changement de protection pendant un Fill déjà tenu reste pris en compte au prochain geste. La vérification se fait hors interruption.
- **J21.** La seconde revue Fable high confirme la phase commune aux deux variantes Hits. Le test de façade associe chaque note émise à sa fin, y compris si le Fill est relâché entre les deux.
- **J22.** Le test `--repeat` reproduit sur J19 la réouverture de la préécoute au deuxième cran. Revue Fable high favorable après contrôle du domaine 10 à 14 des identifiants, du routage commun des deux modes Fill et de la gestion des contacts au premier plan. Si toutes les sources sont protégées, le nombre de frappes revient au nombre de positions actives protégées. Le désépinglage ne restaure pas automatiquement l’ancienne densité.
- **J23.** [Banc ARM](../cfw/tests/test_j23_lfo.py) sur les trois profils, 13 440 comparaisons par profil, 11 formats de projet et 10 formats de session. MAP, retrait, retrigger, profondeur du filtre à ±50 et aller-retour J23 → J19 → J23 vérifiés. Les fichiers, la voix et le transport sont simulés. Fable high a signalé le risque de saut à la commutation en cours de jeu. Le format reste à 2 376 octets et les LFO commencent à l’octet 20.
- **J24.** Les trois profils passent le [contrôle RVB](../cfw/tests/test_j24_palette.py). Fable high recommande de comparer la sélection bleue et les teintes des frappes sur LED, en particulier le vert de Blue-Yellow. Le rapport 5 à 1 est celui des commandes numériques. Le réglage temporaire et les couleurs propres aux synthés demandent encore du travail.

- **J24M.** La première revue Fable high a relevé une mesure RT inachevée sans canal gauche USB et la réutilisation d’une fenêtre périmée. Les tests reproduisent les deux cas sur le premier candidat et passent après correction. La seconde revue autorise les essais. Sur l’image intégrée, le [banc des rappels](../cfw/tests/jam_meter.py) couvre les horloges synthétiques M7 à 528, 600 et 720 MHz, K66 à 180 MHz, les débordements de compteurs et les interruptions du rafraîchissement du bandeau. Le [contrôle des libellés](../cfw/tests/test_j23_boxes.py) vérifie aussi la correction de « 100 % » tronqué dans les six cases LFO, revue par Fable high.

## Coût du diagnostic isolé

Mesures du code `e687656` sur la base de J19, avant intégration des autres lots. Les 146 objets recompilés pour relever la pile sont identiques aux objets release. Le diagnostic consomme 64 octets supplémentaires dans `cfw_state`, soit 232 sur 256, avec les quatre derniers octets réservés sur K66. Le format de projet reste à 2 376 octets.

| Mesure | Play+ | RT | K66 |
|---|---:|---:|---:|
| Pile statique de la fin de mesure, octets | 16 | 24 | 0 |
| Pile statique du bandeau, octets | 40 | 48 | 48 |
| Pile statique de `cfw_mod_tick`, octets | 2 696 | 2 704 | 2 704 |
| Passages Unicorn ajoutés par bloc sur Off | 7 | 7 | 7 |
| Passages ajoutés sur un bloc simulé de 1 451 µs | 91 | 94 | 71 |

Les valeurs de pile concernent une fonction à la fois. Il reste à relever le maximum des appels imbriqués sur carte. Le [diagnostic](jam-audio-cpu.fr.md) exclut la latence avant l’entrée et la copie DMA finale. Sur K66, plusieurs ticks masqués pourraient réduire la durée affichée. Les compteurs de refus ne couvrent que les paires Echo. Les passages dans Unicorn ne donnent aucun pourcentage de charge physique.

## Réserves de validation

Repeat ignore les crans supplémentaires d’un même contact. Sur RT, deux traces avec et sans nouvelle prise confirment une seule entrée Pulses. Le premier Back a fermé le panneau DEVICE et le Shift + Back suivant a annulé la copie. Le test révisé distingue la navigation et la pile Undo. Il exige un seul geste d’annulation depuis l’accueil. Le rejeu J22 passe sur les trois profils, tout comme Follow et Fill Follow. L’ensemble des neuf parcours de façade J24M (polarité, palettes et options) passe également. Les essais de préécoute à froid et d’annulation des coupes sont isolés des images J24M. [Kit privé J24M](jam-j24m-install.fr.md) réservé au contrôle hors ligne.

## Intégration du Slicer

Le premier candidat J25 réunit les prérequis J31 à J33. Les contrôles suivants concernent les images de la ligne J25. Les relevés ci-dessous distinguent les premiers prototypes des correctifs ultérieurs.

- **[J25](jam-j25.fr.md).** Une première implantation débordait de 191 octets sur K66. Le déplacement de `slicer.c` dans la région des polices a suffi sans repousser les limites. Un tirage de trois frappes contenant deux tranches identiques pouvait se répéter indéfiniment. Après correction, le [test ARM](../cfw/tests/test_j25_shuffle.py) passe 18 groupes sur 18. Fable high a confirmé l’alternance des deux seules permutations admissibles dans ce cas. L’aperçu reste provisoire.
- **[J31](jam-j31.fr.md).** Le pad avant Play restait muet sur J19. Après revue, le lecteur est initialisé uniquement pour les samples courts entièrement en mémoire, y compris si une voix était déjà affectée. Les [six contrôles directs](../cfw/tests/slicer_audition.py) passent. Le niveau du premier déclenchement diffère de 0,15 dB au plus dans la simulation. La note suivante donne les mêmes données après Stop et après la fin naturelle. Le maximum observé entre les commutations d’interruption est de 371, 374 et 376 instructions émulées. Le désassemblage des fonctions appelées et de leurs seize destinations directes ne montre ni boucle, ni allocation, ni attente.
- **[J32](jam-j32.fr.md).** Le [banc de coupes](../cfw/tests/test_j32_cuts.py) passe 34 groupes sur 34. Les premières variantes ont révélé un verrou manquant, un placement vide et une erreur au débordement de l’horloge. La revue de correction vérifie le changement de source et les pas tenus. La restauration locale et le Redo global utilisent deux historiques différents.
- **[J33](jam-j33.fr.md).** Revue favorable au parcours borné des sensibilités. Sur le prototype isolé `22aa2f0`, la Play+ virtuelle passe 26 contrôles stéréo et 18 contrôles mono. Le réglage conserve ses 16 positions. Les essais combinés sont distincts.

**Défaut initial J31, corrigé sur le banc.** Après la suppression du sample de la voix active sur la façade virtuelle de référence, le lecteur reste actif et lit encore l’ancien plan PCM pendant les trois blocs observés. Le banc compte 768 lectures sur chaque profil. Cette observation ne démontre pas une lecture hors de la mémoire physique. Elle empêche toute recommandation d’installation. La revue a aussi demandé une indication visible pour les fichiers trop longs et la fermeture de PLACE si sa source disparaît.

### Reprises et deuxième campagne

- **J25 et J31, `23f4a24`.** Le lecteur de préécoute est désormais coupé avant un déplacement de sa zone PCM. La suppression ne provoque plus de lecture résiduelle sur le banc. Une note stock conserve sa voix. Les trois profils passent 28 rappels audio en façade avant Back. Les essais de retrait de voix et les 15 sites de modification du pool sont contrôlés séparément. Après revue Fable high, une insertion à capacité réduite a été testée sur les trois profils. Le refus puis le succès laissent intacts les octets du sample inférieur pendant la lecture. La fonction de progression est simulée. Les fichiers d’au moins 256 Kio sont signalés. Les tests de touches montrent que Shift peut rappeler le dernier panneau à l’accueil. Le routage de Back vers Undo a été corrigé. Un changement de page pendant le maintien de Back nécessite un contrôle supplémentaire.
- **J26-b, `29ef868`, puis J26-c, `2dc1a01`.** Après les deux revues Fable high, le banc direct passe sur les trois profils des deux versions. La [façade J26-b](../cfw/tests/vdev_fixed.py) confirme trois remplacements, une exception, Cancel, Undo, Redo, le suivi des nouveaux pads et le collage sur un pad vide. La page SAMPLE garde la sélection stock. La prévisualisation est graphique. Le marqueur utilise trois octets anciennement réservés à ERODE. Les projets antérieurs à son retrait restent à tester.
- **J27-b, `d71642b`, puis J27-c, `10b0009`.** Fable high a demandé de distinguer la relance globale de la phase locale. Les essais couvrent un front Play, une interruption de 100 ms et la disparition du marqueur. Dans J27-b, Nouveau reprenait le compteur Drift du projet précédent. Après la revue de correction, Nouveau et Ouvrir redonnent le cycle 1 et une valeur de filtre de 521 sur les trois profils. La remise à zéro porte sur 272 octets. Chaque piste et chaque LFO ont une graine distincte. [Mesures en émulation et protocole matériel](jam-j27.fr.md).
- **J26-c et J27-c.** Chaque paire d’images passe les 23 contrôles de construction, les 15 tests d’interruption et la comparaison avec J19 sur 1 792 combinaisons LFO et 1 536 blocs USB par profil. La campagne complète de façade et de stress reste partielle. Aucun résultat matériel.

## Point de pause de la PR nº 6

**Sources expérimentales, sans validation sur machine.** Les [89 captures](screenshots.fr.md) couvrent la bêta et les prototypes. Le [kit J25](jam-j25-install.fr.md) et le [kit J27](jam-j27-install.fr.md) restent locaux, réservés à l’examen sur ordinateur. La bêta publique conserve son propre jeu de 73 captures.

- **Slicer.** Avec `23f4a24`, les trois façades virtuelles confirment une entrée par placement, une entrée par mélange, Undo depuis l’accueil et Redo du même tirage. Shift + Back dans le Slicer annule une coupe. Les parcours complets passent en 1 155 s sur Play+, 883 s sur RT et 1 029 s sur K66. Le scénario Beat sur Play+ restaure les coupes d’avant APPLY. Une sonde supplémentaire a ensuite reproduit la perte du relâchement de Back lors d’un changement de page. Le correctif `fe81192` conserve le propriétaire de la touche jusqu’au relâchement et passe les 24 contrôles Shuffle ainsi que les 34 contrôles de coupes. Le contrôle de lecture à travers les rappels DMA passe aussi sur les trois profils avec ce correctif. La reprise intégrale de ce parcours a été interrompue pour la pause. Fable high a donné un avis favorable à la fusion du prototype. La réentrance pendant une modification du pool et les interruptions de préécoute restent à éprouver sur machine.
- **Drift.** Un compteur de 16 bits provoquait un saut sans nouvelle attaque. Sur K66, à la vitesse 79, le filtre passait de 614 à 989 puis 983. Après revue, `b8fa81b` utilise une addition sur 32 bits. Le rejeu continu de 480 910 blocs avec une seule attaque donne 614, 609 puis 612, conformément à la référence. Les 24 franchissements accélérés et les six vérifications de Nouveau et Ouvrir passent. La revue finale Fable high confirme le correctif et demande de surveiller la réserve mémoire.
- **J27-d intégré.** Les trois profils passent les 23 contrôles de construction au total, les 15 contrôles d’interruption sur l’image Play+, le contrôle des polices et les comparaisons audio. Les bancs directs passent également pour les coupes (34), Shuffle (24), la durée de vie du lecteur et ses appels (18), le compteur audio (10), Fixed Sample et LFO TRG. Après un démarrage virtuel neuf, les trois façades J27-d passent le parcours TRG en 37,5 s, 36,8 s et 42,7 s. Les 149 objets recompilés pour mesurer la pile correspondent aux objets de construction. L’état de modulation occupe 9 844 octets, dont 4 076 pour Jam. La structure sauvegardée reste à 2 376 octets. La pile statique de `cfw_mod_tick` atteint 2 696, 2 704 et 2 704 octets. Ces tailles ne donnent pas la profondeur maximale sous interruptions imbriquées.
- **À reprendre.** Terminer les parcours de façade, rejouer sur les images finales la campagne d’endurance complète, les 300 gestes, les protections de démarrage et le stress MIDI simultané. Les résultats des candidats antérieurs ne valent pas pour J27-d. Vérifier sur machine la latence, les niveaux, les clics, les délais audio et les fins de notes. À ce point de pause le chevauchement Step ARP restait ouvert. Voir [J42a](#j42a) pour la reprise.

## J42a

**Candidat [J42a](jam-j42.fr.md) issu de `de660d9`.** Deux images de travail pour trois profils, sans modification de projet ou de format. Les essais suivants portent sur la compilation release J42A. Aucun essai sur appareil. La [bêta J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) et le statut GitHub de [l’issue nº 2](https://github.com/Malakof/freeplay/issues/2) sont inchangés.

### Step ARP et Slicer

À 120 BPM sur Jack 1, accord 72 de 270 ticks puis 60 en Up 2 Oct de 480 ticks, sans Stop. Les blocs de 128 échantillons sont observés à l’entrée du pilote. Sur J27-d, la note haute de 370 à 396 reçoit une fin étrangère à 389 sur Play+ et 387 sur les deux Play. Sur J42a, les deux fins arrivent à 396. En déplaçant le second accord sur une autre piste du même canal, la première fin sort bien avant la fin générée. Un récepteur externe peut traiter les unissons différemment.

| Profil | Retour de l’expiration stock | Base et pas mesurés | Deux pistes, blocs On haut puis deux Off |
|---|---|---|---|
| Play+ | `0x6010d7f2` | `0x20029e68` → `0x2002fd4c` | 829, 849, 855 |
| RT | `0x60070e56` | `0x2001a5cc` → `0x20020444` | 828, 845, 854 |
| K66 | `0x4b244` | `0x2000e060` → `0x20013ed8` | 828, 845, 854 |

- **Provenance.** Le répartiteur stock passe un message de huit octets dans un enregistrement de 24 octets. Vérifier le retour exact de l’appel indirect avant de lire l’appareil et le pas. La recherche des appels directs à l’insertion trouve deux sites par profil, un pour les notes avec pointeur de pas et un pour les CC avec origine nulle. L’alignement dans les 64 pas de la même rangée du tampon courant est vérifié sans déréférencer la source. Un retour inconnu conserve le traitement antérieur. Toute nouvelle image stock exige une nouvelle vérification.
- **Périmètre.** Seulement une hauteur supérieure réellement déplacée et absente des entrées, y compris les arpèges d’une note. Laisser passer si les huit places d’accord sont prises, si la hauteur est repliée, le pas hors rangée ou la provenance inconnue. Conserver les inversions et la priorité de l’ARP de canal. Au plus trois fins différées supplémentaires par voix, vidées à extinction, remplacement ou Stop. Le quatrième surplus passe. L’historique Loop, sa saturation et son gel n’interviennent pas. La vélocité de relâchement des fins différées reste à zéro.
- **Preuves.** [vdev_step_octave.py](../cfw/tests/vdev_step_octave.py) compare les octets du site et les entrées de table de chaque image, injecte des expirations dans le répartiteur stock puis joue la reproduction sur la façade virtuelle. Couverture de la vélocité nulle, du compteur qui reboucle, de l’unisson, de la neuvième entrée, du Stop et du remplacement. Les entrées directes imitent aussi un pad tenu avant ou pendant la gate, sur Jack, USB et synthés Play+ selon disponibilité. La preuve par transport complet de ce nouveau scénario porte sur Jack. Sur MIDI 2 aux pas 2 et 3, la note haute de 1 332 reçoit les deux fins à 1 358 sur Play+, et celle de 1 329 à 1 355 sur les Play. Sur deux pistes partageant le canal, la fin indépendante peut toujours écourter la note de l’autre piste. Séparer les canaux si nécessaire. Tester encore les substitutions de pas Pulses, l’éviction stock, les changements de motif et le matériel. L’adresse de rangée seule ne donne pas un numéro de génération du motif.
- **Slicer.** J25 et J32 indiquent « Release steps » tant qu’un pas est tenu. J32 distingue également « No cut undo » et « Source changed ». La préparation reste disponible après relâchement si la source est inchangée. Shuffle savait déjà signaler une signature périmée. L’édition d’un pas pendant Pulses affiche déjà « Pulses off ». Ces deux derniers chemins sont conservés.

### Budget par région

Octets **libres** selon les rapports du compilateur et de l’éditeur de liens. L’ordre est Play+, RT, K66. Le bloc ajouté et les régions récupérées ne sont pas interchangeables. Les polices sont comptées après relogement des données stock.

| Région | Play+ J27-d → J42a | RT J27-d → J42a | K66 J27-d → J42a |
|---|---:|---:|---:|
| Bloc ajouté | 2 568 → 2 456 | 2 196 → 2 052 | 8 668 → 8 620 |
| Zone de code résidente indiquée au rapport | 3 599 → 3 599 | 2 244 → 2 204 | non indiquée |
| Noms automatiques | 261 → 261 | 3 199 → 3 199 | 1 421 → 1 420 |
| Logo et ressources associées | 715 → 671 | 5 146 → 5 146 | 8 207 → 8 207 |
| Polices 1 et 2 | 0 et 1 | 0 et 0 | 0 et 1 |
| Police 3 | 39 643 → 39 543 | 20 431 → 20 323 | 1 → 1 |
| Police 4 | 92 232 | 92 232 | 55 976 → 55 712 |
| Police 5 | 16 612 | 16 612 | 16 612 |
| Hausse d’occupation sur ces régions | **256** | **292** | **313** |

La police 4 est déjà utilisée sur K66. Garder les entrées et chemins de secours résidents, les gardes K66 et les limites des sauts. À chaque nouveau lot, comparer les sections liées par région avant de déplacer le calcul de premier plan ou l’interface dans une région disponible. Vérifier les polices, les trois profils, les chemins sans bloc ajouté et la latence. Surveiller en priorité le bloc ajouté RT. Aucun budget de fonctions futures n’est acquis.

- **RAM.** Les 149 fichiers objets recompilés pour les mesures sont identiques aux objets release. Sur K66, 901 des 967 sections de code sont appariées à des cadres de pile. Les 66 autres appartiennent aux gardes, 65 dans `k66_g_k66_guard_stubs.o` et une dans `k66_w_guard.o`. Une section non appariée ne prouve pas une pile nulle. État de modulation 9 844 octets, Jam 4 076 sur 4 120, état global 232 sur 256, structure sauvegardée 2 376. Aucun octet permanent ajouté par J42a. La réserve streaming et le tas ne constituent pas une extension gratuite de Jam.
- **Pile statique.** `cfw_mfx_msg` 128 / 136 / 136, `cfw_art_defer` 32 partout, `cfw_art_tick` 64 partout. `cfw_mod_tick` conserve 2 696 / 2 704 / 2 704 octets. Essai isolé de la recommandation Fable de sortir `load` et `load_ws` du corps de cette fonction. Le cadre ordinaire tombe à 304 / 312 / 312, mais l’appel à `load` ajoute 2 576, soit 2 880 / 2 888 / 2 888 avant ses propres appels. Le bloc ajouté RT perd 328 octets dans cette comparaison à code identique par ailleurs. Essai écarté. La pile maximale avec interruptions reste inconnue.
- **Audio.** 23 contrôles de construction ARM, 15 contrôles d’interruption sur Play+, polices et, par profil, 1 792 combinaisons LFO et 1 536 blocs USB comparés à J19. Bancs directs de Shuffle (24) et de coupes (34), Fixed Sample, TRG, LFO, palette, audition et compteur. Ces comparaisons vérifient les résultats numériques. Chronométrer sur carte les pics et la section masquée quand huit rangées émettent la même hauteur.
- **MIDI.** Une heure simulée par profil, 1 938 cycles et 1 240 320 blocs. 15 502 paires Jack et 15 501 USB, 5 814 CC par sortie. Le test spécifique UART4 de K66 observe 144 octets pour 48 fins et 147 avec CC123. Les deux autres cartes ne disposent pas de ce banc UART4. Ces comptages ne mesurent pas la latence ni le débit soutenu sur câble.

### Revue complémentaire et J42b

Les 21 essais ciblés passent, y compris les deux traces J19 après Stop et les contrôles d’unisson et de renversements. `vdev_midifx` passe aussi sur les trois profils, y compris les synthés internes Play+. Le rejeu du scénario combiné Echo et Step ARP après Stop distingue une fin issue de la même rangée (différée jusqu’à l’octave haute) d’un message seul ou d’une autre rangée (fin de l’écho). Les deux images contiennent respectivement Play+ et les deux profils Play. RT et K66 ont donc la même empreinte du conteneur.

Le [banc J42b](../cfw/tests/vdev_j42_limits.py) reproduit les limites de J19. Sur quatre groupes interrompus de huit notes, le cinquième évince le plus ancien. Une fin à 8,36 s passe. En Echo seul, une ancienne fin traverse encore l’écho. Deux échos identiques peuvent perdre les huit derniers blocs du second selon le récepteur, soit environ 23 ms. En renversement (styles 29 à 32), un Off de pad de même hauteur reste différé et perd sa vélocité de relâchement. Les 73 contrôles caractérisent le comportement actuel et ses limites. Ils ne valident pas la résolution de ces trois situations.

Sur 1 536 origines par profil, la section masquée de `cfw_art_defer` sans collision passe de 59 à 69 instructions ARM. Le maximum observé avec huit notes de même hauteur et une origine mal alignée est de 185 / 193 / 193. Une expiration complète avec collision sur la dernière piste passe de 1 200 / 1 224 / 1 209 à 1 346 / 1 386 / 1 371 instructions, hors pilotes. La fenêtre distincte de `cfw_art_msg` monte à 1 389 / 1 391 / 1 391 avec sept entrées et huit fins antérieures par piste, inchangée. Ce sont des instructions émulées, sans conversion en charge CPU.

**Décision J42b.** Corriger la confusion de fin dans Echo seul et de propriété des inversions avant d’ajouter des émetteurs. Pour deux échos de même hauteur sur la même route, aucun identifiant de voix ne voyage sur le fil. Comparer fusion et relâchement indépendant sur des récepteurs à compteurs et à coupure immédiate. En attendant, conserver le comportement documenté et ne pas augmenter la polyphonie. Cette limite concerne en particulier J41, J51, J52b et J69.

**Revue du plan.** Après la seconde lecture contradictoire et les corrections, la troisième passe de Claude Fable high lève les quatre objections au plan et retient J42a en émulation. La campagne plus large a révélé une troncature du dernier caractère de J42A dans le libellé de version, sur les trois profils. Le numéro suivant tient dans le tampon avec trois caractères, J44. La largeur visible de l’écran est une contrainte distincte.

## J44a

**[Lecture des projets](jam-j44.fr.md).** Le prototype `55b0a03` incorpore J42a. Le [banc ARM](../cfw/tests/test_j44_sets.py) compare les réglages absents à J19. Les onze formats de projet et les dix de reprise passent sur les trois profils. Les options Fixed et TRG reconnues survivent au changement de projet. Une boucle gelée cesse de masquer sa rangée dès le chargement. Les deux notes actives de Loop et Step ARP reçoivent chacune une seule fin au bloc audio suivant. Les préférences du menu restent en mémoire, les transformations actives reviennent au repos. Aucun champ ajouté.

### Projets d’usine et transitions

Le [banc de façade](../cfw/tests/vdev_factory_projects.py) charge chaque démo par **File → Open Project**, sur une copie de carte virtuelle vierge sans fichier auxiliaire homonyme. Chaque profil utilise son propre démarrage, lié à l’empreinte de l’image J44. Les démos, les cartes et leurs données restent privées.

| Profil | Ouvertures réussies | `settings` modifié dans la copie de travail | Durées cumulées des cas |
|---|---:|---:|---:|
| Play+ 1.3.0 | 27/27 | 20 | 849,1 s |
| Play RT 1.6.0 | 18/18 | 18 | 527,5 s |
| Play K66 1.6.0 | 18/18 | 18 | 711,3 s |

Les 18 démos communes figurent aussi dans les 27 de la Play+. Les neuf exclusives Play+ restent sur leur modèle. Les contrôles portent sur 352 motifs, 402 variantes et 3 313 WAV des dossiers `samples/` distincts. Les huit WAV annexes de House sont contrôlés dans l’arborescence d’origine et exclus du décompte de son pool. Les empreintes des fichiers sources, des dossiers copiés, des motifs, des variantes et des WAV de travail concordent. Les 2 376 octets de réglages Jam restent identiques aux défauts du démarrage propre. La copie de travail de `settings` change dans 56 cas. Son équivalence fonctionnelle et sonore reste à vérifier. Le test ouvre les projets sans lancer la lecture.

**Façade et MIDI.** Sur les trois profils, le [test de transition](../cfw/tests/vdev_j44_transition.py) affiche le menu pendant un accord maintenu. La fin de la note 38 arrive au pilote au bloc 319 pour une attaque à 318. Les huit attaques ont chacune une fin. Après **New Project** et séparément **Open Project**, Latch est désactivé et aucune reprise ne survient pendant les 620 ms observées. Le test prépare le réglage ARP en mémoire puis joue les touches par la façade. Sur Play+, la route indiquée vaut 0 mais le clavier joue sur le synthé interne, route 32. Le banc suit le pilote effectif. La libération vient de Menu. Le chemin de secours `drop_latch` reste à exercer sans cet appui.

**Loop.** Les trois rejeux `--loop` maintiennent la boucle gelée jusqu’à la sélection du projet. Les quatre émissions de la note 60 ont leur fin. La même rangée rejoue uniquement la note 69 sauvegardée. Au total, les trois variantes du banc de transition passent sur les trois profils.

**Régressions.** Le rejeu des 24 scénarios ciblés de notes et de relâchement passe sur J44, tout comme les 31 003 paires Jack et USB par profil en une heure simulée. La ligne de version en mémoire contient le suffixe complet mais le dessin le coupe, y compris après sélection. L’avertissement de fichier refusé a été [capturé sur Play+ virtuelle](../screens/jam/j44-settings-unsaved.png).

### Sauvegarde et ressources

**Protection.** J19 et J42a remplaçaient un fichier de signature inconnue à la première édition. J44a garde le fichier ouvert puis refusé après deux éditions, un redémarrage avec copie de travail valide et un enregistrement sous le même nom. Même règle si une autre destination contient des réglages non reconnus. Une destination neuve récupère les valeurs courantes. `Settings unsaved` est proposé jusqu’à ce que l’interface soit prête, dans la limite de 254 tentatives. Un fichier valide plus long conserve sa fin lors d’une écriture en place. [Cas non garantis](jam-integration.fr.md#compatibilité-des-sets) dont échec d’ouverture, collision de noms et changement de génération.

**Coût mesuré par rapport à J42a.** Dans l’ordre Play+, Play RT, Play K66, le bloc ajouté consomme 144 / 416 / 224 octets de plus. K66 récupère aussi un octet dans les noms automatiques. Les marges des autres régions du tableau J42a sont inchangées. Les 149 objets de mesure sont identiques aux objets de production locale. `struct jam` reste à 4 076 octets, `cfw_mod` à 9 844 et le fichier à 2 376. Aucun stockage permanent supplémentaire.

**Pile.** Une première compilation imbriquait les deux zones de lecture avec 5 208 / 5 216 / 5 216 octets pour le chemin `cfw_mod_tick → load`. En isolant `load_ws`, la boucle principale requiert 304 / 312 / 312 octets. Les deux lectures successives utilisent respectivement 2 536 / 2 544 / 2 544 et 2 576 octets. Le plus grand sous-total est donc de 2 880 / 2 888 / 2 888 octets. Comparer ces cadres compilés à chaque modification des options d’optimisation. Restent les appels du système de fichiers, l’interruption audio et le pic réel sur appareil. Aucune lecture de carte ajoutée en interruption.

**Revue du code.** Après lecture des résultats, Fable high lève les réserves sur le chargement des démos et la libération par Menu. Le verdict est favorable en émulation. Les rejeux de Loop et d’Open avec Latch ont été vérifiés séparément après cet avis. Le code confirme que `mute` reflète les mutes et solos de la grille pour Loop, `write` désigne la prochaine entrée de son historique vidé et `classic` rend les pads Perform à leur comportement d’origine. Aucun de ces champs n’active un effet sur un projet neuf. Avant diffusion, traiter l’erreur d’ouverture, mesurer le délai réel de l’avertissement et revérifier la pile. L’édition d’un nouveau format attend une protection contre les copies de reprise d’ancienne génération.

## J43

**[Nom et version sur la façade](jam-j43.fr.md).** Le prototype `ca37ea0` part de J44a. Les lots suivent les priorités musicales et techniques, indépendamment de leur numéro. Le code assemble la base 1.3.0 ou 1.6.0 et le suffixe FreePlay 1.0.2 depuis une révision commune. Le menu utilise un libellé séparé. Aucun changement de geste, de lecteur de projets ou de format.

Sur J44, les six observations par profil après sélection montrent le texte coupé alors que la chaîne en mémoire est complète. Sur J43, les trois profils présentent le nom, le numéro du lot et la base en entier, y compris après sélection. Le [banc de façade](../cfw/tests/vdev_fwpage.py) contrôle la chaîne système, les commandes de dessin, l’animation, le retour à la liste et l’économiseur d’écran. Les 14 contrôles passent sur chacun des trois profils. Les six captures, avant et après sélection, ont également été vérifiées visuellement. Le contrôle automatique de la page animée commence 100 ms après le clic. Le témoin antérieur et le contrôle de la ligne sélectionnée ont levé les objections de Fable high sur la lisibilité.

Les 23 contrôles de construction, le banc des onze formats et des dix reprises ainsi que les comparaisons LFO et USB passent. Les 149 objets de mesure concordent. Les structures gardent leur taille. Sur Play+, la marge de code résident passe de 3 599 à 3 571 octets. Sur RT, elle reste à 2 204. Sur K66, le bloc ajouté laisse 8 372 octets, soit 24 de moins. Les 63 ouvertures des démos et l’endurance MIDI de la section J44a restent attribuées à leur image. La qualification générale, le regroupement des réglages et la visibilité des paramètres actifs restent ouverts.

## A01

**[Guide de la vague A](jam-a01.fr.md).** Le code `9ae180b` succède à la fusion de J43 dans J44a ([PR nº 9](https://github.com/Malakof/freeplay/pull/9)), puis de l’ensemble sur `main` ([PR nº 8](https://github.com/Malakof/freeplay/pull/8), `ee5604a`). Aucun changement de format, de voix disponibles ni de préférence enregistrée. Les rapports ci-dessous concernent des machines virtuelles.

### Protection des réglages

- Après une seule erreur d’ouverture en lecture, la version précédente traitait le fichier comme absent et le réécrivait à l’arrêt. Sur la carte FAT émulée, A01 passe de la lecture à la création exclusive. Une création refusée donne **Settings unsaved**. Une cible reconnue ou que Jam vient de créer peut être réécrite en place. Aucun repli par troncature.
- Un enregistrement explicite sous un autre nom résout d’abord le cas d’un projet sans fichier de réglages au démarrage. Le premier correctif laissait **Save As** de `Probe` vers `probe` modifier le même fichier. L’essai a échoué avant et après le délai d’enregistrement sur les trois profils. La correction s’appuie sur le résultat du système de fichiers. Tant que la source reste incertaine, seul un fichier neuf peut recevoir ses réglages. Le logiciel d’origine peut remplacer le contenu d’un projet existant, ce qui laisserait d’anciens réglages sur ce contenu. Toujours choisir un nom inédit.
- **New Project** à la racine reprenait les réglages d’un projet déjà nommé `Project`. La première édition faisait passer le réglage de Sustain de 33 à 28 dans l’original. Les trois redémarrages de projets enregistrés ont montré le chemin `/Projects` et la même opération 2 que New. La restauration tient désormais compte de la première session nommée, du chemin et de la copie de travail. Un ancien projet rouvert à la racine sous le nom ambigu `Project` reste dans la copie de travail jusqu’à un enregistrement explicite.
- Après trois échecs d’écriture consécutifs, Jam propose **Save failed** jusqu’à ce que l’écran accepte le message. Une nouvelle édition ne masque pas une panne persistante. Le banc simule 20 écritures partielles, le retour à une écriture complète puis un nouvel échec. La reprise reste espacée de 1,5 seconde à l’arrêt. Une coupure en cours d’écriture peut laisser un fichier incomplet. Un fichier vide est protégé. La copie de travail reste remplaçable.

Les tests [anciens formats](../cfw/tests/test_j44_sets.py), [erreurs sur FAT](../cfw/tests/vdev_j44_file.py) et [New par la façade](../cfw/tests/vdev_j44_new.py) séparent l’injection d’erreurs, les fichiers de carte virtuelle et le geste de l’utilisateur. Le firmware d’origine n’a pas à lire les créations spécifiques à Jam.

**Premier enregistrement.** Le [test au clavier virtuel](../cfw/tests/vdev_j44_first_save.py) passe sur les trois profils A01. Après une édition puis une attente simulée de 1,6 seconde, seule la copie de travail existe. Valider le nom proposé `Project`, sans seconde édition, crée le fichier de réglages du projet. Les 2 376 octets coïncident avec la copie de travail. Le clavier réécrit le nom même sans le changer. Une injection qui omet cette réécriture, ou impose un nom de 31 octets, perd le premier enregistrement. Le clavier testé s’arrête à 19 chiffres. Ne pas extrapoler à un outil tiers qui imposerait un nom plus long.

Les douze contrôles FAT et les six créations de projet par la façade passent sur ces mêmes images. Trois transitions supplémentaires par profil ont été injectées au gestionnaire sur une carte virtuelle sans défaillance préalable. Une source absente est créée en mode exclusif lors de la sauvegarde sous un nouveau nom, sans création lors d’un simple changement de projet. Une erreur de lecture simulée préserve les deux fichiers. Une carte pleine pendant l’écriture peut laisser un fichier incomplet, ensuite protégé. Reprendre sous un autre nom après avoir libéré de la place.

### Jeu et fins de notes

Les essais avant correction ont perdu le relâchement à vélocité 77 d’un pad en direct pendant un renversement. La [sonde MIDI](../cfw/tests/vdev_j42_limits.py) exerce les quatre styles. Le [banc d’expiration](../cfw/tests/vdev_step_octave.py) contrôle la rangée, l’alignement, la hauteur, le canal et le port. Le scénario physique du séquenceur passe par Jack. Les appels directs sur USB et sur le synthé de la Play+ utilisent le véritable gestionnaire d’expiration et un enregistrement de test.

La revue Fable a conduit à conserver trois fins supplémentaires au maximum, à laisser passer les fins des accords pleins de huit entrées et à ne jamais lire le contenu d’un ancien pointeur de pas. Un changement de tampon ou une origine incertaine pendant Pulses peuvent écourter une note. Le comportement d’Echo seul et la priorité à la première échéance de deux échos identiques restent ceux de J19. Les récepteurs à comptage de voix et ceux qui arrêtent toutes les notes identiques à la première fin sont à comparer sur machine. [Issue nº 2](https://github.com/Malakof/freeplay/issues/2).

**Menu.** Les tests recherchent les libellés de la version effectivement chargée. Les 18 commandes utilisent leurs liaisons existantes. [Le banc de façade](../cfw/tests/vdev_jam_context.py) observe le message émis et dessiné, la sortie pendant la lecture et les fins par hauteur. [Le banc des ports](../cfw/tests/vdev_jam_ports.py) place USB avant Jack. La dernière sortie observée est effacée au changement de projet.

### Taille et essais

| Mesure A01 | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Bloc ajouté libre (octets) | 1 904 | 1 404 | 8 092 |
| Code et constantes supplémentaires face à J43, régions modifiées (octets) | 848 | 804 | 812 |
| Pile statique de `cfw_mod_tick → load → valid` (octets) | 2 948 | 2 960 | 2 960 |
| Pile statique de `option_changed` (octets) | 56 | 64 | 64 |
| Contrôles de construction ARM | 7/7 | 7/7 | 9/9 |

Les 149 objets de mesure sont identiques aux objets des images. Sur RT, la fonction en place `cfw_mod_tick` laisse 324 octets sur 2 040. Jam reste à 4 076 sur 4 120 octets, `cfw_mod` à 9 844 et les réglages à 2 376. La somme des cadres ne mesure pas la pile maximale avec interruptions. Les 15 tests d’interruption sont passés. La comparaison avec J19 sur chaque profil couvre 1 792 combinaisons de LFO et 1 536 blocs USB.

### Sortie de la vague A

**1a en émulation.** Les 141 exécutions du plan de régression sont passées sur les images A01 de `9ae180b`. Chaque environnement virtuel a été associé au profil et à l’empreinte de son fichier. Le même fichier Play contient les images RT et K66. Les deux processeurs ont été exécutés séparément.

| Vérification A01 | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Suites du plan, protections de démarrage comprises | 47/47 | 46/46 | 48/48 |
| Gestes de façade, graine 1802 | 300 | 300 | 300 |
| Paires MIDI, 3 600 secondes simulées | 31 003 | 31 003 | 31 003 |
| Paires sur huit pistes, 72 s du séquenceur et trois transports | 4 608 | 4 632 | 4 608 |
| Ouvertures de projets d’usine, hors décompte des suites | 27 | 18 | 18 |

Les 63 ouvertures couvrent 18 projets communs et neuf propres à la Play+. Les contrôles supplémentaires portent sur onze formats de fichier projet et dix formats de travail, douze cas FAT, la création, le premier enregistrement sous le nom par défaut et le redémarrage. Le chargement ne garantit pas la restitution du contenu audio. Le test du séquenceur passe par Jack et USB, avec le synthé interne sur Play+. Les deux contrôles UART propres au K66 sont passés.

**Sélection de Scatter et Swap.** Les anciens scénarios de façade comptaient depuis la fin de Randomize et atteignaient Loop Velocity et Loop Gate. Les [tests corrigés](../cfw/tests/vdev_steps.py) partent du premier type MIDI et vérifient le libellé, les pads, les messages MIDI, les octets écrits et Undo. Les tests de [lecture](../cfw/tests/vdev_steps_live.py) et de [façade](../cfw/tests/vdev_steps_panel.py) font partie des 141 exécutions.

**Limite reproduite hors plan.** Avec Repeat sur le premier pas, [Cycles](jam-j14.fr.md) avance aussi sur chaque répétition. Pour 32 débuts de piste, la sonde a relevé 56 avances supplémentaires sur Play+ et 64 sur chaque Play. Même résultat sur B01. Le Fill automatique de B01 dispose de son propre compteur. La correction de Cycles reste séparée et précède la transposition J52. Elle doit conserver la remise à zéro après Stop, même sur une frappe directe.

**1b sur cartes.** La bêta 1.0 exige la lecture des sets d’usine et des anciens projets avec les réglages absents neutralisés, puis les contrôles matériels et musicaux. Les créations Jam peuvent lui être spécifiques. Les mesures sur carte conditionnent la diffusion et J29, J41, J51 et J69. Les tranches 2 à 10 restent accessibles en émulation. La compatibilité des projets a avancé en parallèle du rang 1a. Le retour à J19 sert uniquement de diagnostic sur une copie. Voir le [protocole des sets](jam-integration.fr.md#compatibilité-des-sets).

## J57a

**Étude de la phase.** Le [banc de l’ordonnanceur](../cfw/tests/trace_fill_order.py) a observé sur J43 les retours des pistes 1 et 16, les silences, les décalages −9 et +9, Repeat et le redémarrage rapide. Avec 15 pas contre 16, la première piste ne voit pas encore le retour au début de la dernière. Un drapeau partagé prendrait effet trop tard pour certaines pistes. Le compteur système à l’octet 10 de l’événement ne suit pas les pistes décalées. La troisième redirection correspond au pas de grille. La première couvre Repeat et l’intermédiaire inclut le clavier, même avec enregistrement en direct sur un pas de la grille.

Sur les trois profils, une référence de 64 pas à vitesse commune ×4 donne 4 112 passages de grille et 36 rappels sur les 257 premiers rangs observés. Sur Play+, après le passage de 3 à 5 pas avec décalage −9, deux pistes avaient déjà joué le huitième rang et les autres le septième. Revenir au Fill manuel en cas de perte de synchronisation. Les chiffres proviennent du moteur existant et d’une relecture des traces. Le Fill automatique ne fait pas partie d’A01.

### Prototype B01

Le [guide B01](jam-b01.fr.md) décrit le geste et la sortie. À l’ouverture d’un projet, **Auto Fill** revient à **Off**. Le fichier de projet reste à 2 376 octets. L’option fixe la période en nombre de pas à partir d’une piste, même silencieuse. Les frappes de chaque piste conservent leur décalage. La grille avance le compteur avant la lecture du pas. Repeat en reprend le résultat et le clavier ne l’avance jamais.

**Revues Fable.** Les traces ont écarté le drapeau commun à toutes les pistes. Une somme de longueurs manquerait deux changements qui se compensent. B01 mémorise donc les seize longueurs et les compare à chaque bloc actif. La première revue du code a révélé qu’un CC123 pouvait remettre le compteur à zéro sans arrêt réel. Le [test de phase](../cfw/tests/vdev_j57_bounds.py) a reproduit la reprise au premier pas sur les trois profils. La correction coupe l’automatisme jusqu’au prochain arrêt observé. Les mêmes trois essais passent, y compris les décalages de longueur opposés, la variation en attente et la vitesse modifiée.

Le [test des conditions](../cfw/tests/vdev_j57_fill.py) observe le déclenchement sample, les paquets Jack, les relâchements et la direction de Hits Mirror. L’option `--manual` ajoute le geste Shift et Chance pendant la lecture. Il passe sur les trois profils. Le test différencie le contact injecté exactement au pas et la commande de façade. Une préécoute On Fill ou Fill Follow conserve sa commande manuelle sur la piste concernée.

**Séquenceur et façade.** Les [quinze parcours](../cfw/tests/vdev_j57_order.py) sur B01 passent, cinq par profil. Sur chaque cible, une référence de 64 pas a produit 4 224 passages de grille et 36 rappels Repeat. Aux rangs 191, 192, 255 et 256 comptés depuis zéro, le masque passe de nul à complet, reste complet puis revient à zéro. Les longueurs 15 contre 16 et 16 contre 15, le clavier, Live Rec, Reverse, Perform, la variation et le changement de motif ont été rejoués. La [modification en lecture](../cfw/tests/vdev_j57_panel.py) confirme sur les trois profils le message Stop to arm, le réarmement après un arrêt observé et la coupure immédiate avec Off.

**Arrêt très bref.** Dans le scénario de 1 ms, Play+ observe l’arrêt et recommence au premier pas. Sur les deux Play, le premier plan manque l’arrêt et la réception de CC123 coupe le Fill automatique. Le test vérifie l’absence d’accent parasite. Avec 65 ms, les trois profils repartent au premier pas. Ces valeurs décrivent les scénarios, sans définir un délai garanti. Une injection qui empêche uniquement Jam de traiter CC123 et manque simultanément l’arrêt conserve l’ancien compteur sur les deux Play. Cette panne n’a pas été reproduite avec les messages normaux. Vérifier séparément le transport externe et les reprises rapides sur machine.

| Mesure B01 | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Bloc ajouté libre (octets) | 1 888 | 1 388 | 8 084 |
| Pile statique de `cfw_mod_tick → load → valid` (octets) | 2 948 | 2 960 | 2 960 |
| Appels du compteur Unicorn par bloc, option coupée | 200 | 216 | 205 |
| Même mesure pendant le comptage | 1 011 | 1 063 | 1 053 |
| Premier pas avec validation des en-têtes | 900 | 941 | 931 |
| Pas courant | 108 | 113 | 102 |

Les valeurs Unicorn portent sur deux points d’entrée séparés, `cfw_jam_audio` et `cfw_auto_grid`. Elles ne mesurent ni les cycles du processeur ni la latence. Sur chaque profil, Jam passe de 4 076 à 4 116 octets sur 4 120 et la modulation à 9 884. La ligne de menu utilise aussi un objet de 96 octets hors Jam. Les 149 objets de mesure coïncident avec ceux des images. La fenêtre fixe de `cfw_mod_tick` sur RT garde 324 octets. Une variante isolée de la première version récupère 16 octets dans Jam en redistribuant les compteurs d’affichage. Elle change la disposition de la RAM au démarrage. B01 conserve la disposition de l’état global. Mesurer la pile, l’arène M7, le tas K66 et la charge sur chaque carte avant diffusion.

## Revue ergonomique

[Étude et décisions](jam-ergonomie-live.fr.md) · [Carte des commandes](jam-ergonomie-live.fr.md#carte) · [Combinaisons](jam-ergonomie-live.fr.md#combinaisons) · [Huit répétitions](jam-ergonomie-live.fr.md#concerts)

Le texte d’origine est conservé dans [2c72502](https://github.com/Malakof/freeplay/commit/2c7250211e65d894c6509a8ae76c2e93ea9c8ee7). La première lecture globale et les quatre lectures par famille ont utilisé Claude Fable 5.2 en effort élevé. Elles confrontent les deux manuels officiels, les images de l’émulateur, le code, les essais et les études séparées. Les 21 fiches portent les décisions et les contrôles d’admission. L’avis du modèle ne remplace aucune mesure.

| Dossier | Constat vérifié ou limite | Décision |
|---|---|---|
| J57 · [B01](https://github.com/Malakof/freeplay/pull/11) | Une tenue manuelle peut finir pendant un tour automatique. La rangée Pulses préparée reste une exception. | Distinguer la fin de la tenue du retour au mode manuel. Ne pas réarmer silencieusement. |
| J14 puis J52 · essai B1C | Sur un premier pas avec Repeat, les rappels font avancer Cycles en plus de la grille. Ne garder que le site de grille corrige Repeat mais Live Rec peut supprimer cet appel. Sur RT, deux pistes de deux pas restent synchrones tandis que les compteurs affichent 2 et 3. | Mesurer la visite avant la suppression éventuelle de l’attaque. Ne pas ajouter les degrés avant le test de la frappe anticipée, tardive et maintenue. |
| J58 · essai B02 p2 | Les trois profils émettent sur Jack la carte de quatre hauteurs. Save en lecture, Undo et Redo concordent, avec et sans relance par Shift + Save. Le premier Back ferme la page. Pour enregistrer, vérifier REC depuis l’accueil. Le premier banc Live Rec pouvait donner un faux positif. Renforcer le contrôle des 1 024 pas par comparaison du contenu, de la tête de lecture et du prochain Undo. | Garder le calcul hors interruption. Sur MIDI, une note sans verrou Chord peut hériter d’un accord. Refuser toute cible ambiguë et vérifier le retour visuel en cas de refus. |
| J58 · limites | Une injection après publication laisse l’ancienne proposition lisible à 31 ms, jusqu’au contrôle à 32 ms. Save immédiat refuse. Par la molette Chord, le réglage Major a déjà supprimé la proposition au contrôle à 2 ms. Le changement de banque au panneau retire la sélection. | Séparer état forgé et geste accessible. Vérifier la cohérence piste et banque, les interruptions et le délai réel sur carte avant admission. |
| J79 et J28 | En émulation, Shift seul ou relâché après la touche de cadre peut effacer 64 pas de sélection et ramener la dose à zéro. | Ne pas affecter Shift + BG au tirage. Vérifier chaque paire appui et relâchement sur sa page réelle. |
| J72 puis J59 | Les périodes 5 et 7 existent dans Line. Le compteur Hits revient à zéro après 210 attaques. | Essai indépendant avant tout ajout de RAM. |
| J65 et J34 | Les épingles dans PLACE et les longues fenêtres d’analyse ne dépendent pas du même mécanisme. | Étudier d’abord les épingles sur une boucle résidente. |
| J29, J39, J41, J67 et J69 | Perform ne conserve qu’une demande active. Loop possède 32 entrées et restitue au plus un temps. La copie Pulses impose Stop. | Comparer d’abord les gestes actuels. Aucune prise cumulée sans preuve de fidélité et de retour immédiat. |

**Seconde lecture globale.** Fable 5.2 a relu les 21 fiches et contesté trois points majeurs avant admission de cette documentation. Retaper un effet d’origine resté verrouillé en Perform. Ne pas attribuer Shift avec une touche de cadre sur J28, J55 ou J79 avant de prouver la sélection sur la page exacte. Distinguer les [budgets par structure](jam-roadmap.fr.md#vérification-de-la-ram-avant-chaque-tranche). Ces trois objections sont intégrées.

Les autres corrections précisent la portée du banc de Live Rec, les interruptions silencieuses du Fill, les maquettes, la combinaison Arch 7 et Skip 5, l’invalidation de la graine au changement de Type et le test du repère de motif. Pour le Save périmé, conserver la graine et signaler le refus. Couper une carte devenue étrangère garde la priorité sur le maintien du dosage. Le banc de façade a également reproduit sur RT un écran à 100 % après coupure effective à zéro. Sur l’étude B02 p3, les trois profils affichent 0 % pendant le message et 1 550 ms plus tard. Le banc strict vérifie aussi la lecture de l’accord et la restauration des 1 024 pas par Undo.

**Verdict après corrections.** La troisième lecture de Claude Fable 5.2 en effort élevé a repris les dix points de la seconde revue, les 21 fiches, les deux manuels et 17 captures. Les documents peuvent servir de référence pour développer. La règle de déverrouillage de Perform, les quatre réglages de J77 et la position du compteur avant le filtrage de Live Rec ont été alignés à la suite de cette lecture. Sur une source périmée, Fable retient finalement la coupure de la dose pour éviter de jouer une autre proposition.

**Réserves avant diffusion.** Vérifier au bouton le double Save après refus, la reprise au premier cran, la dose qui ne touche aucune note et la compréhension de la coche verte. Relever sur carte la pile et la durée du masquage audio. Les huit répétitions sont des scénarios à jouer. Le réarmement de Fill et la copie Pulses demandent encore Stop. Le réglage de Line et de Cycles passe par le menu. Les dix minutes de jeu continu restent à démontrer.
 La qualification physique et musicale et les huit sessions chronométrées restent ouvertes.

<a id="retour-randomize"></a>

### Rappeler le motif après Randomize

Dans l’étude isolée B02 p3, les trois profils ont mémorisé quatre hauteurs (60, 62, 64, 66) par **Save** à l’accueil après Note. **Session saved** a confirmé le repère. Le Save de Vary a inscrit 60, 66, 62, 64. Avec la même sélection de 64 positions, deux gestes qui aboutissent à l’accueil produisent des résultats différents.

| Après avoir inscrit la variation | Message après Shift + Save | Grille comparée aux 16 rangées initiales |
|---|---|---|
| Back | **Randomization reset** | Variation inscrite conservée, sur les trois profils |
| Back, toucher Note sans tourner, Back | **Session recalled** | Motif initial retrouvé à l’octet près, sur les trois profils |

Le libellé **Live Rec** est présent dans les deux cas. À l’accueil, le dernier paramètre touché compte encore. Pour annuler une seule édition, utiliser Undo. Refaire cet essai sur le lot intégré et sur les cartes avant d’en déduire une garantie pour d’autres versions.
