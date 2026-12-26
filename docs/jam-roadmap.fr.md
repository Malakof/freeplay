# FreePlay Jam · Feuille de route vers la bêta 1.0

[English](jam-roadmap.en.md) · [Guide du fork](../README.fr.md) · [Vérifications sur machine](TESTING.md) · [Prototypes](jam-refinements.fr.md) · [Comparaison avec envyu](jam-j18-envyu.fr.md)

**Cap sur une variation que l’on peut entendre, comparer et abandonner pendant la lecture.** La bêta publique reste J19. J20 à J27, J24M et J31 à J33 sont sur `main` depuis la [PR nº 6](https://github.com/Malakof/freeplay/pull/6). Les [PR nº 9](https://github.com/Malakof/freeplay/pull/9) puis [nº 8](https://github.com/Malakof/freeplay/pull/8) ont intégré J42a, J44a et l’identification J43 dans `main` (`ee5604a`). [A01](jam-a01.fr.md) poursuit les rangs 1 à 3 avec les renversements, le menu et la protection des projets. Le [suivi des mesures](jam-campagne.fr.md#a01) distingue émulation et essais sur carte. [B01](jam-b01.fr.md) expérimente le Fill tous les quatre tours sur les trois profils.

[Priorités par lot](#priorités-par-lot) · [Architecture et parcours](jam-integration.fr.md) · [Mesures et essais](jam-campagne.fr.md) · [21 fiches et carte de façade](jam-ergonomie-live.fr.md#tranches)

**[Essai B2R](jam-b2r.fr.md).** Après Repeat, le filtre du pas verrouillé suit la décision de Chance. La préécoute globale Filter CC peut encore remplacer cette valeur. Traiter séparément les notes ordinaires. [Essais et coût](jam-campagne.fr.md#b2r).

**[Correction B2L](jam-b2l.fr.md).** Avant les nouvelles fonctions, rejouer les verrous, les actions de Chance et les retours de Save. La régression de la valeur finale du filtre sous Rnd Repeat bloque le kit p3. [Mesures](jam-campagne.fr.md#b2l).

**[Essai B02](jam-b02.fr.md).** Vary ramène le dosage à zéro sur une source périmée. Le bouton Save à zéro préserve le tirage mais peut supprimer Redo. Cycles compte les visites du premier pas avant le filtrage de Live Rec. La variante B2D isole les degrés de J52. Previous reste à étudier. [Suivi du lot](jam-campagne.fr.md#b02).

**Ce que contient B2R.** Depuis `ee5604a`, cinq lots ont quitté l’étude. Auto Fill (J57) et Vary (J58) sont réunis dans B2R. Le test de [Line sur 35 attaques](jam-j17.fr.md) (J72) passe en émulation. Les [degrés de Cycles](jam-campagne.fr.md#b2d) (J52) et les [épingles du Slicer](jam-campagne.fr.md#b2s) (J65) restent dans deux prototypes séparés. Les captures montrent aussi ces essais. Les anciens sets gardent leurs valeurs par défaut. Les 63 ouvertures de sets d’usine en émulation ne vérifient ni leur lecture complète ni le son.

## Critères de la bêta 1.0

**La bêta 1.0 couvre les 62 lots après J19**, de J20 à J80 avec J24M. Les priorités ordonnent le travail. Les versions intermédiaires servent aux essais. Les 21 fiches P1 et P2 sont incluses dans ces 62 lots. J71 réutilise Randomize et doit encore passer son contrôle par paramètre.

| Priorité | Lots | À étudier | Prototypes | Autres états |
|---|---:|---:|---:|---|
| P0 · Fiabilité | 14 | 0 | 9 | 4 implémentés, 1 à mesurer sur carte |
| P1 · Jeu immédiat | 9 | 4 | 4 | 1 testé sur les trois profils émulés |
| P2 · Extensions | 12 | 11 | 1 | |
| P3 · Usages ciblés | 15 | 15 | 0 | |
| P4 · Recherche et réemploi | 12 | 11 | 0 | 1 couvert par l’existant |
| **Total** | **62** | **41** | **14** | **7** |

**Lire l’avancement.** « À étudier » inclut les propositions déjà arbitrées dont l’usage complet reste à démontrer. « Prototype » peut concerner un essai séparé, comme les degrés de Cycles ou les épingles du Slicer. Le [tableau des 62 lots](#priorités-par-lot) indique l’état, la dépendance et le test décisif de chacun. Les [preuves de B2R](jam-campagne.fr.md#b2r) concernent cette image uniquement.

**Pour terminer**, développer et intégrer les fonctions, vérifier ensemble les anciens projets et les réglages neutres, puis jouer les [huit scénarios](jam-ergonomie-live.fr.md#concerts). Le critère de jeu est de faire évoluer deux pistes en dix minutes sans rouvrir le menu, retrouver le motif de départ et garder une idée exploitable. Pour chaque lot de recherche, préciser la cible matérielle et démontrer le comportement avant de le compter comme livré.

Le rang **1a** qualifie l’émulation. Le rang **1b** mesure sur chaque machine démarrage et récupération, projets, LED, latence, pile, charge audio, débit MIDI et comportement des récepteurs. Un échec bloque la diffusion du profil. J29, J41, J51 et J69 exigent ces mesures. Les rangs 2 à 10 peuvent avancer en émulation.

**Anciens sets.** Un réglage absent prend une valeur neutre. Conserver les valeurs reconnues. Sans réglage, garder la polarité bipolaire, Fixed et TRG désactivés, Fill automatique et générateurs coupés, aucun décalage, aucune liaison, aucun CC ni capture. Toute extension doit tester l’ouverture après un autre set, le redémarrage, la première édition et la sauvegarde. La compatibilité va des sets d’usine et des anciens sets vers FreePlay Jam. Les créations qui utilisent les fonctions de Jam peuvent nécessiter ce firmware. Conserver les originaux et enregistrer les essais sous un autre nom. Un fichier inconnu ou illisible doit rester intact. Voir [le protocole de compatibilité](jam-integration.fr.md#compatibilité-des-sets).

## Dix prochaines étapes

L’ordre commence après J42a. Un numéro identifie un usage, une lettre une tranche testable. Chaque vague doit laisser un instrument jouable, toutes les nouveautés désactivables. Les mesures sur carte conditionnent la livraison et les extensions de charge. Les travaux indépendants en émulation peuvent avancer pendant leur préparation.

| Rang | Tranche | À essayer avant de passer à la suite |
|---|---|---|
| 1a / 1b | J24M avec J42b | Rejouer J20–27 et J31–33 sur le candidat, puis mesurer sur carte. Accords, cinq groupes, Echo seul, saturation et Stop sans perte de fin. |
| 2 | J43a | Regrouper les réglages existants et montrer la cible, la phase et la sortie. Retrouver la grille en lecture sans perdre de relâchement. |
| 3 | J44a | Ouvrir les sets d’usine et anciens, isoler les fichiers inconnus. Distinguer réglages de session et rappel futur sans écrire de nouveau champ. |
| 4 | J57a | Un Fill tous les quatre retours au premier pas, avec priorité manuelle. Premier gain musical commun aux deux banques. |
| 5 | J58a → J79a | Écouter Vary sur une piste, revenir à 0 %, Save, Undo et Redo. Previous attend un geste et une mémoire sûrs. |
| 6 | J14 → J52a | [B2D](jam-campagne.fr.md#b2d) teste quatre styles par degré séparément. Écouter les unissons écourtés et les accords hors gamme. Vérifier Vary et les modes non linéaires. |
| 7 | J60a | Tester quatre tours et le gel sur Randomize seulement. Quitter désarme. Préserver la relance de Vary. |
| 8 | J65a | Épingler le kick dans PLACE. [B1S](jam-campagne.fr.md#b1s) couvre la façade. [B2S](jam-campagne.fr.md#b2s) vérifie la coexistence avec Vary par appels directs. Refaire le parcours commun sur les pads. |
| 9 | J28a | Préalable commun avec J55 et J79, contrôler Shift seul puis les deux ordres de relâchement sur la page exacte. Seulement ensuite, essayer la tenue de durée MIDI sur une piste. |
| 10 | J72a → J59a | Arch 7 et Skip 5 vérifiés en émulation sur B01. [Essayer la période de 35 attaques](jam-j17.fr.md) sur machine avant de retenir deux suites fixes de Phrase. |

### Vérification de la RAM avant chaque tranche

Les chiffres de B01 proviennent des images des trois profils. Les demandes sont des hypothèses alternatives. Les structures imbriquées ne doivent pas être additionnées et aucun octet n’est réservé. Vérifier la marge de chaque région, la pile, l’arène M7 et le tas K66 à la première utilisation.

| Structure et état mesuré | Disponible | Demande à arbitrer avant développement |
|---|---|---|
| `jam` · A01 4 076, B01 4 116 sur 4 120 | **4 octets** | J57 occupe 40 octets de plus, car le [décalage des pistes](jam-campagne.fr.md#j57a) interdit un compteur commun. J52a réemploie les quatre emplacements Cycle, J72a et les préréglages J59a visent zéro octet. |
| Même `jam`, autres demandeurs | **Les mêmes 4 octets** | J28a environ 2 hors gestion du geste. J39 1, J41 au moins 2, J66 2, J61 et J62 4 chacun, J29 4 avant suivi de route, J69 au moins 5 avant journaux. J77 demanderait environ 16 octets pour quatre réglages, emplacement à déterminer. J61 peut aussi demander un masque de 8. Ne pas les cumuler. Les 16 octets du compactage expérimental restent à requalifier. |
| `thin_state` · 2 088 dans la modulation | Aucun espace supplémentaire démontré | B02 r1 réemploie les deux plans exclusivement pour J58a. J79a proposerait 4 octets de graine hors Jam plus contexte, J60a environ 4 pour l’évolution hors Jam. Prouver l’emplacement et la coexistence avant développement. |
| `cfw_mod` · 9 884 dont Jam et Thin | Marge à mesurer par profil | J55 estime 4 octets hors Jam. Les lignes de menu ordinaires ajoutent aussi un objet de 96 octets hors Jam par ligne. `mod_save` reste à 2 376. |
| `cfw_state` · 232 sur 256 | 24 octets bruts | Le dernier mot protège le démarrage sur K66, soit 20 octets effectifs. Aucune attribution. Vérifier l’alignement avant tout déplacement. |
| Slicer | B1S isolé, +8 octets | [J65a](slices/j65.fr.md) occupe 912 / 664 / 664 octets sur Play+ / RT / K66. Le bloc ajouté de RT garde 580 octets. Refaire le bilan avant toute jonction. |
| Pile et mémoire temporaire | Aucun transfert entre budgets | Le menu A01 emploie un tampon local de 28 octets. Vérifier la profondeur maximale simultanée, interruptions incluses. Le corps de copie Pulses de 2 432 octets reste indisponible pendant une copie. |

## Versions intermédiaires

- **A · Fiabilité et repères** (1–3). Fermer les contrôles de façade, mémoire et MIDI avant une nouvelle diffusion. Terminer J24 sur LED physiques en parallèle.
- **B · Variations jouables** (4–7). Le Fill, le degré par tour et une proposition Randomize suffisent à construire un refrain. Un seul tirage ou une seule évolution sur la cible.
- **C · Remix et retour immédiat** (8–10). Après ces dix étapes, J62 puis J61 complètent Pulses. J65b ajoute les groupes si les épingles ne suffisent pas. J67 reste reporté après comparaison chronométrée des mutes et solos.
- **D · Retenir une prise**. J39, J28b (copie à l’arrêt), J69a (un tour mono). En parallèle, J34 étend Beat sur Play+. J29 précède les CC de J55, J41 commence par Echo et Loop. Essayer J66 et J77 sans multiplier les voix.
- **E · Approfondissements ciblés**. J44b au premier besoin de rappel, J30, J35–37, J40 puis J69b, J45, J47a, J51, J52b, J54, J56, J64, J68, J76, J78 et J80 selon les essais. Comparer J64 et J58 à l’oreille avant de conserver deux choix.
- **Recherche**. J38, J46, J47b, J48–50, J53, J63, J70, J73–75 demandent un cas d’usage ou un budget démontré. J71 est couvert par l’existant. Aucun emplacement réservé.

## Spécifications des premiers lots

| Lot | Fonction et usage | Difficulté estimée | Essai décisif |
|---|---|---|---|
| [J20](jam-j20.fr.md) | **Pulses On Fill**. Préparer cinq frappes sur 16 pas pendant que le kick d’origine joue. Maintenir Shift et toucher Chance pour entendre la variation. | Faible | Au relâchement, retrouver le rythme au pas suivant sans redémarrage. Vérifier les conditions No Fill, les notes longues, Echo et Strum. |
| [J21](jam-j21.fr.md) | **Hits Mirror**. Pendant Fill, inverser les écarts de hauteur et les accents de la basse. | Faible | Conserver la phase sur un silence et un accord. Libérer la hauteur réellement jouée. Essayer aussi avec J20 actif. |
| [J22](jam-j22.fr.md) | **Repeat et Pulses Follow**. Confirmer une seule copie par contact. Avec Follow et Fill Follow, les nouvelles frappes reprennent le dernier pas jouable non protégé. | Faible à moyenne | Deux crans rapides donnent une seule copie. Une nouvelle prise réarme Repeat. Vérifier les silences protégés, les verrous et Undo. |
| [J23](jam-j23.fr.md) | **LFO unipolaire** inspiré d’[envyu][lfo]. Ouvrir un filtre à partir de sa valeur de base, ou le fermer avec une profondeur négative. | Faible | Tester les deux sens avec Drift et une sinusoïde. Un ancien projet garde sa modulation bipolaire. |
| [J24](jam-j24.fr.md) | **Palettes des LED Jam** inspirées d’[envyu][settings]. Distinguer les frappes et silences protégés, les préécoutes et les témoins Perform. La sélection et les couleurs des moteurs restent à traiter. | Faible à moyenne | Tester les variantes rouge/vert et bleu/jaune sur les LED physiques, y compris les indications de Groove et Pulses. |
| [J25](jam-j25.fr.md) | **Slice Shuffle** inspiré de [Circuit Rhythm][mutate]. Dans PLACE, redistribuer les numéros de tranche entre les pas joués. | Faible à moyenne | Comparer les propositions avec REROLL et vérifier que silences, accents et coupes restent intacts. Annuler le mélange en un geste puis rétablir le même tirage. |
| [J26](jam-j26.fr.md) | **[Fixed Sample][fixed]**. Changer la caisse claire sur les pas existants et futurs d’une piste. | Moyenne | Prévisualiser les changements, signaler les exceptions de sample et préserver les vélocités et microdécalages. Tester Undo et le rechargement. |
| [J27](jam-j27.fr.md) | **[LFO TRG][trg]** inspiré du Digitakt. Relancer le mouvement du filtre à chaque frappe de kick. | Moyenne à élevée | Isoler la phase de cette piste pour ne pas déplacer la modulation d’une basse qui partage le LFO. Garder les modes Off et Play. |
| J28 | **[Temporary Control][temp]** inspiré du Torso T‑1. Raccourcir proportionnellement les prochaines notes d’une piste MIDI pendant une tenue. | Moyenne | Rendre la dernière base au relâchement, à Stop et au changement de page. Save exclut le geste. Reporter la copie à J28b. |
| J29 | **LFO vers MIDI CC**. Faire évoluer le filtre d’un synthé externe en continu. Commencer par un CC sur une seule sortie. | Moyenne à élevée | Limiter les messages par seconde, éliminer les doublons, donner priorité aux Note Off et rétablir la dernière valeur connue. Tester Jack et USB sur le même canal. |
| J30 | **LFO vers les macros de synthé Play+**. Relier une source globale à une première destination interne. | Élevée | Vérifier les verrous de pas, le retour à la valeur manuelle, le changement de patch et la charge audio. Vérifier que les deux profils de la Play d’origine restent inchangés. |

**Premiers prototypes.** On Fill, Hits Mirror et le verrou de Repeat ont été [compilés ensemble sur J18](jam-refinements.fr.md). Ils ajoutaient 154 octets sur Play+, 144 sur RT et 148 sur K66. Ces chiffres excluent Follow. Pour les nouveaux [scénarios de grille en lecture](../cfw/tests/vdev_fill_live.py), utiliser l’image correspondante et une carte virtuelle neuve par profil et par suite.

## Génération et jeu en direct

### De la sélection à la scène

| Lieu | Premier usage | Règle de sortie |
|---|---|---|
| Randomize | Vary pondère les hauteurs d’une rangée. Previous reste à prouver. Evolve serait limité à la page. | Un seul plan avec Thin, Swap et Scatter. 0 % rend la base. Save écrit les hauteurs publiées, sans les traitements de sortie. |
| Pulses | Une piste et un modèle jouable. Stack puis Avoid sur une grille source figée. | Protéger frappes et silences. Une édition directe de la piste annule la préparation et l’indique. Fill manuel prioritaire. |
| Line et Cycles | Arch 7 et Skip 5 précèdent les essais de préréglages dans Phrase. Viser un degré par tour. | Une configuration Line et une phase par piste. Distinguer Hits de Grid et d’un tour. Off rend la base. |
| SLICES → PLACE | Épingler les tranches qui doivent rester fixes avant Shuffle. Fixed Sample reste un changement de son dominant. | Back abandonne, clic applique. Shift + Back dans le Slicer restaure les coupes. À l’accueil, Shift + Back puis Shift + Perform annulent et rétablissent l’édition de séquence. |
| Jam, Perform et Loop | Les 48 pads MIDI restent affectés. Tester les mutes avant Energy. J69a étudie un tour monophonique complet sur une sortie. | En Creative avec sélection MIDI valide, relâcher le dernier pad tenu. En Perform d’origine, guetter l’invite de sélection et retaper l’effet verrouillé, y compris Loop sans sélection. Pour la future prise, refuser les tours incomplets et confirmer sur une variation vide à l’arrêt. |
| Matrix et éditeurs | Essai sur Sample avec une source manuelle A/B. Un LFO lu à l’attaque pour J77. | Back rend la dernière base. Le toucher d’un potentiomètre peut encore éditer une route. |
| Variations | Follow Actions choisit une section à la frontière. J70 pondère les choix. | La sélection manuelle gagne, une destination vide est ignorée. |

Le menu J43a regroupe les réglages existants par usage. Une indication textuelle associe piste, état et sortie, même sans couleur. Dans A01, le message apparaît au réglage et indique la dernière sortie observée. Aucun nouveau raccourci global.

## Priorités par lot

**P0** fiabilité ou prérequis, **P1** gain musical immédiat pour le coût, **P2** extension structurante, **P3** usage ciblé ou coûteux, **P4** recherche ou doublon. Le classement porte sur la première tranche restante, y compris les validations. Les suffixes ultérieurs peuvent descendre de priorité.

**Usage** estimé en concert de 1 (occasionnel) à 3 (fréquent ou permanent). **Coût** S pour une adaptation locale, M pour plusieurs chemins à coordonner, L pour un moteur, pilote ou risque mémoire important. Le chiffre de 1 à 3 indique une incertitude croissante. Ces estimations ne sont ni des durées ni des mesures d’audience. Le bénéfice, la fréquence et le coût ensemble motivent la priorité.

Les modules désignent les fichiers de [cfw/src](../cfw/src) sans extension. **Appui** indique un besoin effectif pour la tranche ou sa qualification. — signifie autonome. + désigne Play+ seule, RT,K les Play originales. MIDI désigne la banque 2, avec sortie externe indispensable sur RT et K66, synthés internes possibles sur Play+. Toutes les autres lignes visent les trois profils, avec contrôle du temps audio sur K66 et du placement sur RT. J44b* s’applique seulement au premier réglage nouveau à enregistrer. L’ordre des vagues comporte aussi des choix d’usage indépendants des dépendances de code.

| Lot | P | État | Usage | Coût | Bénéfice | Propriétaire | Appui | Première adaptation et réemploi | Essai décisif |
|---|---|---|---|---|---|---|---|---|---|
| J20 | P0 | Implémenté | 2 | S1 | Fill sans perdre le kick | `jam` | J24M | On Fill · carte Pulses unique | 1→5→1 au pas suivant |
| J21 | P0 | Implémenté | 1 | S1 | Répondre à une basse | `jam` | J24M | Hits Mirror · phase de Line | Accord, silence, bonne fin |
| J22 | P0 | Implémenté | 2 | S1 | Copie fiable et Fill lié | `jam` | J24M | Repeat · contact unique, modèle Follow | Deux crans, une copie, Undo |
| J23 | P0 | Implémenté | 3 | S1 | Ouvrir ou fermer le filtre | `mod` | J24M | TRG et Matrix · profondeur signée | Ancien projet bipolaire |
| [J24](slices/j24.fr.md) | P2 | Prototype | 2 | S2 | Repérer les protections | `jam+colors` | J24M | Conserver les trois palettes et les rôles distincts. | Trois palettes, LED réelles |
| J24M | P0 | Validation matérielle requise | 3 | M3 | Éviter décrochages et surcharge | `jam+mod` | — | Banc · pics, pile, événements par sortie | Mesurer les trois cartes sous charge |
| J25 | P0 | Prototype | 2 | S2 | Remixer sans déplacer le rythme | `slicer` | J31 | Shuffle · signature et aperçu pour J65 | Undo et Redo identiques, pas tenu |
| J26 | P0 | Prototype | 2 | M2 | Changer un kit en gardant les exceptions | `fixed` | J24M | Fixed · marqueur partagé J27 | Anciens projets, Undo, réouverture |
| J27 | P0 | Prototype | 2 | M3 | Relance locale du filtre | `mod+lfoui` | J24M | TRG · phase locale pour J54 | Drift long, 32 couples, piste voisine |
| [J28](slices/j28.fr.md) | P1 | À étudier | 3 | M2 | Tendre la phrase au toucher | `jam+hooks` | MIDI,J43a | Sur Length, vérifier les relâchements avant toute attribution. | Relâcher, Stop, page, Save sans effet |
| [J29](slices/j29.fr.md) | P2 | À étudier | 2 | M3 | Animer un synthé externe | `jam+midifx` | J24M | Garder Motion tenu en colonnes 13 et 14. Différer le CC continu. | Jack et USB, doublons, Off prioritaires |
| J30 | P3 | À étudier | 2 | L3 | Moduler une macro interne | `mod+synthed` | + | a · destination Matrix, verrous du patch | Changer de patch sans valeur résiduelle |
| J31 | P0 | Prototype | 3 | M3 | Écouter avant de placer | `slicer` | J24M | Pads · lecteur résident pour J25 et J65 | Avant Play, rechargement, DMA |
| J32 | P0 | Prototype | 2 | S2 | Récupérer une coupe perdue | `slicer` | J24M | Undo local · limites et verrous ensemble | APPLY, pas tenu, signature périmée |
| J33 | P0 | Prototype | 1 | S2 | Trouver le bon seuil | `beat` | + | Beat · niveaux distincts pour J34 | 16→1, aucune relecture PCM |
| [J34](slices/j34.fr.md) | P2 | À étudier | 2 | L2 | Découper une boucle entière | `beat` | + J33 | Avant d’étendre Beat, prouver l’écoute et l’analyse sur boucle longue. | 2 s stéréo, seuils identiques, annulation |
| J35 | P3 | À étudier | 2 | L3 | Beat sur Play originale | `beat` | RT,K J34 | a · adapter fenêtres et placement par carte | Même signal, mêmes coupes que Play+ |
| J36 | P3 | À étudier | 1 | L3 | Aigus sans trous | `stream+streamk` | J24M | a · compter les manques avant de tamponner | Au-delà de 105, plusieurs cartes SD |
| J37 | P3 | À étudier | 1 | L3 | Soutenir un son sans clic | `mod+stream` | J44b\* | a · bornes résidentes, puis fondu | Raccord et rappel compatibles Slice |
| J38 | P4 | À étudier | 1 | S2 | Retrouver d’autres CC | `ccpreset` | — | a · banque de raccourcis, numéro réel conservé | Changer sans émission ni dérive des verrous |
| [J39](slices/j39.fr.md) | P2 | À étudier | 2 | S2 | Isoler une phrase dense | `jam_loop` | — | Sélectionner avant Loop. Protéger les attaques choisies de moins d’un temps. | 32 attaques concurrentes et changements de cible |
| J40 | P3 | À étudier | 1 | L3 | Rejouer plus longtemps | `jam_loop` | J24M | a · comparer anneau compact et fenêtre courte | Plus de 32 attaques, aucune fin perdue |
| [J41](slices/j41.fr.md) | P2 | À étudier | 2 | L3 | Jouer Echo avec Loop | `jam+jam_loop` | J42b,J24M | Rester exclusif en attendant les mesures du duo Loop et Echo. | Saturation comptée, Stop vide tout |
| J42 | P0 | Prototype | 3 | M2 | Préserver les fins de notes | `jam_chord+midifx` | — | a · provenance stock et compteur existant, b · stress | Deux Off au bloc 396, pad immédiat |
| J43 | P0 | Prototype | 3 | M2 | Comprendre ce qui joue | `jam+ui` | — | a · grouper les descripteurs et afficher la cible | Back en lecture, aucun contact perdu |
| J44 | P0 | Prototype | 3 | M3 | Rouvrir sans perdre le projet | `mod+fixed` | — | a · défauts neutres et protection, b · premier rappel nécessaire | Usine et ancien→Jam, inconnu préservé |
| J45 | P3 | À étudier | 1 | L3 | Plus de mouvements indépendants | `mod+lfoui` | J24M,J44b\* | a · mesurer quatre sources saturées puis banques | Anciens routages, pile et CPU |
| J46 | P4 | À étudier | 1 | L3 | Textures granulaires | `stream` | J24M | a · une piste résidente, plafond de grains | Pics bornés, aucun accès SD audio |
| J47 | P3 | À étudier | 1 | M3 | Creuser le spectre | `svf` | J24M | a · Notch par SVF, autres filtres P4 | Résonance et niveau sur huit pistes |
| J48 | P4 | À étudier | 1 | L3 | Séparer le mix USB | `usbaudio` | J24M | a · un routage avant les pilotes multiples | Retours, démarrage, transferts Windows |
| J49 | P4 | À étudier | 1 | L3 | Piloter un instrument externe | `hooks+jam` | Norns | a · prise explicite du panneau, sortie commune | Rendre pads et notes après coupure |
| J50 | P4 | À étudier | 1 | L3 | Élargir les percussions | `synthed` | + J24M | a · comparer deux timbres à PERC avant tout moteur | Écoute, pics, Undo et rappel |
| J51 | P3 | À étudier | 1 | M2 | Échos qui accélèrent | `jam` | J42b,J24M | a · pas de temps variable sur une voix Perform | Six rebonds, fin réservée, traîne coupée |
| [J52](slices/j52.fr.md) | P1 | Prototype | 2 | S2 | Décaler la basse sur un tour | `jam+jam_chord` | MIDI | Up et Down testés sur B2D uniquement. Une touche peut être rejouée à une autre hauteur après Live Rec. | 15 contre 16, hauteur libérée correcte |
| J53 | P4 | À étudier | 1 | L3 | Transformer le jeu entrant | `hooks+midifx` | J42b,J24M | a · une route isolée et suivi des fins | Perte d’horloge, déconnexion sans retour |
| J54 | P3 | À étudier | 1 | M3 | Accentuer une seule frappe | `mod+jam` | J27 | a · profondeur volatile avant tout verrou écrit | Pas et phases voisins intacts |
| [J55](slices/j55.fr.md) | P2 | À étudier | 3 | M3 | Passer entre deux textures | `mod+jam` | J28a | Vérifier Shift et la sélection avant une source manuelle dans Matrix Sample. Sortir rend la base. | Extrêmes et retour, CC seulement après J29 |
| J56 | P3 | À étudier | 1 | L3 | Enchaîner des sections | `jam+hooks` | — | a · arbitre à la frontière de variation | Deux variations non vides, manuel prioritaire |
| [J57](slices/j57.fr.md) | P1 | Prototype | 3 | S2 | Relancer un groove tous les quatre tours | `jam` | J43a | Automatisme sur un quatrième tour. Signaler séparément la fin de la tenue manuelle. | Manuel prioritaire, Stop et redémarrage |
| [J58](slices/j58.fr.md) | P1 | Prototype | 3 | M2 | Varier la basse sans perdre son vocabulaire | `rnd+thin` | — | Une piste, Type en butée, dose puis Save du plan publié. | Jack, Undo, Redo. Sortie de page neutre |
| [J59](slices/j59.fr.md) | P1 | À étudier | 3 | M2 | Retenir une mélodie pendant la session | `jam` | MIDI | Dans Phrase, comparer des préréglages de cinq ou sept frappes, phase par piste. | Cinq valeurs sur seize, silence puis reprise |
| [J60](slices/j60.fr.md) | P1 | À étudier | 2 | M2 | Faire évoluer une phrase dans les deux banques | `rnd+thin` | J58a,J57a | Sur Randomize seulement, quatre tours puis gel de la carte publiée. Sortir désarme. | Quatre tours, gel, retour, aucun Undo automatique |
| [J61](slices/j61.fr.md) | P2 | À étudier | 2 | M2 | Dégager une place pour la basse | `jam` | — | Choisir la source dans Jam puis la cible par Select. Essayer Avoid sur grille figée. | Ordre inversé identique, protections intactes |
| [J62](slices/j62.fr.md) | P2 | À étudier | 2 | M2 | Densifier la batterie progressivement | `jam` | J22 | Préparer Stack puis Shift + Track Length, en respectant les silences protégés. | Places emboîtées, rotation, protections |
| J63 | P4 | À étudier | 1 | L3 | Explorer des grooves par déplacement | `jam` | J62 | a · interpoler des poids originaux avant classement | Coins, centre, densités indépendantes |
| J64 | P3 | À étudier | 1 | M2 | Retrouver des enchaînements familiers | `rnd` | J58a | a · successeurs observés dans la sélection Vary | Fidélité maximale sans lien inventé |
| [J65](slices/j65.fr.md) | P1 | Prototype | 2 | S2 | Changer les caisses claires, garder le kick | `slicer` | J25,J31 | Dans PLACE, maintenir BG puis pad pour entendre et épingler l’original. | Multiplicités, aucun échange possible, Undo |
| [J66](slices/j66.fr.md) | P2 | À étudier | 2 | M3 | Faire répondre une ligne à une autre | `jam` | MIDI | Différer la réponse monophonique à la rangée du dessus. Exclure les routes partagées. | Unisson et contraire, 15 contre 16 |
| [J67](slices/j67.fr.md) | P2 | À étudier | 3 | M2 | Construire une montée par entrées | `jam` | J43a | Tester Mute 17 et Solo 18 avant de rouvrir Energy. | Mutes préservés entre banques |
| J68 | P3 | À étudier | 1 | M2 | Ramener un mouvement à sa base | `mod` | J55a | a · borner Drift et rappeler Home | Immédiat puis retour en 1, 2 ou 4 mesures |
| [J69](slices/j69.fr.md) | P2 | À étudier | 2 | L3 | Garder le dernier tour entendu | `jam_loop+jam` | J42b,J24M | Un tour mono après Line et Cycles, avant les effets. Exclure les copies concurrentes. | Refuser perte, variation occupée ou note tenue |
| J70 | P4 | À étudier | 1 | L3 | Organiser la tension d’un morceau | `jam` | J56 | a · pondération de Follow Actions | Répétition minimale, manuel prioritaire |
| J71 | P4 | Absorbé | 1 | S1 | Régénérer un paramètre isolé | `rnd` | — | Absorbé par les types existants, glissé différé | Seul le champ choisi change |
| [J72](slices/j72.fr.md) | P1 | Testé sur trois profils émulés | 2 | M2 | Décaler hauteur et accents | `jam` | MIDI | B01, trois profils émulés. [Arch 7 et Skip 5](jam-j17.fr.md) en All MIDI sur 211 attaques. | Période minimale de 35, reprise à 211 |
| J73 | P4 | À étudier | 1 | L3 | Répondre après une phrase humaine | `midifx+jam` | J53 | a · silence après le dernier Off, Call & Response | Reprise humaine coupe la réponse, sans boucle |
| J74 | P4 | À étudier | 1 | M2 | Explorer un contour à deux axes | `jam` | J59 | a · index 4 × 4 dans Line | Deux axes simultanés, une seule lecture |
| J75 | P4 | À étudier | 1 | M2 | Faire muter un rythme | `jam` | J62 | a · masque figé et protections Pulses | 15 et 16 pas, retour à la graine |
| J76 | P3 | À étudier | 1 | M3 | Répondre à un accent | `jam` | J51,J42b | a · retard positif sur voix Echo, origine bloquée | Une génération, silence à Stop |
| [J77](slices/j77.fr.md) | P2 | À étudier | 2 | M2 | Faire chanter un LFO | `jam+mod` | MIDI | Lire un LFO de modulation à chaque attaque. Comparer les cadences MIDI seul et avec samples. | Hauteur tenue et bonne fin malgré modulation |
| J78 | P3 | À étudier | 1 | M2 | Explorer le timbre par comparaison | `synthrand+synthed` | + | a · parent et graine par pad, aucun clone de banque | Annuler, changer de patch, retrouver le parent |
| [J79](slices/j79.fr.md) | P1 | À étudier | 3 | S2 | Comparer deux idées avant Save | `rnd` | J58a | Une graine et son contexte. Le test simulé de HG préserve la sélection. Vérifier HG avant Shift et la libération de tous les contacts avant PREV. | A ↔ B, invalider après édition |
| J80 | P3 | À étudier | 1 | M2 | Retourner une phrase | `rnd` | — | a · tester Mirror, ajouter seulement l’inversion utile | Double rétrograde identique, gamme et limites |

**Prototype J44a.** Après compilation, le bloc ajouté laisse 2 312, 1 636 et 8 396 octets sur Play+, RT et K66. Jam garde 44 octets de marge. Voir les [mesures et conditions de validation](jam-campagne.fr.md#j44a).

## Limites de FreePlay à traiter

### Modulation et MIDI

- **Quatre LFO globaux.** La [matrice de FreePlay](../README.md#lfos-and-matrix) cible les samples. Drift, le geste MAP et le redémarrage avec Play existent déjà. Sustain et Release concernent aussi les samples. Les [synthés de la Play+](jam-j11.fr.md) ont leurs propres modulations selon le moteur. J23, J27, J29 et J30 ajoutent des usages distincts.
- **Huit emplacements CC par canal.** Essayer des banques supplémentaires. En changeant de banque, conserver les numéros de contrôleur associés aux verrous CC existants et éviter tout envoi involontaire. [CC Motion](jam-j8.fr.md) pilote déjà jusqu’à quatre canaux par port. La machine connaît les valeurs qu’elle envoie, pas la position des commandes du synthé externe.
- **[Loop MIDI](jam-j10.fr.md).** Les 32 dernières attaques du séquenceur sur le dernier temps sont partagées entre les pistes audibles. Les notes du clavier, CC et arpèges générés restent hors capture. Évaluer une capture par sélection, puis un historique plus long. Mesurer la RAM et le débit avant d’empiler les effets Perform actuellement exclusifs.
- **Après Stop.** Dans la [bêta J19](https://github.com/Malakof/freeplay/blob/696d8cd23979957e7d3e17d7a6e7082b322306eb/cfw/src/midifx.c), la protection contre une fin de note tardive couvre un écho ou une octave d’arpège déjà sonore après interruption d’un arpège. Elle garde quatre groupes de huit notes au plus pendant environ huit secondes. Une nouvelle attaque à la même hauteur sur la même destination annule la protection. Tester séparément la réattaque, Echo seul, les notes très longues et la vélocité de relâchement ramenée à zéro sur les fins différées.

### Sampler et découpage

| Ordre | Limite actuelle | Prochaine amélioration et contrôle |
|---|---|---|
| 1 | Dans J19, un pad de tranche demande une première lecture de la piste. Le déplacement d’une coupe et APPLY échappent à Undo. | [J31](jam-j31.fr.md) permet la préécoute avant Play uniquement si le sample est entièrement en RAM. Refaire l’essai après rechargement. [J32](jam-j32.fr.md) utilise **Shift + Back** pour restaurer la dernière coupe et les limites des pas concernés. Vérifier aussi APPLY sur Play+. Shuffle ne modifie que les affectations. |
| 2 | Plusieurs des 16 seuils de Beat peuvent produire les mêmes coupes. | [J33 sur Play+](jam-j33.fr.md) fait passer **Sample Start** au prochain résultat distinct dans les deux sens. Les 26 contrôles stéréo passent sur Play+ virtuelle. Vérifier le retour de 16 à 1, le zoom et le délai avant APPLY sur machine. |
| 3 | [Beat sur Play+](beat-slicer.fr.md) accepte au plus 32 tranches et moins de 256 Kio de PCM résident, soit environ 1,49 s en stéréo à 44,1 kHz. Le découpage manuel va jusqu’à 64 tranches. | Analyser par blocs avec une mémoire bornée et un arrêt immédiat. Essayer une boucle stéréo de deux secondes, puis des fichiers longs pendant la lecture. Évaluer ensuite le portage RT et K66. |
| 4 | De longs samples stéréo très transposés, au-delà d’environ la note 105, peuvent décrocher sur Play+. | Mesurer les lectures SD et les manques de données avec effets et MIDI actifs. Comparer plusieurs cartes avant d’ajuster la mémoire tampon. |
| 5 | Les [samples longs](../README.md#known-limits) n’ont pas de points de boucle réglables. | Ajouter Loop Start et Loop End, puis envisager un fondu croisé court. Écouter les raccords et vérifier le rappel des points par projet. |

## Écarts restants avec envyu

Les treize entrées de la [première sélection](jam-playplus.fr.md) ont une adaptation. [envyu 0.3.0-beta][env] cible la Play Rev A K66. Son fichier ne convient pas à la Play+. Les lignes suivantes complètent J23, J24 et J26. Les priorités portent sur les usages de la Play+.

| Fonction | Intérêt en live et première étape | Difficulté estimée |
|---|---|---|
| Menus à onglets et préférences par projet | Accéder rapidement aux moteurs et à l’USB. Rappeler explicitement les options Jam, avec des valeurs sûres pour les anciens projets. Vérifier Back et le changement de morceau en lecture. | Moyenne |
| Huit LFO et Multi LFO | Donner des vitesses indépendantes à davantage de pistes. Essayer une seconde banque, l’affectation par piste et la réutilisation de la dernière source. Contrôler les quatre réglages historiques et la charge des huit sources. | Moyenne à élevée |
| **[Granular][granular]** | Priorité sonore après le sampler. Transformer une voix en nappe sur une seule piste avec un sample court et un nombre de grains plafonné. Tester densité, position, dispersion et sens pendant le streaming et le MIDI. | Très élevée |
| [Filtres][filter] | Commencer par Notch, puis évaluer Ladder, MS‑20 et Vowel séparément. Comparer niveaux, résonance et pics sur huit pistes avec les filtres 12/24 dB existants. | Élevée |
| Routage USB | Comparer les départs avant et après fader, les retours d’effets et les modes Windows. Réutiliser l’audio et le stockage USB de la Play+. Examiner démarrage, intégrité et transfert carte par carte. | Élevée |
| Norns Mode | Utiliser la grille et les potentiomètres avec un monome norns équipé de [play-norns](https://github.com/envyuu/play-norns). À la sortie, libérer les notes et rendre les pads au séquenceur. | Élevée, matériel externe |
| [Batterie DS en temps réel][ds] | Priorité moindre sur Play+ avec PERC et le [générateur de kit sur ordinateur](jam-j1.fr.md#batterie-ds-sans-changer-de-firmware). Comparer Kick et Snare à PERC, puis étudier Kick 2, Snare 2, Hat, Clap, Cowbell et Tom, la mutation, Undo et le rappel par projet. | Très élevée |

## Autres machines

| Inspiration | Piste à explorer après les premiers lots | Point à vérifier |
|---|---|---|
| [Torso T‑1, Time et Pace][pace] et [Repeats et Ramp][ramp] | Accélérer ou ralentir six rebonds indépendamment de leur vélocité. | Garder les fins de notes et couper la traîne au prochain pas ou à Stop. |
| [Torso T‑1, Harmony][harmony] et [Cycles][cycles] | Déplacer une seule voix dans la gamme après renversement. Essayer ensuite un degré ou un CC par cycle. | Éviter les doublons et les hauteurs hors plage. Contrôler deux pistes de 15 et 16 pas. |
| [Torso T‑1, piste FX MIDI][fx] | Transformer un accord entrant en impulsions vers une sortie choisie. | Séparer entrée et sortie, éviter les boucles de retour et gérer la perte d’horloge. |
| [Digitakt, modulation par pas][trg] | Après J27, verrouiller une profondeur ou un déclenchement de LFO sur un pas. | Revenir au réglage de la piste dès le pas suivant sans déplacer une autre piste. |
| [Octatrack, scènes][octa] | Interpoler entre deux états de quatre CC à l’encodeur. Ouvrir le filtre pendant que la réverbération baisse. | Garantir les deux extrêmes, limiter le débit et restaurer les valeurs au relâchement. |
| [Ableton Live, Follow Actions][follow] | Après quatre tours, pondérer le choix entre répéter et changer de variation. | Donner priorité à la sélection manuelle et exclure les variations vides. |

## Avant d’installer ou d’élargir le périmètre

**Mesurer sur la Play+.** [Audio CPU sur J19](jam-j19.fr.md#cpu) peut donner une valeur erronée sur les deux M7. Le [compteur en développement](jam-audio-cpu.fr.md) distingue moyenne, pic, dépassements et répétitions d’écho refusées. Avant de valider J27, J29 et J30 sur machine, relever le temps maximal de traitement d’un bloc et compter les dépassements. Avant J29, mesurer aussi le débit sur câble et la latence des Note Off sous charge. Répéter ces mesures avant de généraliser huit LFO, de nouveaux filtres ou Granular. Les comptages d’instructions en émulation ne mesurent pas la marge CPU réelle. Sur une copie de projet, contrôler redémarrage, rappel SD, Stop et reprise, changement de motif, CC, Jack et USB simultanés. La sonde K66 avec interruptions UART a transmis 831 octets en émulation. Le débit réel reste à mesurer.

| Profil | Bloc ajouté libre sur [J18](jam-size.fr.md) | Bloc ajouté libre sur la bêta J19 |
|---|---:|---:|
| Play+ | 7 756 octets | 6 836 octets |
| Play RT | 6 200 octets | 5 864 octets |
| Play K66 | 9 588 octets | 10 476 octets |

Marges relevées dans les rapports de compilation J19, images SHA-256 `63a9a0e1d683` et `ca34784b56cf` (préfixes Play+ et Play). Le premier fichier cible la Play+. Le second réunit les images RT et K66 de la Play d’origine. Les espaces libres des polices sont discontinus et séparés du bloc ajouté. Mesurer aussi la RAM et la pile sur chaque carte. Privilégier un moteur commun avec un plafond de voix ou de grains par profil avant d’envisager une exclusivité Play+.

**À chaque lot.** Faire relire le geste, la conception et le code par Fable high. Tester les trois profils, y compris les longues sessions MIDI, les interruptions, la façade et l’ouverture d’anciens projets. Vérifier la reproductibilité, l’annulation et les fins de notes. Actualiser les deux guides et distinguer les essais virtuels des essais matériels.

## Ce qui existe déjà

| Base | Fonctions à réutiliser |
|---|---|
| Play+ | [Fill euclidien et aléatoire][fill], [Repeat avec Fade et Raise][repeat], [Chance, Group With Last et séquences de boucles][chance], [variations de pistes][variations], [Perform MIDI, jeu de batterie et accès USB][poly]. |
| FreePlay | [Verrous sans note, trois couples Chance/Action, gammes par piste, Harmonize, matrice de quatre LFO, arpège, écho, forme d’onde, enregistrement USB et Tap Tempo](../README.md#upstream-freeplay-guide). |
| Fork | [Détection de transitoires sur Play+](beat-slicer.fr.md), [Call & Response](jam-j1.fr.md), [gamme et durée](jam-j2.fr.md), [Thin Out](jam-j3.fr.md), [déplacement des pas](jam-j4.fr.md), [accents, placement et marche mélodique](jam-j5.fr.md), [sélection](jam-j6.fr.md), [échos](jam-j7.fr.md), [CC-Motion](jam-j8.fr.md), [arpège et Strum par pas](jam-j9.fr.md), [boucle MIDI réversible](jam-j10.fr.md). |

Voir le [manuel Play+ OS 1.3.0 a][manual13] et les [notes officielles de la 1.3][poly].

### Lots testés en émulation

| Lot | Fonction | État ou difficulté |
|---|---|---|
| [J11](jam-j11.fr.md) | Menu Jam, retour aux effets d’origine, conservation de sélection et charge audio | Testé en émulation |
| [J12](jam-j12.fr.md) | Durée et vélocité MIDI en boucle, avec choix du motif et annulation | Testé en émulation |
| [J13](jam-j13.fr.md) | Maintien d’arpège au clavier isométrique | Testé en émulation |
| [J14](jam-j14.fr.md) | Quatre cycles de durée et vélocité par piste MIDI | Testé en émulation |
| [J15](jam-j15.fr.md) | Renversements par pas, plaqués ou égrenés | Testé en émulation |
| [J16](jam-j16.fr.md) | Conditions de piste voisine et Fill momentané | Testé en émulation |
| [J17](jam-j17.fr.md) | Groove et Phrase sur la grille ou par attaque | Testé en émulation |
| [J18](jam-j18.fr.md) | Pulses et Rotate, frappes et silences protégés, confirmation sur une variation vide | Testé en émulation |
| [J19](jam-j19.fr.md) | Stop MIDI, charge audio et place disponible | Bêta 1 testée en émulation |

Les adaptations du Torso T‑1 couvrent déjà [Random et Rate][random] en J12, [Cycles][cycles] pour la durée et la vélocité en J14, [Voicing][voicing] en J15, [Groove][groove] et [Phrase][phrase] en J17, [Pulses et Rotate][pulses] avec [protections][manual] en J18. Les contours de trois et cinq attaques se rejoignent toutes les 15 attaques, puis avec une grille pleine de 16 pas après 240 pas. J13 s’inspire du [Latch du SL MkIII][latch] et J16 des [conditions NEI et FILL du Digitakt II][nei].

[manual13]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf
[poly]: https://polyend.com/downloads/play-plus-downloads/
[fill]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=152
[repeat]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=72
[chance]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=173
[variations]: https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf#page=169
[random]: https://docs.torsoelectronics.com/t1/parameter-reference/setup/random-rate/
[cycles]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/cycles/
[voicing]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/voicing-style/
[harmony]: https://docs.torsoelectronics.com/t1/parameter-reference/tonal/pitch-harmony/
[groove]: https://docs.torsoelectronics.com/t1/parameter-reference/groove/accent-groove/
[phrase]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/range-phrase/
[pulses]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/pulses-rotate/
[manual]: https://docs.torsoelectronics.com/t1/core-concepts/per-step-editing/
[temp]: https://docs.torsoelectronics.com/t1/miscellaneous/temporary-control/
[pace]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/time-pace/
[ramp]: https://docs.torsoelectronics.com/t1/parameter-reference/shape/repeats-ramp/
[fx]: https://docs.torsoelectronics.com/t1/tracks-patterns-banks/tracks/
[settings]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/usbmenu.c
[lfo]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/lfo.c
[fixed]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fixed.c
[env]: https://github.com/envyuu/play-envyu/blob/f82b95f/CHANGELOG.md
[filter]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/filter.c
[ds]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/ds.c
[granular]: https://github.com/envyuu/play-envyu/blob/f82b95f/fw/granular.c
[mutate]: https://userguides.novationmusic.com/hc/en-gb/articles/25494352385810-Using-Circuit-Rhythm-s-patterns
[latch]: https://userguides.novationmusic.com/hc/en-gb/articles/25626813121298-Using-the-SL-MkIII-s-Arpeggiators-Arp
[nei]: https://elektron.se/wp-content/uploads/2025/03/Digitakt-2-User-Manual_ENG_OS1.10_250320.pdf#page=48
[trg]: https://www.elektron.se/media/2026/10/Digitakt-User-Manual_ENG_OS1.54_260930.pdf#page=49
[octa]: https://www.elektron.se/wp-content/uploads/2024/09/Octatrack-User-Manual_ENG-OS1.40A_220204.pdf#page=54
[follow]: https://www.ableton.com/en/live-manual/12/launching-clips/
