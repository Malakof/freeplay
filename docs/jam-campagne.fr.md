# FreePlay Jam · Suivi après J19

[Feuille de route](jam-roadmap.fr.md) · [Roadmap](jam-roadmap.en.md) · [Référence J19](jam-j19.fr.md) · [Bêta 1](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1)

La branche de développement part de `ed6a426`, avec les galeries corrigées après la publication de `f2da5de`. La bêta J19 garde le même code que `723df04`. Chaque lot reste expérimental jusqu’aux essais sur la carte correspondante. Le verdict musical se consigne séparément.

La [revue d’intégration](jam-integration.fr.md) précise les gestes à conserver, les dépendances et la première adaptation utile à chaque module. La [priorisation bilingue](jam-roadmap.fr.md#priorités-par-lot) couvre les 62 lignes J20 à J80 avec J24M. Les priorités portent sur la prochaine tranche ou sa validation. Les contrôles plus larges décrivent la cible à terme. Les [fiches ergonomiques](jam-ergonomie-live.fr.md#tranches) distinguent les essais isolés et les développements prévus.

**Périmètre de la bêta 1.0.** Les 62 lots de la [feuille de route complète](jam-roadmap.fr.md#critères-de-la-bêta-10) couvrent J20 à J80 et J24M. J19 sert de référence. Les 21 études ergonomiques sont un sous-ensemble. La présence d’une fiche ou d’un prototype ne suffit pas à valider un lot.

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
| J52 | P1 | Degré par tour puis harmonisation | Prototype | [Fiche J52](slices/j52.fr.md) · [B2D](#b2d) essaie quatre styles sur la fondamentale. Les unissons peuvent écourter une tenue. Aucun style par degré dans B2L. |
| J53 | P4 | Transformation MIDI entrante | À étudier | Impulsions sans boucle de retour, arrêt sur perte d’horloge |
| J54 | P3 | LFO par pas | À étudier | Déclenchement et profondeur temporaires sans déplacer les autres phases |
| J55 | P2 | Scènes A/B | À étudier | [Fiche J55](slices/j55.fr.md) · Étude réduite à une source manuelle de Matrix sur une piste Sample. |
| J56 | P3 | Follow Actions | À étudier | Pondérer après quatre tours, ignorer le vide, priorité aux changements manuels |
| J57 | P1 | [Fill périodique](jam-b01.fr.md) | Prototype | [Fiche J57](slices/j57.fr.md) · [Ordre de traitement et limites](#j57a). Le Fill manuel reste disponible au quatrième tour. |
| J58 | P1 | Vary · Randomize | Prototype | [Fiche J58](slices/j58.fr.md) · [Vary sur B2L](#b2l) signale la perte de Redo même sans note modifiée. À l’accueil, Save peut encore inscrire la proposition. |
| J59 | P1 | Déjà Vu dans Line avec J72 | À étudier | [Fiche J59](slices/j59.fr.md) · Conception réduite à des suites reproductibles dans Line. Une configuration, des positions distinctes par piste. |
| J60 | P1 | Step Evolve dans Vary | À étudier | [Fiche J60](slices/j60.fr.md) · Conception limitée à Randomize. L’évolution autonome reste reportée. |
| J61 | P2 | Liens rythmiques dans Pulses | À étudier | [Fiche J61](slices/j61.fr.md) · Conception modifiée, après Stack. Réserver les positions d’une source pour dégager la cible. |
| J62 | P2 | Densité par rôle de batterie | À étudier | [Fiche J62](slices/j62.fr.md) · Conception modifiée. Ajouter des frappes sans déplacer celles déjà proposées. |
| J63 | P4 | Carte XY de rythmes | À étudier | Vérifier les quatre coins, le centre et les densités indépendantes de kick, caisse claire et charleston. À chaos nul, le trajet inverse retrouve le motif |
| J64 | P3 | Markov · transitions de notes | À étudier | Apprendre sur une phrase monodique. À fidélité maximale, suivre les transitions observées. Définir la fin de chaîne et le cas d’une seule note |
| J65 | P1 | Shuffle par rôle de tranche | Prototype | [Fiche J65](slices/j65.fr.md) · Les [épingles de PLACE](#b1s) ont été essayées séparément. [B2S](#b2s) vérifie la coexistence avec Vary par appels directs. Reprendre la façade commune. |
| J66 | P2 | Réponse mélodique entre pistes | À étudier | [Fiche J66](slices/j66.fr.md) · Essai reporté. Distinguer une note entendue d’une position occupée dans la grille. |
| J67 | P2 | Energy · entrée progressive des pistes | À étudier | [Fiche J67](slices/j67.fr.md) · Reportée. Utiliser d’abord Mute et Solo pour les entrées et les retraits de pistes. |
| J68 | P3 | Wander · mouvement des scènes | À étudier | Déplacer des paramètres bornés puis revenir avec Home immédiatement ou en 1, 2, 4 ou 8 mesures. Reprendre la main en cours de trajet |
| J69 | P2 | Capture rétrospective MIDI | À étudier | [Fiche J69](slices/j69.fr.md) · Étude reportée. Sauver les paramètres d’un tour complet sur une variation vide. |
| J70 | P4 | Forme et tension · Follow Actions | À étudier | Respecter répétitions minimales et mémoire des sections. Un choix manuel à la frontière gagne. Ignorer toute destination vide |
| J71 | P4 | Acid par paramètre | Absorbé | Vérifier les types Randomize existants champ par champ. Aucun menu dédié |
| J72 | P1 | Cycles de longueurs indépendantes | Testé sur les trois profils | [Fiche J72](slices/j72.fr.md) · [Arch 7 et Skip 5 dans Line](#j72a) se retrouvent toutes les 35 attaques. La création de longueurs libres reste à étudier. |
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

**Résultats B01 r1 en émulation.** Les 141 exécutions prévues ont réussi, soit 47 sur Play+, 46 sur RT et 48 sur K66. Neuf contrôles supplémentaires ont rejoué les déplacements de pas. Sur chaque profil, les 300 gestes de façade ont abouti et les 3 600 secondes accélérées ont produit 31 003 paires MIDI. Pendant 72 secondes de lecture du séquenceur avec huit pistes et trois transports, les mêmes essais ont produit respectivement 4 608, 4 632 et 4 608 paires.

Les 63 ouvertures de sets d’usine ont abouti, 27 sur Play+ et 18 sur chaque Play. Les 33 contrôles de format, 12 essais de fichiers FAT, 6 créations et 3 premières sauvegardes ont réussi. Les essais sur carte, la reprise sous horloge externe et l’écoute restent à faire.

## J72a

La [recette Line](jam-j17.fr.md) réutilise le firmware B01. Le [banc](../cfw/tests/vdev_line_periods.py) et une seconde lecture indépendante des événements confirment 407 paires d’attaques et de fins par profil sur cinq scénarios. En All MIDI, les pistes 1, 2 et 8 produisent 211, 106 et 53 attaques. Les périodes minimales observées sont 35, 7 et 5. Après la 210ᵉ attaque, le compteur de MIDI 1 revient à zéro. Après Stop et reprise, les trois pistes ajoutent 9, 5 et 3 attaques. Aucune modification du code embarqué, de la RAM ou de la pile.

Les essais ont duré 1 596,79 s sur Play+, 944,90 s sur RT et 965,25 s sur K66. Ces durées dépendent de la charge de l’hôte. Le tempo mesuré reste de 120 BPM. Fable a levé les cinq objections de conception après avoir revu les neuf captures et les traces. La sélection individuelle couvre cinq attaques. Le clavier isométrique en All MIDI peut faire progresser une autre piste que la sélection. Vérifier la réaction des pads et des LED sur les machines, puis écouter le retour de l’accent.

## B1S

La [tranche J65a](slices/j65.fr.md) s’appuie sur B01 et reste séparée de B02. Les deux revues Fable ont retenu les épingles dans PLACE sous réserve d’une nouvelle mesure avant intégration. Les 33 contrôles ARM sont passés. La façade virtuelle a été essayée sur les trois profils avec une courte boucle mono en RAM. La protection de toutes les occurrences survit à un nouveau mélange, puis disparaît en quittant Shuffle. Le masque prend huit octets de plus dans le Slicer. Aucun champ de projet ajouté.

Aucun bloc audio simulé perdu pendant Shuffle. Les pertes de B1S ont eu lieu après Stop, sur Undo puis Redo, cinq puis cinq sur Play+, trois puis cinq sur RT et zéro sur K66. Les deux mêmes commandes sur B01 donnent les mêmes décomptes. Le témoin Play+ a aussi perdu un bloc pendant une pause remplaçant le clic de refus. Chronométrer sur carte, tester le chargement depuis la carte et vérifier les différences de luminosité à l’œil.

## B2S

La deuxième expérience de [J65a](slices/j65.fr.md) réunit les épingles du Slicer et B02 r1. Les 149 paires d’objets de construction et de mesure sont identiques. La hausse de taille cumulée sur les régions vaut 640, 808 et 806 octets sur Play+, RT et K66. Il reste respectivement 1 168, 580 et 7 904 octets dans le bloc ajouté. Huit sections ont changé de place automatiquement sur K66. Le Slicer occupe huit octets de RAM de plus. Le fichier de réglages garde ses 2 376 octets.

Après 23 secondes de démarrage virtuel, chaque profil a enchaîné dans la même session une épingle présente deux fois, un refus quand toutes les positions sont prises, un mélange valide et dix graines de Vary sur Sample et MIDI. Les deux revues Fable de l’agent concluent à la coexistence sur ces parcours. Les commandes ont été envoyées directement aux fonctions du Slicer. Il reste à reprendre la façade de B1S sur cette image commune et à mesurer la pile, l’audio et la latence. Ne pas additionner les marges des variantes B2S et B2D.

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

## B02

**Essai d’intégration en émulation.** [Vary et Cycles](jam-b02.fr.md) réunit trois changements sur B01. J58a ajoute le dernier type de Randomize. La correction J14 déplace le comptage avant la suppression d’une frappe par Live Rec. Le message **Fill released** signale uniquement la fin du geste manuel de J57a. Les styles par degré de J52, Previous et les épingles Shuffle restent séparés.

| Image de travail B02 r1 | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Somme des variations de taille des régions depuis B01, octets | +1 299 | +1 352 | +1 345 |
| Bloc ajouté encore libre, octets | 1 808 | 1 388 | 7 904 |
| Objets de mesure identiques à la construction | 52 | 47 | 50 |
| Cadres locaux de pile de `cfw_cycle_visit` et `cfw_cycle_step` | 16 et 24 | 16 et 24 | 16 et 24 |
| Cadres de `cfw_rnd_apply` et `cfw_thin_apply` | 360 et 112 | 368 et 120 | 368 et 120 |
| Lecture de la hauteur, pas 1 puis pas 64, passages du compteur | 544 et 544 | 587 et 587 | 594 et 594 |
| Save de 64 hauteurs MIDI, profondeur observée depuis l’appel, octets | 832 | 864 | 864 |
| Même Save, fenêtre d’écriture puis de relance, passages du compteur | 5 142 et 69 | 5 142 et 69 | 5 138 et 62 |
| Pile statique de `cfw_mod_tick → load → valid`, octets | 2 948 | 2 960 | 2 960 |

Jam reste à 4 116 octets sur 4 120. Les deux plans de `thin_state` occupent 2 088 octets au total et sont réutilisés exclusivement selon le type. La modulation occupe 9 884 octets, le fichier de réglages 2 376. L’état global reste à 232 sur 256. Ne pas additionner ces structures imbriquées. La génération se fait dans la boucle principale. Le séquenceur lit une hauteur déjà calculée. Les compteurs de l’émulateur incluent les appels d’origine. Ils ne mesurent ni les cycles du processeur ni la latence. Sur K66 la protection concerne les interruptions globales. La pile en présence d’interruptions reste à mesurer sur machine.

**Bilan B02 r1.** Les 141 scénarios de régression sont passés en émulation, dont 47 sur Play+, 46 sur RT et 48 sur K66. Les 171 essais ciblés et les neuf parcours du séquenceur sont également passés. Les neuf parcours figurent dans les deux registres et ne sont comptés qu’une fois. Pour les sets, les 63 ouvertures d’usine correspondent à 27 sur Play+ et 18 sur chaque Play. Les 33 essais de formats de projet et les 12 essais de noms et d’écritures FAT sont passés. La contre-épreuve P-Lock menée en plus de ces contrôles reproduit une erreur sur les trois profils. Garder B02 comme témoin en émulation.

**Ce que les revues ont fait changer.** Deux tirages indépendants évitent de biaiser le premier pas. Sur MIDI, un accord peut être hérité. Exiger une note et une absence d’accord explicites. Une carte périmée ne doit plus jouer, y compris si Live Rec a modifié la hauteur lue entre deux calculs. La dose est alors coupée et l’écran revient à 0 %. Sur une source inchangée, Save reprend la carte publiée pour l’écoute. Une proposition identique à la base ou une dose arrondie à zéro garde la graine. Deux Save consécutifs doivent permettre de retrouver la proposition en redosant. Les essais du compteur de Cycles distinguent le premier pas de grille, les frappes au clavier et les rappels Repeat.

**Attention après Undo.** Sur l’essai séparé p4, les trois profils ont retrouvé la note par Redo quand on a ouvert Randomize à 0 % puis quitté la page sans écrire. Avec un Save à zéro entre les deux, les trois ont indiqué **No more Redo available**, avec Vary comme avec **Sample In Folder** d’origine. Deux Save sans modification des notes ont laissé deux entrées vides. Le troisième Undo atteignait la frappe précédente. Faire Redo avant tout Save. Le message **No change** concerne les notes. Ne jamais retirer une entrée interne de l’historique à l’aveugle.

**Précaution de mesure.** Sur K66 p4, une attente fixe de 250 ms a suspendu le processeur au milieu d’une section protégée. Le [banc des cartes de pas](../cfw/tests/vdev_j58_maps.py) reprend au premier traitement d’entrée avant les injections et contrôle les masques et les écritures. Il n’impose aucune valeur au masque pour obtenir un succès. Sur r1, la comparaison Thin, Swap et Scatter inclut 27 couples de carte et de résultat par profil.

**Rejouer.** Conserver une copie virtuelle neuve par profil, image et commande. Pour [les passages de grille](../cfw/tests/vdev_cycles_grid.py), rejouer Repeat, `--offset`, `--held`, `--late`, `--four`, `--direct`, `--modes` et `--styles`. Dans le [banc de façade](../cfw/tests/vdev_j58_return.py), comparer la commande sans option à `--note` puis `--wait`. Rejouer `--race`, `--zero`, `--empty`, `--history --control`, `--history` et `--history --stock`. Le [banc croisé](../cfw/tests/vdev_j58_cross.py) suit les visites de la piste, la phase de Cycles, les conditions de Fill, les événements Jack et les notes inscrites. Ne pas déduire une validation sur carte ou une appréciation musicale de ces essais.

### Transport et clavier

Le [banc combiné](../cfw/tests/vdev_j58_transport.py) a produit 3 648 visites physiques et 225 paires Jack sur douze parcours. Dix essais supplémentaires ont mesuré 3 072 visites et 194 paires, dont un unisson et des relances avant Stop. La première contre-revue a refusé la preuve à cause des changements de sonde. Après rejeu sur RT et réexamen des témoins, Fable accepte le retour du compteur au premier tour. À 1 ms, RT et K66 ont désarmé Auto Fill. À 5 et 20 ms, RT a vu l’arrêt. Ces valeurs décrivent les essais.

**Couverture partielle du clavier.** La touche 40 a joué 40 pendant que la grille jouait 46. Sur le pas occupé, la frappe ne s’est pas inscrite et la grille a continué. Sur le pas libre, l’enregistrement a supprimé une frappe de grille, sans décaler Cycles. En unisson sur RT, Jack a transmis la fin de la touche avant la réattaque de la grille, dans le même bloc. La suppression sur pas occupé reste non démontrée. Le comportement du récepteur reste à écouter.

### Pile et budgets

Les cadres locaux de `cfw_line_param` et de `cfw_vary_live` prennent chacun 32 octets par profil. `cfw_rnd_mod` en prend 32, 40 et 40. Le segment statique mesuré de la préécoute Vary totalise 208, 240 et 240 octets. Les 44 paires d’objets relues concordent avec les mesures. Le dernier mot de l’état global sert de garde sur K66. Les 24 octets libres bruts laissent donc 20 octets effectifs sur ce profil.

<a id="verrous"></a>

### P-Lock et Action 1

**Défaut reproduit sur les trois profils B02 r1.** En MIDI, tenir le pas, toucher Chance, sélectionner Action 1 et choisir Rnd Note, puis cliquer l’encodeur. Malgré **P-Lock added**, le troisième pas a déclenché 66 et envoyé deux fois le CC 74 de valeur 14. Après avoir réglé Action 1 sur Play Step sans retirer le verrou, la note est restée muette et le filtre a été envoyé une fois. Le témoin sans verrou rejoue la note. La première sonde mêlait la préécoute des pads et la lecture. Le rejeu vide les événements avant Play et distingue les deux.

Un pas construit artificiellement sans valeur propre de Chance peut aussi redevenir audible. Il s’agit d’un cas différent. Les 33 526 pas actifs des 352 motifs des 27 projets d’usine examinés possédaient tous une valeur de Chance et d’Action. Aucun ne portait le drapeau P-Lock. Les gestes de saisie et de Live Rec contrôlés ont également conservé Chance. Ne pas modifier le format de projet sur la base de cette seule construction.


### Contre-épreuves et arbitrage de B02

La revue d’ensemble a repris 171 essais ciblés et 19 captures. Elle admet la jonction en émulation et refuse la diffusion. Le banc de transport doit être rejoué avec une version unique de la sonde. Le bilan ci-dessus corrige l’inversion des nombres d’objets RT et K66. Les deux guides préviennent que l’inscription par Live Rec peut effacer la proposition. Les indicateurs et le retour de Save à l’accueil restent à corriger sur une nouvelle image. Une coche ne prouve pas l’enregistrement d’un motif.

**Le défaut P-Lock précède Vary.** Le même banc de façade a échoué de la même façon sur A01, B01 et B02, trois profils par version. Il a distingué les préécoutes antérieures à Play du transport lui-même. Sur les 384 visites de pas verrouillés en huit canaux, B02 a produit 363 envois voulus, plus 252 attaques et 252 envois en double. Après la première correction B2L p1, les 363 envois sont restés et les 252 attaques supplémentaires ont disparu. Les 384 visites des pas ordinaires entrelacés sont identiques. Les pistes Sample des trois profils et le synthé 1 de Play+ ont également reproduit la double application et la réattaque sous Rnd Note. Ces essais ne mesurent pas l’effet sonore.

**Deux problèmes distincts.** Même sans double envoi, les douze tirages perdus de Rnd Cutoff CC dans la matrice sur les trois profils ont encore modifié le filtre. Les actions secondaires de filtre n’ont produit aucune des douze modulations attendues pour chacune des paires 2 et 3. Cette anomalie motive une seconde correction. Éviter les actions aléatoires sur des pas P-Lock dans ces versions. Avec Chance Always, le témoin Play Step a appliqué le réglage sans nouvelle note.

## B2L

Deux [guides de jeu](jam-b2l.fr.md) accompagnent le correctif des verrous et les avertissements de Vary. Le premier prototype B2L p1 supprime l’attaque indésirable. Le deuxième publie les décisions des trois paires pendant l’application des contrôleurs et les retire au retour du verrou. Le troisième annonce la perte de Redo sur les Save sans effet de Vary et corrige le signal d’erreur. Les trois essais affichent B2L. Utiliser l’empreinte du paquet pour les différencier.

Sur les trois profils de p2, les 48 visites par profil du [banc de CC](../cfw/tests/vdev_plock_cc.py) ont vérifié le tirage de chaque paire, les fins de notes, les valeurs après un échec et les octets des pas. Dans la matrice complémentaire, les douze échecs de Rnd Cutoff CC ont conservé la valeur attendue. Les paires 2 et 3 ont chacune effectué douze tirages sur douze gains, aucun sur leurs douze échecs. Les quinze témoins Sample et synthé ont reproduit les événements et les horaires de p1. La préécoute à l’édition reste distincte du transport. Rnd Repeat reste un cas à part.

Avec filtre actif en do majeur, la carte Vary de p2 a enregistré 68, 61, 63 et 63 sur le banc RT. Jack a émis 69, 62, 64 et 64, avant Save puis à la relecture. Le [test du filtre](../cfw/tests/vdev_j58_live.py) vérifie séparément l’inscription des hauteurs, la sortie du séquenceur et le retour par Undo puis Redo.

### Mesures du candidat B2L p3

| Mesure en octets, sauf indication | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Somme des écarts de taille par région depuis B02 r1 | +96 | +104 | +102 |
| Marge du bloc ajouté | 1 736 | 1 364 | 7 896 |
| Objets de mesure identiques | 52 | 47 | 50 |
| Cadres locaux de pile de décision, envoi, modulation Chance | 48, 40, 56 | 48, 40, 56 | 48, 40, 56 |
| Chemin statique de chargement des réglages | 2 948 | 2 960 | 2 960 |
| Save de 64 hauteurs MIDI, profondeur observée depuis l’appel | 832 | 864 | 864 |
| Même Save, passages du compteur pendant les deux fenêtres protégées | 5 142 puis 69 | 5 142 puis 69 | 5 138 puis 62 |

Les cadres locaux ne donnent pas la hauteur maximale de pile. Les compteurs de l’émulateur ne donnent pas la durée réelle du masquage des interruptions. Les décisions de Chance empruntent un état existant et le libèrent au retour de l’application des contrôleurs. La seconde banque peut appeler le modulateur d’origine jusqu’à quatre fois pour chacun des huit paramètres. Mesurer ce cas sur carte.

**Identité du prototype.** L’image Play+ a pour SHA-256 `d65d689321dc11c3188935aba93fc337293ebfed2250d9ba6d88c3211dcdeed2`. Pour les deux profils Play, le paquet commun a pour SHA-256 `430103ef85dc87fa9380effc2bfc11f1fb681289cbcbba432ce633c7f121b590`.

**Façade.** Six essais sur p3 ont confirmé que Save depuis l’accueil avec Vary actif inscrit encore la proposition, et que Save avant Shift l’inscrit dès la première pression. Les trois profils restituent la grille après Undo puis Redo. À zéro le message précise maintenant la perte de Redo. Le nouveau texte n’empêche pas l’entrée vide dans l’historique. La simulation de changement de source à l’instant de Save utilise une injection volontaire. Les trois messages de refus de source sont signalés en rouge.

**Limites sur les valeurs.** Sur RT, en huit tours de p2, placer Rnd Repeat sur une note ordinaire a altéré cinq valeurs du CC 74 du P-Lock voisin. La variation a suivi la piste portant Rnd Repeat, même sans répétition audible. La même interaction a été reproduite sur p1. En attendant une règle vérifiée pour le modulateur d’origine, éviter Rnd Repeat sur toute piste qui exige des valeurs exactes. Sur les essais ordinaires sans verrou, les traces p3 correspondent à p1 sur Play+ et RT. Sur K66, les 96 visites de grille ont conservé leurs positions et leurs dates, avec quatre répétitions au lieu de six et des tirages différents. Deux exécutions p3 ont donné la même trace.

**K66, lecture sans P-Lock.** Le premier tirage du modulateur utilise l’heure simulée au bloc 15. Sur p2 et p3, les deux lectures de SysTick expliquent des valeurs initiales de 23 294 766 et 23 294 237 à la même milliseconde. La graine d’aperçu est distincte. La première différence en sortie du modulateur touche le Pitchbend puis le filtre. Les 93 lectures du générateur sur la grille se répartissent de façon identique. Chaque rappel Repeat ajoute trois lectures. Sur les 96 visites de grille, les décisions et la présence de notes et de contrôleurs concordent. Les répétitions s’ajoutent à ces visites. Les 98 paires de notes de p2 et les 96 de p3 sont équilibrées. La cause du décalage d’horloge initial et le comportement de la carte physique restent à déterminer.

**Clavier.** Sur p2, les trois profils ont distingué la rangée sélectionnée de la rangée temporaire de lecture. En Live Rec, avec le premier pas de MIDI 1 occupé, MIDI 2 vide et des tours de 4 et 3 pas, le style Loud de MIDI 2 seul a envoyé la touche de MIDI 1 à 124 sur Jack 1, sans inscription. Le témoin sans style a émis 100. Sur RT, B01, B02 et p2 ont donné la même trace. Sur pas libre sous Loud, la vélocité 124 à la sortie a laissé 100 dans le pas, rejoué à 100 après désactivation de Cycles. Conserver la règle actuelle dans ce prototype. Pour une vélocité de clavier prévisible, couper Cycles avant la prise. Avant tout changement de routage, essayer aussi une deuxième piste occupée et plusieurs touches à la fois.

### Contre-épreuve sur la valeur finale du filtre

**Régression sur B2L p3.** Dans la matrice à huit canaux, suivre le dernier CC 74 reçu après un échec de Rnd Repeat. Le banc a obtenu cinq visites de ce type par profil. Sur les quinze visites, B02 r1 envoyait deux valeurs et terminait à 45. La première valeur était parfois erronée. Sur B2L p3, un seul envoi subsiste, mais il finit six fois à une autre valeur. Play+ et RT ont envoyé 29 à deux reprises chacun, K66 a envoyé 22 puis 30. Les tirages et les temps peuvent varier entre les images. Les six écarts sont des observations de ce parcours. Ils ne donnent pas une probabilité en concert. Laisser de côté le kit B2L p3 et ne pas activer Rnd Repeat sur une piste exigeant un filtre précis, même sur une note voisine.

**Témoin K66 à tirage identique.** Sur la matrice sans verrou, le simulateur traite différemment une interruption à 158 ms de l’amorçage. Des démarrages neufs reproduisent les deux traces. Dans quatre essais distincts, imposer en RAM la même valeur de départ après initialisation, sans toucher à l’horloge, a rendu les traces identiques pour les deux versions. La valeur de p2 redonne 1 255 événements, dont 310 appels Jack et six répétitions. La valeur de p3 redonne 1 231 événements, dont 304 appels Jack et quatre répétitions. Cet essai forcé ne résout pas la régression sur les pas verrouillés.

**Revue d’intégration.** Après lecture des sources, de dix captures et des registres, Fable accepte une PR en brouillon. Son objection sur le deuxième envoi de B02 s’est vérifiée après cette revue. Les 141 scénarios de régression et les 261 essais ciblés positifs, dont neuf parcours du séquenceur, ne portaient pas sur cette valeur finale. Chacun des trois profils a fourni 87 résultats et 144 captures pendant ces essais. Les captures supplémentaires **Session saved** et **Session recalled** montrent les deux confirmations. Un message de verrou seul ne permet pas de déduire la piste ou la valeur envoyée.

## B2D

**[Cycles par degré](slices/j52.fr.md), variante isolée de B02.** Sur MIDI 1 en do majeur, choisir Base, Up 1, Base et Down 1. Une note 60 devient 60, 62, 60, 59, puis 60. Les répétitions ne font pas avancer le tour. Un mode qui revient souvent au premier pas peut changer de degré plusieurs fois par mesure. Les styles utilisent quatre lignes existantes du menu, de neuf à douze crans depuis Base. Ils restent absents de B2L.

**Filtre et accords.** Calculer le degré avant le filtre. Avec un do dièse inscrit et le filtre en do majeur, la suite Base, Up 1, Up 2, Down 1, Base a produit ré, ré, mi, do, ré. Up 1 peut donc sembler sans effet. En ré majeur, la note inscrite était déjà un ré. Les résultats 62, 66, 62, 59 et 62 pour Base, Up 2, Base, Down 2 et Base vérifient le changement de tonique. Pour les accords, décaler la fondamentale seule et garder les intervalles. Avec ou sans filtre, le relevé Jack donne 74, 78, 81 puis 62, 66, 69 en mode arpège. Le fa dièse reste hors de do majeur. Pour rester dans la gamme, essayer une ligne monophonique.

**Unisson.** Quand le début du nouveau tour rejoint la note encore tenue, la première tenue passe de 215 ou 216 à 43 ou 44 blocs. La deuxième garde 344 blocs sur les trois profils. La fin de la première précède la nouvelle attaque dans la liste des événements du même bloc. Cette liste ne mesure pas leur séparation à la sortie physique. Step ARP peut encore émettre deux fins ensemble.

**Portée.** Les 57 premiers essais comptent 30 contrôles de degrés et 27 contrôles des comportements existants. Trois essais supplémentaires comparent le filtre en Base et Up 1 et mesurent une autre tonique. La note enregistrée à 40 peut revenir à 41 sur la grille en chromatique. Isoler encore l’effet du degré après Vary. Reprendre les modes non linéaires, les accords, les pas incomplets et la pile avant toute intégration. Le prototype conserve les limites P-Lock de B02. Après la contre-revue, neuf rejeux ont contrôlé les quatre styles du clavier, l’ordre des fins de notes en monophonie et les accords avec et sans filtre. Le clavier direct est resté à 40 avec les quatre tours sur Up 1. Dans l’essai Step ARP, la note 74 a été réattaquée avant sa fin, puis deux fins sont arrivées ensemble. Fable admet l’étude privée isolée et refuse son intégration à B2L.

**Budget.** La somme des variations de taille des régions vaut 162, 152 et 148 octets sur Play+, RT et K66. Jam garde ses 4 116 octets sur 4 120. La zone font2 de Play+ n’a plus de marge. Le cadre supplémentaire de calcul des degrés prend 32, 40 et 40 octets. La consommation maximale avec les interruptions reste à mesurer.

## B2R

**[Répétitions et filtre](jam-b2r.fr.md).** Sur la deuxième banque, le verrou doit envoyer la valeur du filtre déterminée pour le pas courant. Sur B2L p3, un effet de répétition de la note précédente pouvait encore réduire cette valeur après le calcul de Chance. La baisse suit la piste quand on échange les canaux Jack. Il suffit d’un Repeat programmé pour la reproduire sur les trois profils. Une répétition audible n’est pas nécessaire.

### Correction et limite

Dans [le traitement du verrou](../cfw/src/mod.c), neutraliser les seuls sélecteurs 9 et 10 de l’effet précédent pendant l’envoi du paramètre de filtre. Rétablir le sélecteur au retour si le champ contient toujours zéro. Conserver le tirage autorisé, la table de l’instrument, les sept autres contrôleurs et les répétitions de la note ordinaire. Le traitement Sample reste séparé. Aucun champ de projet ou de session ajouté.

L’octet de l’objet de lecture est identifié par les observations sur les trois versions de base. Il ne suffit pas à lui seul pour prédire la valeur du filtre. La modification et la restauration ne sont pas atomiques. Une écriture concurrente de zéro serait indiscernable de la valeur provisoire. Vérifier la préemption et la pile en interruption sur les cartes. **Le cas de deux notes ordinaires reste ouvert.** Sur RT, B02 r1 et B2L p3 reproduisent les mêmes cinq écarts en huit tours sans verrou. Sur K66, neuf visites ordinaires de B2R sans tirage direct de coupure ont changé la valeur attendue avec un sélecteur 9 ou 10. Éviter les effets Repeat sur une piste exigeant des valeurs précises à chaque note.

### Reproduire sur les trois profils

1. Sur [le banc à deux pas](../cfw/tests/vdev_plock_repeat.py), exécuter `--plain`, la commande sans option et `--fixed` sur des démarrages indépendants. Sans Repeat, les trois témoins de p3 passent. Avec Rnd Repeat, les écarts sur la piste concernée touchent respectivement trois, cinq et six visites sur huit. Les deux types fixes 6 et 7 sur grille 4 exposent aussi le défaut. Les neuf essais sur B2R donnent chacun 24 verrous silencieux avec CC 74 exact et des fins de notes appariées.
2. Sur les huit canaux, suivre chaque verrou, y compris les paires 2 et 3. Les 15 échecs ciblés de Rnd Repeat terminent à 45. Les 363 envois concordent avec la décision de Chance et la sortie du modulateur, dont 303 sans tirage de filtre. Les 61 neutralisations ont toutes rendu le sélecteur dès le paramètre suivant. Les sondes vérifient 16 octets, sans prouver l’absence de tout effet de bord.
3. Sur RT, le témoin à huit contrôleurs a transmis 400 CC, dont 192 applications sur 24 verrous. Les cinq corrections conservent les sept autres contrôleurs. La commande Velocity de Randomize à 100 % a donné 63 sur les notes ordinaires de MIDI 6, contre 80 sur les témoins. Avec Rnd Cutoff en plus, le pilote a reçu les trois tirages voulus, 92, 33 et 29.
4. Sur le banc des décalages de pas et des répétitions programmées, les douze pas verrouillés par profil sous Always ont envoyé chacun un CC sans attaque. Les pas ordinaires ont bien été décalés ou répétés. Ce constat est limité au premier passage de ce motif.
5. Le lecteur Sample et le synthé de Play+ ont été comparés sur 15 parcours. Les événements concordent. Sur deux parcours Sample K66, la comparaison stricte du lecteur a échoué avec 89 relevés contre 90. Les relevés communs sont identiques, Stop est au bloc 77. Prolonger la fenêtre de 5 ms après Stop a retrouvé le bloc 113 à l’identique. Ce contrôle ne qualifie ni le son ni la précision temporelle sur carte.

### Écarts entre images

Les matrices Jack de Play+ et RT ont reproduit les observations de B2L p3 avec neutralisation expérimentale de l’effet. Sur K66, la comparaison intégrale échoue dès le bloc 58, avant la première neutralisation au bloc 187. Les 256 visites de grille concordent sur leur position, le bloc et les décisions. Les 19 écarts de valeurs de verrou portent tous sur des tirages autorisés de Rnd Cutoff. Au bloc 618, la valeur inscrite 45 a donné 73 et le pilote a bien reçu 73. Exiger 63, tiré sur une autre image, aurait masqué le résultat du modulateur. Le témoin sans verrou confirme que la même valeur initiale imposée dans les deux sens rétablit la même trace sur le motif étudié. Les mesures sur K66 ne valent pas une équivalence générale.

### Coût du correctif

| Mesure en octets, sauf indication | Play+ | Play RT | Play K66 |
|---|---:|---:|---:|
| Variation du bloc ajouté depuis B2L p3 | +64 | +56 | +56 |
| Reste dans le bloc ajouté | 1 672 | 1 308 | 7 840 |
| Reste dans la zone des noms | 122 | 3 199 | 1 331 |
| Cadre local de `cfw_mod_lock`, inchangé | 40 | 40 | 40 |
| Chemin statique de lecture des réglages | 2 948 | 2 960 | 2 960 |
| Objets de mesure identiques à la construction | 52 | 47 | 50 |

Les structures Jam, modulation, sauvegarde et état global restent à 4 116 sur 4 120, 9 884, 2 376 et 232 sur 256 octets. Ces tailles ne s’additionnent pas toutes. La pile maximale, les délais de traitement des contrôleurs et la part de l’interruption audio restent inconnus sur carte.

Le SHA-256 de B2R r1 sur Play+ est `42fb88abab77883e6baeeace11ecbce26575643c9d63764ef6d61882ba469fad`. Celui du paquet commun Play RT et K66 est `98a5f4abbf2d6c304c39c479a89529df177ba184a111361fdcca8f81567705c7`.

### Façade, USB et synthé

La façade virtuelle a reproduit la suite du [guide](jam-b2r.fr.md) sur les trois profils. Une première sonde supposait une valeur nulle pour une coupure absente. Une deuxième retouchait le pas avant Play et ne voyait plus le verrou. Le dernier essai vérifie que le deuxième pas est actif et verrouillé au lancement. Le pilote voit une seule valeur de 45. La préécoute des pads est séparée.

Le [banc des deux destinations](../cfw/tests/vdev_plock_ports.py) exerce les types fixes 6 et 7 sur grille 4. Lancer la commande sans option, puis avec `--six`. Sur Play+, ajouter les mêmes deux essais avec `--synth`. Sur chacun des quatre passages de chaque essai, le filtre du verrou à 53 a produit 35 sur B2L p3 et 53 sur B2R r1. Cela couvre 24 envois au pilote USB sur les trois profils et huit à la macro CC 105 du premier synthé de Play+. Les fins de notes sont appariées. Cela ne mesure ni les octets sur la prise USB, ni le son rendu, ni les autres synthés.

### Priorité de Filter CC

**Conserver la priorité de la préécoute de Randomize.** À 0 % sur Play RT, le verrou à 91 arrive trois fois à 91. À 100 %, le pilote reçoit 107 trois fois, avec ou sans Rnd Cutoff. Les trois tirages du pas, 33, 90 et 89, sont visibles avant la préécoute. La note suivante passe de 85 à 60. Sur B02 r1 et B2L p3, la note passe aussi à 60. Sur le verrou, le premier tour donne 107 puis les deux suivants donnent 71 sous l’effet de la répétition précédente. B02 peut en plus doubler le message. L’essai ne définit pas la courbe entre les deux extrêmes. Écouter séparément la paire avec Filter CC à 0 % et la préécoute avec une dose choisie.

Sur le motif à huit contrôleurs, les pilotes reçoivent 384 messages sur Play+, 400 sur RT et 424 sur K66, hors arrêt général. Dans chacun des trois essais, les 24 verrous transmettent les huit valeurs voulues, dans l’ordre et sans attaque. Les autres messages proviennent des notes. Sur les deux profils ajoutés et les six essais de panneau sur RT, les 102 verrous donnent 438 applications. Les 21 neutralisations rétablissent les 16 octets observés avant la lecture suivante. Ces comptages recouvrent une partie des mêmes passages.

### Contrôles de départ sur K66

Sur le motif mixte à huit pistes, les deux images intactes ne commencent pas sur le même tirage. Deux témoins et six simulations croisent le départ et le traitement du sélecteur. À départ commun, les décisions et les événements observés concordent, à l’exception de 15 valeurs de filtre sur les 121 verrous avec le départ de p3 et de huit sur 121 avec celui de r1. Au bloc 618, la correction rétablit 63 au lieu de 47 avec le premier départ, 73 au lieu de 48 avec le second. Le pas est réglé à 45 et son tirage de filtre est autorisé. Le but est de conserver ce tirage. Les 6 246 et 6 248 appels de modulation sont comparés séparément pour les deux départs. Le forçage en RAM appartient au banc des simulations croisées.

### Notes ordinaires avec huit contrôleurs

Sur Play+, trois valeurs de filtre verrouillées changent parmi 880 événements de la trace entre p3 et r1. Deux envois de 29 et un de 30 reviennent à 45. La note ordinaire de MIDI 6 au bloc 574 envoie 28 au lieu de 85 sur B02, B2L et B2R.

Sur K66, ce motif initialise la modulation à 23 419 251 sur p3 et 23 419 282 sur r1. Avec le premier départ, les deux images envoient 85 au bloc 575. Avec le second, les deux envoient 28. Les deux témoins réécrivant la valeur initiale de leur propre image reproduisent les lectures intactes. En croisant les départs, six messages de filtre verrouillé sur MIDI 6 reviennent à 45 dans chacun des deux essais. Le reste des traces concorde sur 952 et 970 événements comparés respectivement, y compris les répétitions. La baisse sur la note ordinaire est donc reproductible sur les versions précédentes. L’écoute de cet effet reste à qualifier. Aucune généralisation à une autre suite de tirages.

### Coût réel à vérifier sur carte

Le second contrôle des objets de compilation retrouve les six placements de B2L p3 et B2R r1. Seule la section de `cfw_mod_lock` change de taille. Elle atteint 240 octets. Conserver la disposition actuelle. Un ajout de 128 octets dans la zone de `rnd.c` dépasserait la marge de Play+ même s’il reste 1 672 octets dans le bloc ajouté. Les 24 octets bruts de l’état global n’en laissent que 20 utilisables sur K66 à cause du dernier mot de garde. La structure Jam dispose de quatre octets. Pour Vary, le banc qui écrit 64 hauteurs MIDI sur une grille de 1 024 pas mesure une fenêtre de 5 142, 5 142 et 5 138 passages d’instruction. Les écarts de pile mesurés depuis l’appel valent respectivement 832, 864 et 864 octets, sans préemption.

**Sélecteur de filtre.** Dans les trois objets, le calculateur accède au sélecteur par un autre pointeur vers la même mémoire. Copier uniquement l’argument de l’application ne suffirait donc pas. Sur les pistes MIDI 6 et 7, les 17 neutralisations observées parmi 1 598 accès comprennent deux lectures au même site natif avant la relecture et la restauration. Les neuf fenêtres instrumentées donnent de 1 776 à 2 439 notifications d’instruction entre les deux écritures, application et pilote Jack compris. Le coût local ajouté pour un seul filtre avec rampe est de cinq instructions sur le chemin comparé. Les deux décomptes ont des périmètres différents. Aucun ne donne la durée en microsecondes.

**Préemption.** Le banc exécute le rappel audio sans interruption imbriquée. La relecture conditionnelle ne protège ni un lecteur qui observe zéro ni une écriture concurrente entre lecture et écriture. L’état Chance partagé comporte une limite antérieure. Les trois compilations publient le pointeur du pas avant le masque des décisions. Vérifier les contextes et priorités de tous les lecteurs et écrivains, les appels imbriqués et le maximum de pile avant toute qualification. Un simple masquage de tout l’appel indirect risquerait de retarder l’audio ou le MIDI. Aucun changement de priorité ni de masque dans B2R.

### Campagne sur les deux images figées

Les 141 scénarios généraux passent sur les trois profils, respectivement 47, 46 et 48. La simulation d’une heure donne 31 003 paires de notes par profil. Le séquenceur de huit pistes sur 72 secondes et trois transports donne 4 608, 4 632 et 4 608 paires. Chaque profil termine les 300 actions de stress. Les contrôles approfondis de Chance sans interface donnent 54 sur 54 sur chacun. Les 63 ouvertures de sets d’usine passent, 27, 18 et 18. Les 33 contrôles de formats, 12 essais FAT, six créations et trois premières sauvegardes passent aussi. Les options absentes restent neutres sur les jeux testés. Ne pas écraser les originaux. Les créations Jam peuvent nécessiter ce firmware.

Après la contre-revue temps réel, un contrôle indépendant de la répétabilité des sondes compare 154 verrous aux valeurs prévues ou aux tirages admis. Le pilote Jack donne les 126 valeurs programmées et les 28 tirages. Au bloc 187 de MIDI 6, les trois profils envoient 45 sur B2R au lieu de 33, 33 et 22 sur p3. Ces cas recoupent les bancs précédents.

Les 270 exécutions ciblées passent, 90 par profil et 144 captures de contrôle par profil. Ce registre regroupe neuf témoins sur Repeat, neuf essais de pas et 252 autres exécutions. Les neuf essais de pas apparaissent aussi en complément des 141 scénarios dans le registre général. Ne pas les compter deux fois. Les 432 captures de test restent distinctes de la [galerie pour les musiciens](screenshots.fr.md). Les neuf essais de répétition et les huit essais USB et synthé ont donné les mêmes résultats après mise en forme des deux bancs de test.

### Contre-revue du candidat

**Critères renforcés après la revue.** Les 270 exécutions ne suffisent pas à prouver la présence de l’effet sur le verrou ou l’état de Redo. Les deux bancs renforcés ont donc été rejoués, sans toucher aux images. Les 30 comparaisons ci-dessous recoupent la campagne.

- Sur Jack, vérifier le sélecteur à l’entrée de chaque verrou, avant tout envoi. En mode fixe, chacune des deux rampes atteint sept fois sa piste sur les trois profils. Avec Rnd Repeat, les verrous de MIDI 6 rencontrent les deux rampes trois fois au total sur Play+, cinq sur RT et six sur K66. Sans Repeat, aucun verrou exposé. Les six essais avec effet échouent sur p3 et passent sur r1. Les six essais sans effet, trois par version, passent.
- Au retour de Vary, le banc d’historique impose désormais le contenu exact de la grille après Redo. Sur les trois profils, pour Vary comme pour le type d’origine, les six contrôles sans Save retrouvent l’édition. Après Save à 0 %, les six autres restent sur l’état annulé. Ce dernier résultat décrit une perte de Redo, pas une protection de l’historique.

**Ce que les témoins ne démontrent pas.** La baisse de 85 à 28 du motif à huit contrôleurs se produit sur la note qui porte l’effet. Pour la transmission de l’effet entre deux notes ordinaires, se reporter au banc distinct sans verrou. Aucune attribution à la version d’origine sans témoin sur cette image. La trace ordinaire de K66 échoue au critère initial d’identité intégrale entre versions. Les comparaisons à départ commun et les deux prolongations de lecture après Stop restent des essais complémentaires. Un seul passage de façade ne démontre pas qu’une rampe a atteint le verrou. Les essais ne couvrent pas toute combinaison de décalage, de tirage de filtre, de contrôleur réaffecté ou de synthé. L’ouverture des 63 sets ne garantit pas la restitution de tous les motifs.

La revue Fable high admet une PR expérimentale avec ces réserves. La contre-revue du test de sélecteur, du test de Redo et des guides lève les demandes pour le brouillon de PR et la conservation privée. Les seuls témoins de type d’origine à zéro utilisent l’image B2R. L’origine de la perte de Redo ne peut pas être déduite de ce constat. La qualification physique reste ouverte. Le dossier privé Play+ indique le commit de base, l’arbre local, les empreintes des correctifs et l’absence des images RT et K66.

**Vérification complémentaire de la rampe 9 sur Play RT.** Le témoin à deux pas met le type Repeat 6 et la grille 4 sur la note de MIDI 6 et garde Velocity à 100 % dans Randomize. Une même configuration a été jouée sous B2L p3 et B2R r1 depuis des démarrages indépendants. Les empreintes des pas, les réglages et la graine de préécoute concordent entre les deux images pour chaque essai. Après la première visite sans rampe, les tirages de filtre du verrou donnent 33 et 29, puis 50 et 122 après relance. Le pilote de p3 a reçu 22 et 19, puis 33 et 81. B2R a transmis les quatre valeurs tirées. Le témoin Play Step retrouve 91 au lieu de 60. Les vélocités de la note sont 63, puis 40 après relance, sur les deux versions.

Le critère initial de sortie nominale sur toutes les notes ordinaires échoue ici aussi. La note porteuse de la rampe passe de 85 à 28 sur les deux images dès son premier passage. L’analyse sépare donc ce cas du verrou. Ce contrôle supplémentaire ne couvre qu’une phase, quatre tirages exposés et aucun rappel audible. Il n’établit ni l’indépendance des tirages ni le résultat sur une autre machine.

### Interruption simulée pendant la correction

L’essai complémentaire porte sur un seul verrou, MIDI 6 au bloc 187. Sur K66, le banc a choisi deux instants pour servir une requête UART4 déjà en attente pendant le traitement du filtre. Le gestionnaire de l’image n’a pas touché au sélecteur ni au contexte Chance surveillé. Lors de l’intervention avant relecture, les octets transmis comprennent bien le CC 74 à 45. Déplacer artificiellement un appel de SysTick sur chaque profil conserve les sorties musicales observées. Les horloges divergent et les chemins d’exécution ne sont pas tous identiques.

Avec la réservation modélisée de 104 octets, l’écart de pile depuis l’entrée de la décision atteint 484 octets sur K66 pour UART4 au point bas. Pour SysTick au point bas, il atteint 480, 496 et 504 octets sur Play+, RT et K66. Ces chiffres excluent les appelants, les imbrications multiples et la pile déjà engagée lors de l’entrée audio.

**Écriture artificielle.** Remplacer le sélecteur par 9 juste avant le lecteur natif du filtre suffit à transformer 45 en 22 sur Play+ et RT, et en 16 sur K66. Cette écriture peut aussi se perdre juste avant l’un des deux stockages. Aucun des gestionnaires observés n’a fait cette écriture. Ce témoin montre la conséquence possible d’une concurrence. Il ne prouve pas qu’elle existe sur les machines. Vérifier les autres contextes, notamment USB, les priorités, la pile complète et les délais sur carte.

**Comparaison à bloc commun.** En fin de série sous SysTick déplacé, les deux lectures de RT ne sont pas au même stade. Le témoin s’arrête avec une demande audio en attente, l’autre lecture a traité le bloc 210. Le tampon diffère sur les 16 pistes. Au même numéro de bloc, 208 et 209 sur RT et K66, puis 210 sur K66, les empreintes des zones surveillées concordent. Les écarts de mémoire complète restent mesurables. Cette comparaison ne prouve pas l’équivalence temporelle.

**Derniers contrôles des bancs.** Le rejeu complet des 30 comparaisons renforcées depuis des copies neuves reproduit les mêmes empreintes de tests et de journaux. Les trois profils passent également les 31 contrôles de Randomize et les 26 contrôles génératifs. Les comparaisons de Vary sur dix graines par banque partent explicitement de la dose zéro pour chaque graine. Les journaux du banc génératif et de Vary sont identiques à ceux des premiers essais.
