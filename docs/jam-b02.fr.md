# FreePlay Jam · B02 · Vary

[English](jam-b02.en.md) · [Guide](../README.fr.md) · [Captures](screenshots.fr.md) · [Feuille de route](jam-roadmap.fr.md) · [Essais](jam-campagne.fr.md#b02)

**Prototype pour Play+ 1.3.0 et Play 1.6.0 (RT et K66).** Vérifie **FreePlay Jam B02** dans **Settings → Firmware**. Les essais sur carte et l’écoute restent à faire. Travaille sur une copie du set.

Sur B02, les 63 ouvertures de sets d’usine en émulation et les 141 scénarios de régression sont passés. Un essai complémentaire a reproduit le défaut de P-Lock ci-dessous sur les trois profils. [Bilan des essais](jam-campagne.fr.md#b02).

**Sur B02, évite les actions Rnd sur un P-Lock.** Même avec **P-Lock added** à l’écran, le pas peut jouer une note et envoyer deux fois son filtre. Tiens le pas, touche **Chance**, sélectionne **Action 1** avec la touche en bas à gauche et tourne le potentiomètre Chance jusqu’à **Play Step**. Relâche le pas. Avec **Chance 1** sur **Always**, le filtre a été envoyé une seule fois sans note dans les trois essais en émulation. Pour un réglage fixe, retire aussi les actions aléatoires des autres paires. [Reproduction sur les trois profils](jam-campagne.fr.md#verrous).

## Transformer une basse en gardant son rythme

**Vary** réutilise les hauteurs d’une seule piste. Écoute une proposition pendant la lecture. Tourne jusqu’à **0 %** pour retrouver la basse initiale, puis remonte pour la comparer au même tirage.

1. Sur **MIDI 1**, place quatre notes sur les pas 1, 5, 9 et 13. Essaie deux do, un sol et un la. Règle **Note** et **Chord** sur chaque pas, avec l’accord explicitement désactivé. Choisis la même sortie sur les quatre pas. Pour la première écoute, coupe Line, Cycles, les effets et Live Rec.
2. Sélectionne la piste avec son pad en **colonne 20**. Lance la lecture. Touche **Randomize**, presse la touche en bas à gauche de l’écran pour choisir **Type**, puis tourne jusqu’à **Vary**. C’est le dernier type.
3. Presse la touche en haut à gauche. Monte progressivement à **50 %**, puis à **100 %**. La dose fixe le nombre de pas tirés. Une note peut retomber sur elle-même. Le do est deux fois plus probable que le sol dans cet exemple. Les silences et les vélocités restent en place.
4. Pour une nouvelle proposition, reprends **Type** et donne un cran supplémentaire vers la droite. L’ancien tirage est remplacé. Pour conserver l’idée, écoute au moins une fois la dernière dose avant de presser **Save**.

<p><a href="../screens/jam/b02-vary.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b02-vary.png" width="50%" align="top" alt="Vary · piste Sample à 100 %" title="Sur la première piste Sample, les pas admissibles puisent dans les hauteurs déjà présentes. Ramène le cadre du haut à 0 % pour écouter la base, puis remonte pour comparer le même tirage."></a><a href="../screens/jam/b02-fill-released.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b02-fill-released.png" width="50%" align="top" alt="MIDI 1 · fin du Fill manuel" title="La lecture continue à 120 BPM. Le message Fill released confirme le retrait du geste Shift et Chance. Vary reste à 100 % et le passage automatique du quatrième tour reste possible."></a></p>

## Écouter, inscrire ou annuler

| Intention | Geste et résultat |
|---|---|
| Comparer | Garde la page et la sélection. Reviens à **0 %**, puis remonte à la même dose. |
| Abandonner | Reviens à **0 %** avant de quitter. Les notes de la grille sont intactes. |
| Inscrire | Dans **Randomize**, presse **Save**. Seules les hauteurs qui ont changé sont inscrites. Une prise réussie remet la dose à zéro. |
| Annuler ou rétablir | Reviens à l’accueil avec **Back**. Utilise **Shift + Back** pour Undo puis **Shift + Perform** pour Redo. Vérifie le nom de l’édition affichée. |
| Relancer | Sur **Randomize**, maintiens **Shift** avant de presser **Save**. Dans l’ordre inverse, Save a déjà agi. |

**Retrouver un motif de référence.** Avant de varier, touche **Note** sans tourner, presse **Back** et fais **Save**. Vérifie **Session saved**. Après avoir inscrit une variation, quitte Randomize, touche de nouveau **Note** sans tourner, puis **Back** et **Shift + Save**. Attends **Session recalled**. Dans l’essai sur les trois profils, la grille initiale est revenue à l’octet près. Avec **Back** seul, l’accueil paraissait identique mais **Shift + Save** a affiché **Randomization reset** et a conservé les notes inscrites. Le repère porte sur le motif. Pour annuler uniquement une édition, préfère Undo.

**Save** reprend la carte publiée pour la préécoute, même si tu viens d’actionner la molette. Une note déjà partie conserve sa fin. Les effets, les sorties et les mouvements de Line ou de Cycles ne sont pas enregistrés par Vary. Pour conserver ton travail sur disque, utilise **Save Project As** avec un nouveau nom.

## Si le résultat ne change pas

| Message | Suite du geste |
|---|---|
| **Select one track** | Sélectionne une seule rangée dans la banque visible. |
| **Need two pitches** | Règle deux hauteurs différentes sur des frappes admissibles. |
| **No preview** | Attends que l’aperçu soit actif avant de presser Save. |
| **Source changed** | Vérifie la piste et le motif. La dose passe à zéro. Si tu rétablis la source initiale, remonte la dose avant tout nouveau tirage. |
| **No change** | Le tirage n’a modifié aucune note. Monte la dose ou relance depuis Type. |

<p><a href="../screens/jam/b02-source.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b02-source.png" width="50%" align="top" alt="Vary · source modifiée" title="Dans cet essai, la sélection change au moment de Save. Source changed interrompt la préécoute sans inscrire de notes. Vérifie le retour à 0 % avant de rétablir ta sélection."></a><a href="../screens/jam/b02-unchanged.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@857f27250852f693b7a5ef613c94e331e9bd9dad/screens/jam/b02-unchanged.png" width="50%" align="top" alt="Vary · deuxième Save à zéro" title="No change indique que les notes sont restées intactes. Le tirage peut encore être comparé en remontant la dose. Pour préserver un Redo, utilise-le avant tout appui sur Save."></a></p>

**Attention à Redo.** Si tu viens d’annuler une édition que tu veux rétablir, fais Redo avant tout Save. Le firmware ajoute une entrée d’historique à chaque Save dans Randomize. Même à 0 %, l’ancienne branche Redo peut disparaître. Après deux Save sans écriture, le troisième Undo a atteint l’édition précédente sur le banc. Pour comparer à l’original, baisse la dose sans appuyer sur Save.

Lis le texte, même si la bulle affiche une coche verte.

**Sur Sample**, essaie le même geste avec deux hauteurs distinctes du même son. Le départ de lecture du sample est conservé. **En MIDI et sur synthé**, les notes inférieures à 12, les accords, les pas sans hauteur propre et ceux dont l’accord peut être hérité sont exclus. Les silences, les pas de seule automatisation et les pas au-delà de la longueur sont ignorés. Une modulation ultérieure peut encore rendre deux hauteurs semblables à l’oreille.

## Faire varier la durée et les accents

Dans [Cycles](jam-j14.fr.md), règle MIDI 1 sur quatre tours avec **Base**, **Soft**, **Loud** puis **Long Soft**. Le retour physique au pas 1 fait avancer Cycles, même sur un silence. Un rappel Repeat sur ce pas garde le même style. Un appui au clavier ne compte pas comme un tour. En Live Rec, le compteur avance même si une touche tenue a empêché la frappe programmée. **Cycles → Off** rend la durée et la vélocité de base.

[Auto Fill](jam-b01.fr.md) suit sa propre piste de référence. Sur deux pistes de 15 et 16 pas, le quatrième tour de Cycles et le Fill peuvent se décaler. Live Rec suspend l’automatisme. Pour le retrouver, quitte Live Rec, arrête la lecture et attends que l’arrêt soit visible avant de repartir. **Fill released** annonce que tu as relâché la commande manuelle. Le quatrième tour automatique peut continuer.

**Clavier et Live Rec.** Pour conserver la proposition, inscris-la avec **Save** avant d’enregistrer de nouvelles notes. Une frappe enregistrée sur un pas libre peut modifier la source, afficher **Source changed** et ramener Vary à 0 %. Remonter la dose recalcule alors la proposition sur la nouvelle grille. Sur un pas occupé, la touche joue sa propre hauteur et la grille peut jouer en même temps la proposition Vary. À hauteur égale, la grille peut couper puis réattaquer la note tenue.

Le projet ne gagne aucun champ. Un set d’usine ou un ancien set s’ouvre sans proposition Vary. Les morceaux enregistrés avec les fonctions Jam peuvent avoir besoin de ce firmware. Conserve les originaux.
