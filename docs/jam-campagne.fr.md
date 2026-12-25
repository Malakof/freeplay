# FreePlay Jam · Suivi après J19

[Feuille de route](jam-roadmap.fr.md) · [Roadmap](jam-roadmap.en.md) · [Référence J19](jam-j19.fr.md) · [Bêta 1](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1)

La branche de développement part de `ed6a426`, avec les galeries corrigées après la publication de `f2da5de`. La bêta J19 garde le même code que `723df04`. Chaque lot reste expérimental jusqu’aux essais sur la carte correspondante. Le verdict musical se consigne séparément.

États possibles — À étudier · Conception validée · Prototype · Implémenté · Testé sur les trois profils · Validation matérielle requise · Validé sur matériel · Bloqué avec justification.

| Lot | Fonction | État | Contrôle déterminant |
|---|---|---|---|
| J19 | Référence | Testé sur les trois profils | Deux images identiques aux empreintes publiées, 23 contrôles ARM et 31 003 paires MIDI par profil en une heure simulée |
| Mesures | Audio CPU, saturation MIDI, RAM et pile | Prototype | Le compteur de durée J19 est inexploitable sur les deux M7. Vérifier la durée d’un bloc depuis les rappels, puis mesurer l’interruption entière sur carte |
| J20 | Pulses On Fill | Implémenté | Une frappe, cinq frappes pendant Fill, retour au prochain pas. Conserver Rotate et les protections |
| J21 | Hits Mirror | Implémenté | Inversion sans perdre la phase après un accord ou un silence. Vérifier chaque fin de note |
| J22 | Repeat et Follow | Conception validée | Un contact, une écriture. Source précédente jouable, y compris si sa frappe est déplacée |
| J23 | LFO unipolaire et profondeur signée | Conception validée | Sinus, Drift, MAP et Retrig. Relire les anciennes affectations |
| J24 | Palettes accessibles | Conception validée | Sélection, mute, moteurs, protections et préécoute. Contrôle physique des intensités |
| J31 | Préécoute et placement, prérequis de J25 | Conception validée | Initialiser les pads avant Play et après rechargement. Annuler PLACE, puis vérifier Undo |
| J25 | Slice Shuffle | Conception validée | Préécoute stable et Undo unique des affectations, sans changer les pas ni les coupes |
| J26 | Fixed Sample | À étudier | Pas existants et futurs, exceptions, préécoute, Undo et rappel |
| J27 | LFO TRG | À étudier | Deux pistes, une source, une seule phase relancée |
| J28 | Temporary Control | À étudier | Sortie, Stop, page, motif et sauvegarde. Capture explicite sur variation libre |
| J29 | LFO vers CC | À étudier | Port, canal, CC, profondeur et polarité. Limiter le débit et les doublons, mesurer la priorité des fins, restaurer les valeurs connues |
| J30 | LFO vers macros internes Play+ | À étudier | Une destination, puis autres moteurs. Tester verrous, patch, modulation interne et retour manuel |
| J32 | Undo des coupes et d’APPLY | À étudier | Restaurer ensemble les limites et les pas associés |
| J33 | Sensibilités Beat distinctes | Conception validée | Parcours dans les deux sens sans relire le PCM, conserver les 16 niveaux et la garde de 500 ms |
| J34 | Beat progressif au-delà de 256 Kio | À étudier | Boucle stéréo de deux secondes, puis longue. Analyse annulable hors audio |
| J35 | Beat sur Play RT et K66 | À étudier | Comparer les coupes au même signal Play+ et mesurer le budget par carte |
| J36 | Streaming transposé | À étudier | Comparer les lectures manquantes au-delà de la note 105 sur plusieurs cartes |
| J37 | Loop Start, Loop End et fondu | À étudier | Raccords sans clic et rappel des points par projet |
| J38 | Banques de CC supplémentaires | À étudier | Aucun envoi au changement de banque, préserver les numéros verrouillés |
| J39 | Capture sélective Loop | À étudier | Filtrer les pistes à la prise, préserver les autres sorties |
| J40 | Historique MIDI étendu | À étudier | Dépasser 32 attaques sans perdre de fin de note. Mesurer la mémoire |
| J41 | Combinaisons Perform | À étudier | Borner les émissions simultanées et vider les voix à Stop |
| J42 | Unissons, réattaques et limites J19 | À étudier | [Step ARP](https://github.com/Malakof/freeplay/issues/2), Echo seul, cinq groupes, délai supérieur à huit secondes et vélocité de relâchement |
| J43 | Onglets et raccourcis | À étudier | Accès moteurs et USB, Back et changement de projet en lecture |
| J44 | Préférences Jam par projet | À étudier | Rappel explicite et valeurs neutres pour les anciens fichiers |
| J45 | Huit LFO et Multi LFO | À étudier | Deux banques, mémoriser la source par piste et vérifier les quatre LFO historiques |
| J46 | Granular | À étudier | Une piste résidente, grains bornés. Densité, position, dispersion, sens, longueur, enveloppe et modulation |
| J47 | Notch, Ladder, MS-20, Vowel | À étudier | Mesurer séparément la résonance, les niveaux et les pics de chaque filtre sur huit pistes |
| J48 | Routages USB et Windows | À étudier | Pré/post-fader, effets, périphériques séparés et intégrité des transferts |
| J49 | Norns Mode | À étudier | Compatibilité play-norns et restitution des pads et notes à la sortie |
| J50 | DS embarqué | À étudier | Comparer Kick et Snare à PERC avant Kick 2, Snare 2, Hat, Clap, Cowbell et Tom. Mutation, Undo, sauvegarde et bibliothèque |
| J51 | Time, Pace, Repeats, Ramp | À étudier | Six rebonds accélérés ou ralentis indépendamment de la vélocité. Couper la traîne au prochain pas ou à Stop |
| J52 | Harmonisation et cycles | À étudier | Déplacer une voix après renversement, hauteur et CC sur deux pistes de 15 et 16 pas |
| J53 | Transformation MIDI entrante | À étudier | Impulsions sans boucle de retour, arrêt sur perte d’horloge |
| J54 | LFO par pas | À étudier | Déclenchement et profondeur temporaires sans déplacer les autres phases |
| J55 | Scènes A/B | À étudier | Interpoler quatre paramètres ou CC, atteindre les deux extrêmes et restaurer au relâchement |
| J56 | Follow Actions | À étudier | Pondérer après quatre tours, ignorer le vide, priorité aux changements manuels |
| J57 | Proposition de Fill périodique | À étudier | Réutiliser les cycles pour conditionner un Fill un tour sur quatre. Garder la main sur Chance et tester Stop |

## Revues et essais

- **J20 à J22.** Revue de conception Fable high avant le code. Garder le calcul de la grille hors audio, mémoriser le sens à l’attaque et réarmer Repeat par contact. Le premier avis sur J20 a demandé de tenir compte des protections rétablies par Undo. Le correctif compare la longueur et le type des pas avant Fill et la copie. Les contacts commencés sur la grille restent à la grille, même au-dessus de Matrix.
- **J21.** Avis favorable sous réserve des essais dans les deux modes. Le sens tient dans un octet, la phase est commune aux deux variantes Hits. Le menu temporaire fournit trois valeurs. Un changement de mode pendant une note, les limites de tessiture et les gammes non chromatiques restent à éprouver sur machine.
- **J23 et J24.** Fable high préconise de conserver le format des projets et les profondeurs signées par affectation. Pour les palettes, réserver les couleurs alternatives aux indications de Jam, garder les intensités d’origine par défaut et vérifier le contraste sur de vraies LED.
- **Slicer.** Revue préalable Fable high. Avant Shuffle, vérifier le lecteur complet, les tranches hors mémoire, l’annulation de PLACE et la cohérence entre Undo et les coupes. Une analyse sur émulateur ne permet pas de conclure sur les délais de la carte.
