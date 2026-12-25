# Audio CPU · Lire la charge par bloc et les pertes d’écho

[English](jam-audio-cpu.en.md) · [Guide](../README.fr.md) · [Limites de J19](jam-j19.fr.md#cpu) · [Suivi](jam-campagne.fr.md)

**Instrumentation en développement pour Play+, Play RT et Play K66.** La bêta J19 n’a que le choix Off / On. Sur Play+ et RT, sa moyenne peut être erronée. Sur K66, une moyenne basse peut masquer un bloc en retard. Les vues ci-dessous concernent le nouveau compteur.

[![Audio CPU sans rappel audio · Play RT](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1e4b25edffa951674750f068219e079993997bc1/screens/jam/cpu-idle.png)](../screens/jam/cpu-idle.png)

## Lire le bandeau

Ouvre **Menu → Jam → Audio CPU**, choisis une vue et reviens à la grille. L’indication prend la place du numéro de motif. Un bloc de 128 trames à 44,1 kHz dispose d’environ **2,90 ms**. Le bandeau s’actualise environ une fois par seconde.

| Choix | Bandeau | Ce que tu lis |
|---|---|---|
| Off | Numéro de motif | Mesure désactivée. Réactive une vue pour repartir de zéro. |
| Average | CPU | Pourcentage moyen du temps disponible utilisé sur la dernière fenêtre de mesure. |
| Peak | PK | Part du temps disponible consommée par le bloc le plus long depuis l’activation. |
| Overruns | Late | Nombre de blocs mesurés dont la durée dépasse le temps disponible depuis l’activation. |
| Echo Loss | Echo | Nombre de répétitions d’écho MIDI de canal refusées depuis l’activation. |

Tu peux passer d’une vue active à l’autre sans perdre le pic ni les compteurs. Stop ne les remet pas à zéro. **Deux tirets** indiquent une durée indisponible ou invalide. Attends la prochaine fenêtre de mesure. Un signe **+** signale que l’affichage dépasse 999 % ou 9 999 événements.

**Exemple fictif.** Une moyenne de 45 % et un pic de 105 % sont compatibles. Le bloc le plus lent a dépassé son budget. Consulte **Overruns** pour savoir combien de fois cela s’est produit. Le pourcentage affiché est arrondi, alors que le compteur compare directement la durée à l’échéance.

## Distinguer une répétition manquante d’un retard

Chaque répétition demande deux places dans la file des effets MIDI pour enregistrer son attaque et sa fin. Si le moteur ne peut pas réserver la paire, le compteur **Echo Loss** augmente d’une unité. Cela peut arriver avec des accords et beaucoup de répétitions, même quand **Overruns** reste à zéro. Réduis le nombre d’échos et refais le même passage.

Le compteur couvre uniquement la file interne des échos de canal. Les effets des pads Perform, les autres pertes MIDI et les délais du câble Jack ou de l’USB lui échappent. Pour les fins de notes, relève les messages sur chaque sortie physique.

## Comparer deux essais

1. Sur une copie de projet, note la version, le modèle, le tempo et les pistes actives. Passe par **Off**, puis **Average**. Fais jouer le même motif pendant une minute et relève la moyenne, le pic et les deux compteurs.
2. Recommence après avoir activé un seul élément, par exemple les vumètres USB, les synthés ou le streaming. Avant chaque passage, remets les compteurs à zéro avec **Off**. Note les craquements, les retards et les reprises après Stop. Interromps l’essai si le son décroche ou si une note reste tenue.
3. Sur Play+ et RT, la mesure utilise le compteur de cycles entre les points de mesure du traitement audio, jusqu’après le mixage USB. Sur K66, elle utilise la durée du moteur en microsecondes. Ces intervalles ne couvrent pas toute l’interruption. Pour vérifier les délais sur carte, mesure aussi sa durée totale et le plus grand intervalle entre deux blocs.

Une durée injectée dans l’émulateur permet de vérifier le calcul et l’affichage. Les comptes d’instructions Unicorn ne mesurent pas la charge physique. La RAM disponible et la marge de pile demandent des mesures séparées.
