# FreePlay Jam · B2L · Modifier le son sans rejouer la note

[English](jam-b2l.en.md) · [Guide](../README.fr.md) · [Captures](screenshots.fr.md) · [Vary](jam-b02.fr.md) · [Mesures](jam-campagne.fr.md#b2l)

**Prototype p3 retiré des kits de test.** Avec Rnd Repeat, le filtre peut rester sur une valeur erronée après un pas verrouillé. [Résultat sur les trois profils](jam-campagne.fr.md#b2l).

**Essai en émulation.** B2L reprend Vary, Cycles et Auto Fill de B02. La version d’essai se lit dans **Settings → Firmware**. Les autres prototypes, notamment les degrés de Cycles et les épingles du Slicer, sont séparés. Garde tes projets d’origine et travaille sur une copie. Les essais sur les machines et l’écoute restent à faire.

## Faire bouger le filtre d’une note tenue

1. Sur MIDI 1, sélectionne **Jack** et le canal de ton récepteur. Choisis un instrument qui réagit au CC 74. Donne au premier pas une longueur suffisante pour tenir jusqu’au quatrième.
2. Tiens le troisième pad de la piste et règle la coupure du filtre. Clique sur l’encodeur. Vérifie **P-Lock added** et relâche le pad.
3. Lance la lecture. Le premier pas joue la note. Le troisième envoie le réglage sans nouvelle attaque. Pour un réglage fixe, choisis **Always** et **Play Step** et laisse les autres paires vides.
4. Pour rétablir les notes du troisième pas, tiens de nouveau son pad et clique sur l’encodeur. Vérifie **P-Lock off**. Pour annuler la dernière édition, reviens à l’accueil et utilise **Shift + Back**. **Shift + Perform** la rétablit si tu n’as rien édité depuis.

<!-- LOCK SHOTS -->
<p><a href="../screens/jam/b2l-random.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-random.png" width="50%" align="top" alt="Action 1 · Rnd Note" title="Sur le pas 3 de MIDI 1, Chance est sur Always. Rnd Note agit sur la hauteur d’une note ordinaire. Le prototype B2L coupe cette attaque si le pas porte un verrou."></a><a href="../screens/jam/b2l-added.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-added.png" width="50%" align="top" alt="Confirmation du verrou" title="Le message P-Lock added confirme le clic sur l’encodeur. L’accueil indique Project et No trigs. Il ne précise ni la piste MIDI ni la valeur envoyée."></a></p>

<p><a href="../screens/jam/b2l-fixed.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-fixed.png" width="50%" align="top" alt="Action 1 · Play Step" title="Sur ce pas verrouillé, Always et Play Step envoient la coupure du filtre sans nouvelle attaque. Pour une valeur précise, évite Rnd Repeat sur la même piste."></a><a href="../screens/jam/b2l-off.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-off.png" width="50%" align="top" alt="Retrait du verrou" title="P-Lock off confirme le retrait du verrou. Pour retrouver la piste et son réglage d’Action, maintiens de nouveau le pas et touche Chance."></a></p>
<!-- END LOCK -->

## Décider ce que fait Chance

Tiens le pas et touche **Chance**. La touche inférieure gauche sélectionne **Action 1**. Tourne le potentiomètre Chance pour choisir l’action. Sur un P-Lock, écoute ce qui se passe **pendant la lecture**. La préécoute en éditant un pad peut émettre une note avant Play.

| Choix | Avec Play 1 puis Skip 1 sur une seule paire |
|---|---|
| Play Step | Un tour envoie la valeur, le suivant laisse le filtre où il est. |
| Rnd Cutoff CC | Un tour tire une valeur, le suivant renvoie la valeur du pas. Le tirage peut retrouver la valeur initiale. |
| Rnd Note | Le verrou garde la note silencieuse. Retire le verrou pour retrouver l’action sur la hauteur. |

Le tirage du CC concerne les pistes de la seconde banque avec le contrôleur correspondant. Sur Sample, le verrou modifie les paramètres disponibles de la voix en cours à partir de leurs valeurs enregistrées. Il ne relance pas le sample. Sur le synthé interne du Play+, la destination dépend de la macro assignée.

**Limites.** Évite **Rnd Repeat** sur toute piste où la valeur d’un contrôleur doit rester précise. Des essais ont montré des valeurs de CC inattendues. Vérifie aussi les autres paires si l’une d’elles contient une action aléatoire. Le contrôle porte sur les pas créés normalement avec Chance et Action. Un pas incomplet importé par un outil externe, sans champ Chance, peut rester audible.

## Retrouver son motif après Vary

**Avant de varier**, touche **Note** sans tourner, puis **Back** et **Save**. Vérifie **Session saved**. Dans Randomize, choisis Vary. À 0 %, tu entends le motif d’origine. Pour relancer, maintiens **Shift avant Save**. Pour inscrire les hauteurs proposées, presse **Save** seul. Le filtre de gamme agit ensuite à la lecture. Sur une piste en do majeur, un do dièse enregistré peut donc sonner ré.

**Back seul** ferme la page et peut laisser Save affecté à Vary. À l’accueil, touche **Note** sans tourner puis **Back** pour quitter ce contexte. Avec **Shift + Save**, vérifie **Session recalled** pour retrouver ton repère. Sans ce détour, tu peux obtenir seulement **Randomization reset**. Si tu veux garder la proposition, inscris-la avant Live Rec. Enregistrer un nouveau pas peut afficher **Source changed** et ramener Vary à zéro.

**Pour enregistrer au clavier**, coupe Cycles si tu veux retrouver la même dynamique à la réécoute. Quand le pas est libre, un accent Loud peut se faire entendre sans être inscrit. Dans l’essai où MIDI 2 était vide, sur un pas occupé, le clavier de MIDI 1 peut prendre l’accent de MIDI 2 sans changer de canal. Un unisson avec la grille peut couper puis réattaquer la note tenue.

| À l’écran | Ce qu’il faut faire |
|---|---|
| Vary 0% - No Redo | Save s’est adressé à Vary à zéro. Aucune variation inscrite. Pour mémoriser le motif, touche Note, puis Back et Save. |
| Vary no edit - No Redo | Le tirage ne change aucune hauteur. Monte la dose ou relance. |
| Source changed | La source a bougé. Vérifie la piste, la sélection et la grille avant de remonter la dose. |

<!-- VARY SHOTS -->
<p><a href="../screens/jam/b2l-playing.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-playing.png" width="50%" align="top" alt="Vary · MIDI 1 en lecture" title="Le triangle vert indique la lecture à 120 BPM. Le type Vary est actif à 100 % sur MIDI 1. Ramène la dose à zéro pour écouter les hauteurs inscrites."></a><a href="../screens/jam/b2l-source.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-source.png" width="50%" align="top" alt="Vary · source périmée" title="La sélection a changé juste avant Save. Le point d’exclamation indique le refus. Vary revient à zéro pour éviter de remplacer des notes sur la mauvaise source."></a></p>

<p><a href="../screens/jam/b2l-idle.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-idle.png" width="50%" align="top" alt="Vary · Save à zéro" title="Le second Save après un refus ne modifie aucune hauteur. L’avertissement rappelle que Redo est perdu. Remonte la dose pour retrouver le tirage sur la même source."></a><a href="../screens/jam/b2l-empty.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-empty.png" width="50%" align="top" alt="Vary · dose de 1 %" title="À 1 % sur Track 1, ce tirage ne change aucune note. Le message rouge Vary no edit - No Redo avertit que la commande Redo ne pourra plus rétablir l’édition précédente."></a></p>

<p><a href="../screens/jam/b2l-home.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-home.png" width="50%" align="top" alt="Accueil · Save vise encore Vary" title="Après Back, le message confirme que Save agit encore sur Vary à zéro. Pour mémoriser le motif, touche Note sans tourner, puis Back et Save. Vérifie Session saved."></a><a href="../screens/jam/b2l-written.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-written.png" width="50%" align="top" alt="Accueil · variation inscrite" title="Après Back avec une dose active, Save a inscrit les hauteurs de Vary. Randomization applied confirme cette édition. Shift et Back ensemble rétablissent le motif précédent."></a></p>

<p><a href="../screens/jam/b2l-saved.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-saved.png" width="50%" align="top" alt="Session saved · repère mémorisé" title="À l’accueil, Session saved confirme le repère du motif avant Vary. La piste Sample est vide dans cet essai. La vérification porte sur les hauteurs des pas."></a><a href="../screens/jam/b2l-recalled.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b2l-recalled.png" width="50%" align="top" alt="Session recalled · retour au repère" title="Après avoir touché Note sans tourner puis Back, maintiens Shift et presse Save. Session recalled confirme le retour au repère sur Track 1."></a></p>
<!-- END VARY -->

**Rétablis d’abord toute édition que tu veux garder.** Même quand aucune note n’est inscrite, Save peut supprimer la possibilité d’un Redo et créer une entrée Undo vide. Vérifie les notes après chaque annulation. Après un refus, vérifie aussi la prochaine annulation. Un refus peut laisser une entrée vide. Aucun nouveau champ de projet n’est nécessaire. Les anciens sets gardent leurs réglages reconnus et les options absentes restent neutres. Les sets qui utilisent Jam peuvent demander ce firmware.
