# FreePlay Jam · Jouer dix minutes sans rouvrir les réglages

[Feuille de route](jam-roadmap.fr.md) · [Intégration](jam-integration.fr.md) · [Essais](jam-campagne.fr.md#a01) · [Captures](screenshots.fr.md) · [Fiches des 21 fonctions](#tranches) · [Huit concerts](#concerts)

**Le test décisif est encore ouvert.** Préparer le morceau, faire évoluer deux pistes, revenir au motif initial et garder une idée sans arrêter la lecture. Aujourd’hui on peut préparer une variation de travail et rappeler celle de départ. Conserver en continu le résultat cumulé de plusieurs traitements reste un problème distinct.

Le [texte initial](https://github.com/Malakof/freeplay/blob/2c7250211e65d894c6509a8ae76c2e93ea9c8ee7/docs/jam-ergonomie-live.fr.md) conserve les hypothèses, les premières maquettes et les trois concerts d’origine. Les arbitrages ci-dessous et les fiches liées les remplacent pour le développement. **Une commande à essayer dans une fiche n’est pas une promesse du firmware installé.** A01 désigne le socle en émulation. B01 ajoute Auto Fill sur une branche distincte. B1C et B02 sont deux essais séparés dérivés de B01.

<a id="reperes"></a>

## Retrouver son motif

**Avant de jouer.** Conserver une copie du projet. Dans Variations, repérer la variation d’origine de chaque piste. Sur la rangée voulue, ouvrir la colonne 19, maintenir le pad de la source, puis presser un emplacement vide. Faire les essais sur la copie. Ne pas présumer que la colonne 1 contient la bonne version ni que les huit rangées ont la même variation libre.

| Ce qui vient de se passer | Geste de retour | Ce qui reste |
|---|---|---|
| Fill manuel ou effet tenu | Relâcher Chance ou le pad tenu. | En mode Creative, une condition automatique peut continuer. En Perform d’origine, retaper un effet verrouillé. Une note déjà partie finit selon son articulation. |
| Randomize avant Save | Sur le cadre haut, ramener Amount à 0 %. | Les pas stockés. À zéro, le tirage peut encore servir tant que le contexte est valide. |
| Préparation Pulses | Grille, piste entière, sans pas tenu, Shift + Move à gauche. | Le motif écrit. La rotation et les protections du brouillon sont perdues. |
| Mauvaise édition | Revenir à l’accueil, lire les libellés sous Shift. Shift + touche gauche sous l’écran pour Undo, Shift + droite pour Redo. | L’historique d’édition. Une tenue et une édition sont deux choses différentes. |
| Mauvaise section | Variations, pad de la variation de départ pour le cycle suivant, Shift + pad pour le prochain pas. | Les réglages de session, les mutes et les autres pistes. Le rappel collectif par encodeur tenu + pad ne convient que si la colonne a été préparée sur toutes les pistes. |
| État du motif à rappeler | Toucher Note sans tourner puis Back. Save fixe le repère avec **Session saved**. Pour le rappeler après Randomize, toucher de nouveau Note puis Back et Shift + Save. Attendre **Session recalled**. | Dans les essais B02, Back seul laisse Shift + Save affecté à Randomize. **Randomization reset** conserve les notes inscrites. Le rappel du motif ne recharge pas le projet. |

**Lecture de la façade.** HG et BG sont les touches à gauche des deux cadres de l’écran. Sous l’écran, lire le libellé de la touche gauche avant d’appuyer. Back peut fermer une page sans armer Live Rec. Vérifier le témoin REC. Au centre, Play ou Stop, et sous Shift la chaîne de motifs. À droite, Perform ou Redo. Sur la grille, les colonnes 17, 18, 19 et 20 sont Mute, Solo, Variation et Select. Shift en change la fonction. L’encodeur est la molette cliquable. Les potentiomètres tactiles gardent leur propre rôle.

Les repères d’origine viennent des manuels officiels [Play, rév. 1](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/15093926/Polyend-Play-Manual-1v6b-1.pdf) (p. 14, 18–23, 136–146 et 150–153) et [Play+, rév. 2](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/06154307/Polyend-Play-Manual-1v2v0d.pdf) (p. 18, 22–27, 166–176 et 180–181). Les fiches signalent les écarts du fork. Les images des guides montrent le firmware exécuté en émulation. Les petits cadres en texte dans les fiches sont des schémas de travail.

<a id="tranches"></a>

## Les 21 fiches de développement

Chaque fiche indique l’accès physique, la cible, la sortie pendant la lecture et à l’arrêt, le refus, le coût à mesurer et les critères de rejet. Les 9 P1 et 12 P2 conservent leurs identifiants. Une priorité concerne l’intérêt à étudier, y compris si l’essai a conduit à une décision de report.

<a id="randomize"></a>

### Randomize

Sur la page à deux cadres, garder la main sur Randomize pendant l’écoute. La rangée choisie est **la source et la destination**. Comparer à 0 % avant Save. Relever les notes envoyées, pas seulement la position du potentiomètre. Dans l’essai B02, maintenir Shift puis presser Save relance le tirage sur cette page. Dans l’autre ordre, Save a déjà agi. Faire Redo avant tout Save, même à 0 %. Sur B02, **No change** indique que les notes restent les mêmes. Une entrée peut quand même rejoindre l’historique. L’accueil seul ne signale pas le retour à la commande de motif. Dans l’essai sur les trois profils, il a fallu toucher Note sans tourner puis revenir par Back pour obtenir **Session recalled**. Voir le [test des deux retours](jam-campagne.fr.md#retour-randomize).

Dans le test de tenue sur les trois profils, Shift relâché seul, ou avec une touche de cadre, pouvait retirer les 64 pas de la sélection. Aussi, aucune promesse d’A/B par Shift + HG. Sur B02, intercepter HG en simulation conserve les 64 positions. Tester aussi le cas où HG arrive avant Shift. Les deux tirages peuvent donner la même image et les mêmes voyants. Une confirmation visible du choix reste nécessaire. Evolve ne peut pas prendre le cran de relance en butée sans une nouvelle décision explicite.

<a id="j58"></a>

- **[J58 · Vary](slices/j58.fr.md)** · P1 · Prototype B02. Save inscrit les hauteurs de la carte diffusée. À zéro, le tirage reste disponible et Redo peut disparaître.
<a id="j79"></a>

- **[J79 · Previous](slices/j79.fr.md)** · P1 · Comparaison reportée jusqu’à preuve d’un accès sans perte de sélection.
<a id="j60"></a>

- **[J60 · Step Evolve](slices/j60.fr.md)** · P1 · Conception limitée à Randomize. L’évolution autonome reste reportée.

<a id="pulses"></a>

### Fill et Pulses

Sur la grille, distinguer la règle de jeu [On Fill](jam-j20.fr.md), l’[aperçu Pulses](jam-j18.fr.md) et la [copie confirmée](jam-j22.fr.md). Préparer la règle avant le concert. Sans pas tenu, Shift + Track Length distribue, Shift + Filter tourne, Shift + Sample Attack déplace le curseur et Shift + Repeat protège. Shift + Move à gauche abandonne aussi les protections. Les colonnes latérales gardent leur rôle.

Dans le [prototype B01](https://github.com/Malakof/freeplay/pull/11), le doigt sur Chance peut prolonger le quatrième tour. Son retrait termine la tenue. Certaines pistes peuvent encore jouer le Fill. L’aperçu rythmique préparé en On Fill ou Fill Follow est l’exception manuelle, même lorsque d’autres pistes sont automatiques. Ne pas généraliser cette exception sans nouvel essai.

<a id="j57"></a>

- **[J57 · Auto Fill](slices/j57.fr.md)** · P1 · Prototype B01. Le Fill manuel reste disponible au quatrième tour.
<a id="j62"></a>

- **[J62 · Density · Stack](slices/j62.fr.md)** · P2 · Conception modifiée. Ajouter des frappes sans déplacer celles déjà proposées.
<a id="j61"></a>

- **[J61 · Relations rythmiques · Avoid](slices/j61.fr.md)** · P2 · Conception modifiée, après Stack. Réserver les positions d’une source pour dégager la cible.

<a id="line"></a>

### Line et Cycles

Préparer [Cycles](jam-j14.fr.md) et [Line](jam-j17.fr.md) dans Jam. Un tour de Cycles, un pas de Grid et une attaque de Hits sont trois événements différents. Le message de cible s’affiche brièvement au changement. Jusqu’à B01 inclus, un rappel Repeat au premier pas peut fausser les tours. Dans B1C p1, compter exclusivement les appels de grille supprime ce doublon, mais Live Rec peut lui-même supprimer ces appels. B1C p2, repris dans [B02](jam-b02.fr.md), compte la visite du premier pas avant que Live Rec ne masque la frappe. Vérifier séparément la progression et le son. Une tête de lecture synchrone ne garantit donc pas deux compteurs synchrones.

Line propose un seul choix de Groove, de Phrase et d’avance. All MIDI donne une phase à chaque piste sans dupliquer les choix. Deux longueurs existent déjà. **Skip 5 et Arch 7** sont le premier test de phase. Le lien rythmique J61 observe les places programmées avant Chance. Le lien mélodique J66 devra prouver quelle hauteur est réellement entendue et à quel instant. Ces deux liens ne partagent pas nécessairement leur source.

<a id="j52"></a>

- **[J52 · Cycles par degré](slices/j52.fr.md)** · P1 · Le prototype séparé [B2D](jam-campagne.fr.md#b2d) ajoute quatre styles par degré aux quatre tours existants. Un unisson peut écourter la note précédente. B2L conserve le compteur de B02 sans ces styles.
<a id="j59"></a>

- **[J59 · Déjà Vu dans Phrase](slices/j59.fr.md)** · P1 · Conception réduite à des suites reproductibles dans Line. Une configuration, des positions distinctes par piste.
<a id="j72"></a>

- **[J72 · Deux longueurs dans Line](slices/j72.fr.md)** · P1 · Vérifié en émulation sur B01. Arch 7 et Skip 5 se retrouvent toutes les 35 attaques. Essai sur les trois profils, écoute à faire.
<a id="j66"></a>

- **[J66 · Réponse mélodique entre pistes](slices/j66.fr.md)** · P2 · Essai reporté. Distinguer une note entendue d’une position occupée dans la grille.
<a id="j77"></a>

- **[J77 · Hauteur pilotée par un LFO](slices/j77.fr.md)** · P2 · Étude limitée à une lecture par attaque. La cadence en MIDI seul reste à qualifier.

<a id="slicer"></a>

### Slicer

Régler les [coupes](jam-j31.fr.md) puis ouvrir [PLACE](jam-j25.fr.md). Une tranche peut apparaître plusieurs fois. Protéger son identité sert un autre usage que préserver un pas ou son silence dans Pulses. L’essai des épingles doit donc faire entendre l’original pendant le choix. L’[annulation de coupe](jam-j32.fr.md) reste locale. Celle du placement concerne l’édition de pas.

Tester d’abord sur une boucle résidente. La présence d’un résultat Beat sur Play+ n’établit ni la lecture d’une boucle plus longue ni son audition sans interruption. Comparer les seuils avec [J33](jam-j33.fr.md).

<a id="j34"></a>

- **[J34 · Beat sur boucle longue](slices/j34.fr.md)** · P2 · Extension reportée. Beat sur sample résident reste disponible sur Play+.
<a id="j65"></a>

- **[J65 · Shuffle · épingles](slices/j65.fr.md)** · P1 · Prototype B1S séparé. Épingler une tranche d’origine dans PLACE protège toutes ses occurrences.

<a id="modulation"></a>

### Modulation et tenues

Une tenue doit rendre la dernière base éditée, même après un changement de page. Comparer la [modulation unipolaire](jam-j23.fr.md), la durée d’une note MIDI et [Motion](jam-j8.fr.md) sur un synthé externe. La Play peut restituer le dernier CC qu’elle a envoyé. Une modification directement sur le synthé peut lui rester inconnue.

Le premier essai de scène A/B dose une correction de Matrix sur Sample. Un preset complet, la reprise des potentiomètres de façade et le pilotage d’un CC externe sont trois extensions distinctes. Ne jamais présenter le dosage d’une scène comme une écriture du projet.

<a id="j28"></a>

- **[J28 · Temporary Control](slices/j28.fr.md)** · P1 · À étudier. Aucun geste attribué pour une tenue de durée MIDI.
<a id="j29"></a>

- **[J29 · Modulation MIDI continue](slices/j29.fr.md)** · P2 · Extension reportée. Motion reste momentané, sur des contrôleurs et destinations connus.
<a id="j55"></a>

- **[J55 · Scènes A/B](slices/j55.fr.md)** · P2 · Étude réduite à une source manuelle de Matrix sur une piste Sample.

<a id="live"></a>

### Conduite du morceau

La grille reste le point de départ. Sur les deux banques, utiliser les pads Mute et Solo pour construire la section. Conserver une variation de référence par piste. Une future prise doit être accessible avant que le tour entendu ne soit remplacé. Revenir de Perform, vérifier la sélection et tenir une combinaison dans le temps d’un seul tour peut déjà faire perdre l’idée. Mesurer ce délai avant de choisir une commande.

<a id="j67"></a>

- **[J67 · Energy et mutes](slices/j67.fr.md)** · P2 · Reportée. Utiliser d’abord Mute et Solo pour les entrées et les retraits de pistes.
<a id="j69"></a>

- **[J69 · Capturer un tour MIDI](slices/j69.fr.md)** · P2 · Étude reportée. Sauver les paramètres d’un tour complet sur une variation vide.

<a id="perform"></a>

### Perform et repères

En mode Creative sur la banque MIDI, choisir les pistes avant Perform. Les colonnes 11–12 donnent [Echo](jam-j7.fr.md), 13–14 [Motion](jam-j8.fr.md), 15–16 [Loop](jam-j10.fr.md). Une seule demande est active. Tenir deux pads puis relâcher le dernier ne rend pas le premier. En l’absence de sélection, la fonction du fork peut laisser le firmware d’origine agir. **Si la commande est restée à Perform d’origine**, notamment sans sélection MIDI valide, une frappe brève peut verrouiller un effet. Guetter l’invite de sélection d’origine et vérifier les pads. Retaper celui qui est resté actif et contrôler le son avant de sortir, puis à la réouverture. Loop peut agir sans sélection. Le retrait du doigt ne suffit que pour une tenue momentanée.

Le manuel Play comporte une réserve sur Perform en MIDI, puis décrit une page MIDI et un regroupement des pistes qui partagent un canal ou un synthé (p. 150–153). La section Play+ décrit le verrouillage et la tenue (p. 180–182). Vérifier sur le firmware utilisé la sélection effective des deux banques. Le mode Creative de Jam a ses propres conditions.

Ne pas demander au musicien de lire en permanence une ligne de texte qui disparaît ou masque le réglage. Afficher la cible avant l’opération, puis sa conséquence. Doubler une couleur par une position, une forme ou un libellé. Vérifier les trois [palettes](jam-j24.fr.md) sous plusieurs éclairages réels.

<a id="j39"></a>

- **[J39 · Priorité de capture dans Loop](slices/j39.fr.md)** · P2 · Essai de priorité à la sélection. La boucle courante reste une prise éphémère.
<a id="j41"></a>

- **[J41 · Loop et Echo simultanés](slices/j41.fr.md)** · P2 · Reportée jusqu’aux mesures de charge et de fins MIDI. Aujourd’hui le dernier pad de scène prend la main.
<a id="j24"></a>

- **[J24 · Palettes et états](slices/j24.fr.md)** · P2 · Implémentée pour les repères Jam. La lisibilité sur appareil reste à vérifier.

<a id="carte"></a>

## Carte des commandes et des sorties

| Surface | En jeu | Ce qu’on peut garder et comment sortir |
|---|---|---|
| Accueil, grille et Variations | 17 Mute, 18 Solo, 19 Variations, 20 Select. Shift + Chance sans tourner pour Fill. | Relâcher le geste. Retrouver la variation de départ sur chaque rangée. |
| Menu → Jam | Encodeur pour la cible, la règle et le style. Préparer avant Play. | Back quitte le menu. Off enlève la règle. Quitter ne coupe pas Cycles ou Line. |
| Randomize | HG pour la dose et BG pour le type. [Vary sur B02](jam-b02.fr.md) et les prototypes suivants. | Dose nulle pour comparer. Save inscrit les valeurs proposées, même à l’accueil après Back. Pour quitter ce contexte, toucher Note sans tourner puis Back. Previous et Freeze restent à éprouver. |
| Chance et P-Lock | Tenir le pas et cliquer l’encodeur. Vérifier P-Lock added. Dans Chance, BG sélectionne l’action. | Pour enlever le verrou, tenir le pas, cliquer et vérifier P-Lock off. Un appui sur le pad seul peut changer le pas. |
| Pulses | Grille sur une piste entière. Shift et les potentiomètres de la rangée inférieure. | Shift + Move à gauche efface le brouillon. À l’arrêt seulement, variation libre, armement puis confirmation distincte. |
| SLICES → PLACE | Shift + BG pour entrer, encodeur pour le mode, pads pour écouter, HG pour relancer Shuffle. | Back abandonne, clic inscrit le placement. Rétablir les pas depuis l’accueil. |
| LFO → Matrix | Sélectionner la source avant de modifier un dosage. BG bref pour entrer dans la matrice. | Back libère d’abord une case tenue. Une édition de modulation peut subsister. |
| Perform MIDI Creative | Sélection puis maintien d’un effet. L’autre main reste libre tant qu’il n’y a pas de cumul. | Relâcher le dernier pad Creative. Si le mode d’origine est intervenu, retaper tout pad resté actif et vérifier les fins. |
| Prise de sortie | Aucun accès général aujourd’hui. | Un tour complet, une destination libre et un chemin de retour restent à démontrer. |

**Contacts.** Pour toute extension, traiter l’entrée, les mouvements, la perte de page et les deux ordres de relâchement. Consommer la fin d’un contact pris par Jam même si la page disparaît. Ne pas voler un appui bref au profit d’un double ou d’un long sans comparer la latence. Conserver le double appui de réinitialisation là où il existe. Un potentiomètre tactile envoie un contact avant le premier cran. Tester la main posée sans mouvement, la rotation lente, la butée et le retrait après Stop.

**Quatre retours.** Freeze signifie garder la dernière proposition publiée pendant que le transport avance. Reset reste local au paramètre désigné. Home désigne le retour à l’accueil, sans remise à zéro générale. Undo et Redo portent sur les éditions qui ont effectivement rejoint l’historique. Ni la sortie de page ni Stop ne valent Undo.

### Faut-il une page Live ?

| Solution comparée | Gain et coût physique | Décision |
|---|---|---|
| Conserver les surfaces actuelles | Aucun écran ajouté. Environ huit actions pour six mutes et deux changements de banque dans l’exercice proposé. Le retour commun et la prise manquent encore. | Retenue pour le socle. Chronométrer sur l’appareil. |
| Page supplémentaire dans Jam | Deux transitions ou plus par aller-retour, plus le choix du paramètre. Environ 22 gestes dans la simulation de la même montée. Même si la liste est réutilisée, chaque liaison ordinaire ajoute un mot de réglage, des descripteurs et le coût de son rendu. | Reportée. Évaluer une compilation comparée seulement si les prises ou les entrées groupées échouent. |
| Raccourci global, bandeau ou double appui | Risque de désélection, d’annulation d’une tenue ou de retard de la commande initiale. Le nom du motif et Audio CPU occupent déjà le bandeau. | Écarté sans preuve d’un contact libre. Privilégier un message local. Exiger un état durable et un arrêt accessible pour tout moteur autonome. |

Les nombres de gestes sont des hypothèses à chronométrer. Aucun poids binaire de page Live n’a été mesuré. Comparer le premier utilisateur à la même image sans cette fonction sur les trois profils, région par région, avec la RAM réellement allouée et la pile en interruption. B01 occupe 4 116 des 4 120 octets de Jam. Ne pas compter deux fois une zone de bourrage ou préallouer un gestionnaire de pages, de gestes ou de copies. B02 réemploie le double plan de Thin exclusivement. J65 devra prouver son stockage dans le Slicer. Aucun changement de format prévu.

<a id="combinaisons"></a>

## Combinaisons

« Admise » décrit le périmètre indiqué. « Sous condition » est un contrat d’essai, parfois pour deux fonctions futures. « Exclue » signifie qu’il faut quitter ou libérer la première fonction avant la seconde. La présence dans ce tableau ne vaut pas validation sur carte.

| Combinaison | Statut | Règle musicale et contrôle |
|---|---|---|
| Line, Groove et Phrase | Admise en J17 | Une hauteur et un accent, une phase par piste en Hits. Mesurer aussi 7 × 5. |
| Fill manuel et Auto Fill | Admise sur B01 | Le doigt prolonge le tour. Le relâchement ne désactive pas l’automatisme. |
| [P-Lock et Repeat](jam-b2r.fr.md) | Admise sur B2R pour le filtre verrouillé | Après une répétition, un seul envoi de filtre sans attaque. Les notes ordinaires restent exposées sur la même piste. |
| Rnd Cutoff et Filter CC | Sous condition | Le dosage global peut remplacer le tirage local. Revenir à 0 % pour le vérifier. Tester sur une piste isolée. |
| Vary et Previous | Sous condition | A → B → A à dose et source inchangées. Invalider au changement de contexte. |
| Vary et Evolve | Sous condition | Même carte, deux modes. Geler à la frontière sans produire une édition. |
| Vary et degré Cycles | Sous condition | Écouter les deux, écrire seulement les hauteurs de Vary. |
| Déjà Vu et longueurs indépendantes | Sous condition | Deux périodes divisant 210, sans rupture à la 211e attaque. |
| Déjà Vu et Groove | Sous condition | Conserver une seule avance pour les voix d’un accord. |
| Density et Auto Fill | Sous condition | Maintenir l’exception manuelle de l’aperçu Pulses. |
| Density et Link sur la même piste | Exclue | Un seul brouillon rythmique par cible. |
| Link rythmique et réponse mélodique | Sous condition | Distinguer grille figée et note entendue. Interdire les boucles entre pistes. |
| Déjà Vu et hauteur LFO sur une piste | Exclue | Un seul choix dans Phrase. |
| Energy et scènes | Sous condition | Destinations distinctes, aucune commande implicite commune. |
| Energy et mute manuel | Sous condition | Le mute manuel demeure prioritaire au retour. |
| LFO CC et scène sur le même CC | Exclue | Identifier le port, le canal et le contrôleur déjà pris. |
| Temporary et scène sur le même paramètre | Exclue | Un seul écart. Rendre la dernière base après relâchement. |
| Loop et Echo | Exclue actuellement | Étude J41 après vérification des fins, de la charge et des deux ordres de relâchement. |
| Evolve et prise | Exclue actuellement | Un tour complet et une autonomie après sortie seraient nécessaires. |
| Shuffle et changement de coupe ou de sample | Exclue | Prévenir et invalider la proposition. Aucun clic ne doit encore l’inscrire. |
| Pulses et Swap ou Scatter sur la cible | Exclue du contrat | Vérifier le refus et la préservation des protections avant extension. |
| Prise et copie Pulses armée | Exclue | Un seul propriétaire de la copie. Préserver la destination. |

<a id="concerts"></a>

## Huit répétitions de dix minutes

Ces partitions de test viennent de la simulation contradictoire de Fable. Les contrôles ciblés confirment certains gestes. **Aucune répétition complète sur instrument n’est attestée.** Avant chaque essai, préparer les routages, un projet de travail, une variation de référence et une destination libre. Noter le profil, la version, le tempo et le point de retour. Aucune réouverture de configuration du premier Play au dernier Stop. Noter séparément les changements d’écran de jeu.

### 1 · Techno progressive

1. Avant Play, dans B01, régler **Jam → Auto Fill** sur la piste de référence. Sur la grille, écouter le passage entre les tours 3, 4 et 5. Main gauche sur les mutes, droite libre. Vérifier une caisse claire en Fill et une autre en No Fill.
2. Sur un essai Vary, choisir MIDI 1, toucher Randomize, **BG**, tourner jusqu’à Vary, **HG** puis doser. Ne pas enchaîner aveuglément avec Filter. Quitter Randomize peut supprimer l’aperçu. Vérifier la copie de travail avant Save.
3. Dans Variations, appeler une autre variation du charleston. En B01, vérifier le retour manuel. Revenir au motif par la variation de départ et jouer le Fill au toucher. **Échec à consigner** si la relance automatique est indispensable, car réarmer exige un arrêt observé. Comparer à une condition de pas qui saute trois tours et joue le quatrième, sans supposer qu’elle pilote Hits Mirror.

### 2 · Jungle et remix de breaks

1. Sur Play+, préparer les coupes d’une boucle courte avant le concert. Dans SLICES, **Shift + BG** ouvre PLACE. Choisir Shuffle. Une main auditionne aux pads, l’autre relance par **HG**. Écouter la grosse caisse avant chaque décision.
2. Relâcher tous les pads. **Back** abandonne. Répéter puis cliquer l’encodeur pour écrire sur la copie. Vérifier Undo et Redo depuis l’accueil. Les positions et les coupes doivent rester identiques.
3. Comparer une et deux mesures stéréo, puis deux mesures mono à 170 BPM. Relever les limites d’écoute et d’analyse séparément. Si la boucle longue ne réside pas en mémoire, rester sur une découpe préparée. Les épingles J65 et l’analyse longue J34 demandent deux essais distincts.

### 3 · Ambient génératif

1. Avant Play, choisir **Line → All MIDI**, **Advance → Hits**, **Groove → Skip 5** et **Phrase → Arch 7**. Affecter deux routes MIDI distinctes. Sur la grille, écouter 35 attaques par piste avec des silences décalés.
2. Une main retire et ramène la seconde piste au mute. L’autre joue un Fill manuel. Noter les phases de chaque piste. Un accord n’avance qu’une fois en Hits. Ne pas assimiler la reprise du son à la remise à zéro du compteur.
3. Revenir aux variations de départ. Si la phrase exige un autre préréglage Line dans le menu, **compter une rupture**. Les deux pistes partagent actuellement la configuration. Les préréglages J59 restent à essayer. J72 mesure la combinaison existante.

### 4 · House, basse et batterie improvisées

1. Sélectionner la basse MIDI, choisir le clavier avec View. Vérifier le texte **Live Rec**. Si la touche indique Back, revenir d’abord à l’accueil. Activer Live Rec, chercher le témoin **REC**, jouer la basse puis désactiver l’enregistrement.
2. Revenir à la grille Sample et sélectionner la batterie entière. Sans tenir de pas, maintenir Shift d’une main et tourner Track Length de l’autre. En On Fill, retoucher Shift puis Chance. Relâcher Shift, puis Chance au retour souhaité.
3. Comparer la piste enregistrée et la batterie d’origine. Live Rec peut faire tomber l’automatisme. Un pad sur la rangée préparée peut sortir de Pulses. La copie Pulses impose Stop. Ne pas compter cette opération comme une capture en continu.

### 5 · Tout MIDI, plusieurs synthés externes

1. Préparer quatre canaux Jack et une route USB, dont un numéro de canal identique sur les deux ports. Sélectionner la cible MIDI avant Perform. Laisser passer une attaque séquencée pour identifier la route.
2. Une main tient Echo, relâche, puis essaie Loop et enfin Motion. L’autre agit sur les sélections uniquement entre deux prises. Ne pas compter sur la reprise du premier effet après le second. Essayer à part un canal partagé et une piste sans route.
3. Vérifier chaque récepteur. Sur une copie, refaire le test sans sélection. Retaper tout effet resté verrouillé avant de sortir de Perform. Rouvrir et vérifier que rien ne reprend. Le code actuel peut laisser agir Perform d’origine. Bloquer toute extension simultanée qui laisse une note, un CC ou un effet maintenu.

### 6 · Depuis un motif vide

1. Préparer uniquement le projet et les sorties. Grille Sample, choisir un son, poser une frappe, sélectionner la piste. Ajouter quelques frappes à la main. Passer en MIDI et jouer quatre notes distinctes avec Chord sur None.
2. Lancer la lecture, préparer Pulses sur une rangée et tester Vary sur une autre dans les versions concernées. Utiliser une main pour sélectionner et l’autre pour doser. Une piste vide ne fournit aucune source. Une seule hauteur donne une variation sans différence audible.
3. Chronométrer la première variation utile. Garder l’original sur sa variation, ramener la dose à zéro et comparer. Vérifier que ni les silences ni les pas de contrôleurs ne sont devenus des notes.

### 7 · Récupération d’une erreur

1. Pendant la lecture, choisir volontairement un mauvais dosage, puis une mauvaise cible. Relâcher le geste en cours. Lire la cible avant d’agir. Sur Randomize, ramener le dosage à zéro. Sur la grille Pulses, **Shift + Move à gauche** abandonne la préparation, protections comprises.
2. Pour une écriture déjà faite, revenir à l’accueil, contrôler le libellé et utiliser Undo. Essayer Redo séparément. Pour une autre section, rappeler la variation d’origine. Ne jamais utiliser Reset par réflexe sur une page de paramètre.
3. Toucher Note sans tourner, puis Back et Save. Vérifier **Session saved**. Ouvrir Vary, doser puis Save. Sur une copie, comparer les deux retours après Back. Essayer Shift + Save directement, puis recommencer en intercalant le toucher de Note et Back avant Shift + Save. Comparer les messages et la grille au repère. Compter les contacts, les sorties de page et les notes restées actives. Un retour à la bonne variation ne rend pas un réglage de session perdu. En cas de note bloquée, arrêter l’essai et consigner le port, le canal et le dernier geste.

### 8 · Garder une mesure avec plusieurs traitements

1. Sur une copie MIDI, préparer Cycles puis Line. Jouer la séquence avec Vary, sans quitter la page pour Perform. Comparer les hauteurs de la carte, les sorties MIDI et les octets écrits par Save.
2. Refaire avec un effet Perform, séparément. La main posée sur Loop ne peut pas simultanément changer de page en garantissant la tenue. Une prise rétrospective exigerait un accès au gel dans ce contexte et une mesure complète reconnaissable.
3. Rejouer le test du repère de motif de la répétition 7, cette fois avec Line et Cycles. Retirer les traitements et relire. Distinguer une carte de notes sauvegardée, un effet tenu et une prise de sortie. **Une prise fidèle de l’ensemble en lecture reste indisponible.** Comparer le résultat à une trace indépendante. Le passage par Stop pour copier reste un échec du critère de continuité.

Pour chacun des huit essais, relever les minutes 0, 2, 5, 8 et 10, les menus rouverts, la commande indisponible, le nombre maximal de mains, la piste et le port, les retours réussis et la partie réellement conservée. Noter séparément le ressenti musical, les mesures physiques et les assertions de l’émulateur.

## Arbitrage de la première revue globale

Fable a examiné l’étude d’origine, les deux manuels, les écrans, les branches et les huit parcours. Ses objections et les réponses sont reprises ici. Le détail des propositions par fonction se trouve dans les 21 fiches. [Preuves et seconde lecture](jam-campagne.fr.md#revue-ergonomique).

| Question | Décision et motif |
|---|---|
| 1 · Compteur avant J52 | **Retenue.** Isoler B1C. Un rappel Repeat ne constitue pas un nouveau passage. Le retour après Stop doit rester possible hors grille. |
| 2 · Réarmer automatiquement J57 | **Modifiée.** D’abord rendre le repli lisible. Reprendre uniquement sur une frontière certaine et après vérification des 16 pistes. Une variation ou Live Rec doit pouvoir rester en manuel sans accent inattendu. Comparer les conditions natives par pas. |
| 3 · Faire de la colonne 1 un retour universel | **Modifiée.** Choisir et protéger la variation initiale de chaque rangée. Aucune colonne réservée, aucune copie implicite. Certaines pistes ont déjà un arrangement. |
| 4 · Un seul nouveau tirage | **Modifiée.** Documenter un cran supplémentaire en butée de Type pour B02. Conserver les raccourcis d’origine. Ne pas détourner Shift + BG. |
| 5 · Previous pour quatre octets | **Modifiée.** Quatre octets décrivent une graine. Il faut encore prouver le contexte, la validité, la réinitialisation et le coût de l’accès. |
| 6 · Vérifier Save et Live Rec | **Retenue.** Banc de façade sur l’instrument virtuel, trace de la sortie et comparaison des octets. Vérifier la route de chaque frappe et le véritable état REC. |
| 7 · Refuser Perform sans sélection | **Modifiée.** Rendre le refus explicite dans le contexte Creative MIDI réservé. Préserver les effets d’origine dans les autres contextes. Prouver d’abord l’action réelle du firmware d’origine, retour de fonction insuffisant. |
| 8 · État permanent dans le bandeau | **Modifiée.** Garder d’abord le nom du motif et Audio CPU. Essayer un mot court local à l’action. Exiger une indication persistante et un geste d’arrêt avant toute activité autonome invisible. |
| 9 · Imprimer Pulses en lecture | **Écartée pour le premier essai.** Une écriture sur la piste source ferait perdre la référence. Conserver la copie explicite à l’arrêt et inscrire la limite dans le test de continuité. |
| 10 · Réutiliser le corps de Pulses | **Reportée.** Son contenu sert à la copie. Démontrer les durées de vie, les exclusions, la restitution et le gain au premier besoin. Aucune union mémoire anticipée. |
| 11 · Tenue J28 | **Modifiée.** Différer tout contact qui édite aussi la durée ordinaire. Le toucher sous Shift partage déjà des gestes avec la grille. Tester séparément l’entrée, les deux relâchements et la perte de page. |
| 12 · Beat long avant les épingles | **Modifiée.** J34 traite le besoin des longues boucles Play+. J65 peut s’essayer sur une boucle résidente des trois profils. Une piste courte ne doit pas dépendre du futur analyseur long. |
| 13 · Vue Live et Energy | **Reportées.** Éprouver les mutes et les variations sur une répétition chronométrée. Une nouvelle page doit supprimer des gestes et donner accès au retour comme à la prise. |
| 14 · Fiabilité du Fill tactile | **Retenue.** Sur carte, tenir Chance quatre mesures après avoir relâché Shift. Vérifier la perte de contact, les changements de page et les LED sous plusieurs éclairages. |

**Autre proposition écartée.** Étendre Save aux traitements de sortie modifierait son contrat. Le musicien risquerait de réappliquer Line ou Cycles à des valeurs déjà transformées. Distinguer une écriture de paramètres, une boucle momentanée et une future capture de notes sur une destination explicitement nommée.
