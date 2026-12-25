# Quels ports d’envyu pour jouer en direct sur Play+ ?

Ce classement concerne la branche expérimentale Beat, basée sur [FreePlay 1.0.2](https://github.com/sloppyjoo/freeplay/tree/217be18) et [envyu f82b95f](https://github.com/envyuu/play-envyu/tree/f82b95f). **Seul le détecteur Beat est porté dans cette branche.** Les fonctions ci-dessous sont des propositions. Elles existent dans les sources d’envyu. Il reste à les adapter à la Play+.

## Ce que je jouerais en premier

1. **Call & Response** pour varier une phrase en conservant sa première moitié. Sur une sélection, Randomize règle la proportion de réponses. La dernière note peut changer d’un ou deux degrés. La réponse doit être identique entre la préécoute et la validation.
2. **Thin Out** pour dégager de la place avant une relance. Les pads montrent les pas qui disparaîtraient. Un geste permet de revenir à la densité initiale.
3. **Arp Converge, Diverge et Pinky** avec la vitesse 1/2 pour transformer des accords tenus sur un synthé externe. Avant tout essai en concert, vérifier que Stop interrompt la génération sur le bon port et le bon canal.

Pour un jam avec les deux mains sur la grille, **CC-Motion** et **Loop MIDI** sont les objectifs les plus intéressants à plus long terme. Les deux dépendent d’une gestion fiable de l’arrêt et du relâchement des pads.

## Comparaison des deux classements indépendants

Le tableau suit l’ordre d’implémentation que je propose. Les deux dernières colonnes donnent les rangs de difficulté attribués séparément par Fable high et le sous-agent Codex. Un tiret signifie que l’évaluateur n’a pas classé cette fonction séparément. Les estimations restent qualitatives jusqu’à la compilation.

| Ordre | Fonction présente dans envyu | Difficulté estimée et test décisif | Fable | Codex |
|---|---|---|---:|---:|
| 1 | [Arp 1/2](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L70-L78) | Faible. Ajouter une cadence à la table et conserver les index enregistrés. | 1 | — |
| 2 | [Randomize Note Length](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L111-L120) | Faible. Vérifier les durées extrêmes et chaque fin de note sur MIDI. | 4 | 1 |
| 3 | [In Scale](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L458-L483) | Faible à moyenne. Respecter les gammes de deux pistes simultanées. Reporter le mode « + » qui peut sortir de la gamme. | — | 2 |
| 4 | [Call & Response](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L403-L416) | Faible à moyenne. Tester une sélection impaire et discontinue, puis Undo. | 6 | 3 |
| 5 | [Arp Converge, Diverge, Pinky](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L199-L224) | Moyenne. Les quatre valeurs historiques occupent les deux bits du mode. Vérifier le rechargement des anciens projets. | 2 | 4 |
| 6 | [Écho Oct PingPong et Swell](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L70-L77) | Moyenne. Tester la hauteur alternée, la vélocité limitée à 127 et Stop avant la première répétition. | 3 | — |
| 7 | [Thin Out avec aperçu des pads](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L629-L659) | Moyenne à élevée. Protéger les temps forts sous 75 % et conserver un pas. Fable a évalué la variante sans aperçu. | 5 | 6 |
| 8 | [Keep Selection](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/pf.c#L18-L49) | Moyenne à élevée. Retrouver la sélection Pattern au retour de Perform, dans les deux banques. L’accès aux événements de la Play+ reste à vérifier. | 11 | 5 |
| 9 | [Écho momentané dans Perform](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L239-L261) | Moyenne à élevée. Maintenir un pad Delay puis le relâcher. Tester deux pistes partageant le même canal. | — | 7 |
| 10 | [Swap Steps et Scatter Steps](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L579-L628) | Élevée. Déplacer chaque pas avec ses conditions, ses CC et ses verrouillages. Le format mémoire du donneur ne convient pas à la Play+. | 8 | 8 |
| 11 | [CC-Motion](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L434-L474) | Élevée. Maintenir un pad Reverb pour animer un CC. Restaurer la valeur au relâchement, même quand les sorties sont saturées. | 9 | 9 |
| 12 | [Strum et arpège par pas](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L194-L231) | Très élevée. Suivre plusieurs notes simultanées et leurs fins à travers un changement de motif. | 7 et 11 | 10 |
| 13 | [Loop MIDI de Perform](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c#L263-L305) | Très élevée. Rejouer des fragments des quatre derniers pas. Vérifier boucle longue, courte, longue, puis arrêt sans note résiduelle. | 10 | 11 |

Fable privilégie musicalement Loop MIDI, CC-Motion et les nouveaux modes d’arpège. Codex recommande Call & Response, Thin Out puis CC-Motion. Mon ordre de départ privilégie une variation audible, réversible et exploitable sans ajouter une nouvelle file de messages MIDI.

## Ce que FreePlay fait déjà

- [Maintenir un pas et tourner un potentiomètre](https://github.com/sloppyjoo/freeplay#parameter-locks-and-lock-trigs) verrouille une valeur sur ce pas. Un clic sur l’encodeur en maintenant le pas permet d’envoyer uniquement les CC verrouillés sur une piste MIDI, sans rejouer la note.
- [Trois paires condition/action](https://github.com/sloppyjoo/freeplay#three-chance-pairs-per-trig) et les modes Fill et Randomize donnent déjà des variations. Melodic Walk, Humanize, Accent et Octave Jump sont présents.
- Sur la page [Repeat](https://github.com/sloppyjoo/freeplay#arp-and-echo), Shift et la touche du haut ouvrent ARP, Shift et celle du bas ouvrent ECHO. Les effets suivent le canal. Les quatre LFO de FreePlay concernent les pistes de samples.
- [Les préréglages CC](https://github.com/sloppyjoo/freeplay#midi-knob-pages-and-cc-presets) couvrent notamment des synthés Elektron. Chaque canal dispose de huit emplacements.

## Limites et anomalies à traiter

La compilation Play+ B1 conserve environ 1,8 Kio de remplissage dans l’extension. Le tableau ne promet pas que tous les ports tiendront ensemble. Il faudra mesurer chaque modification, y compris les ressources d’affichage et les données de sauvegarde. Les adresses utilisées par le firmware de la Play d’origine ne sont pas transposables à la Play+.

- [FreePlay #5](https://github.com/sloppyjoo/freeplay/issues/5) décrit une division par zéro dans l’affichage ARP en simulant le relâchement de la dernière note pendant le dessin. Le gel physique reste à confirmer.
- [FreePlay #7](https://github.com/sloppyjoo/freeplay/issues/7) documente quatre nouveaux départs de notes après Stop sur la sortie Jack virtuelle. Les corrections MIDI ont été testées séparément du slicer. Elles restent à intégrer et à qualifier.
- [envyu #6](https://github.com/envyuu/play-envyu/issues/6) et [envyu #7](https://github.com/envyuu/play-envyu/issues/7) documentent la restauration des CC sous charge et une note déjà prête à partir au moment de Stop.

Avant les essais de jam, tester séparément Jack, USB et synthés internes, puis deux ports actifs sur le même numéro de canal. Contrôler le relâchement pendant un changement de motif, l’arrêt suivi d’une reprise immédiate et la restauration des contrôleurs. L’émulateur ne mesure pas la latence du matériel.
