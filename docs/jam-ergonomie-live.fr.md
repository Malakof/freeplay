# FreePlay Jam · Jouer les 21 fonctions P1 et P2 sur Play et Play+

[Feuille de route](jam-roadmap.fr.md) · [Intégration des modules](jam-integration.fr.md) · [Suivi des essais](jam-campagne.fr.md) · [Captures actuelles](screenshots.fr.md)

**Document de conception pour la revue Fable high.** La revue précédente portait sur la feuille de route. Les gestes nouveaux, écrans schématiques et combinaisons ci-dessous attendent une critique, des essais de façade et une écoute. La numérotation J reste celle de la campagne.

**But du test en concert** — Après préparation, jouer dix minutes sans rouvrir les réglages, improviser une variation, la comparer, retenir une mesure et revenir au morceau sans perte de note ni écriture involontaire.

[Repères](#reperes) · [Priorités et tranches](#tranches) · [Randomize](#randomize) · [Fill et Pulses](#pulses) · [Line et Cycles](#line) · [Slicer](#slicer) · [Modulation](#modulation) · [Live](#live) · [Perform](#perform) · [Compatibilité](#combinaisons) · [Trois concerts](#concerts) · [Revue et essais](#revue)

<a id="reperes"></a>

## Lire les propositions

Trois niveaux de preuve sont à distinguer.

- **Existant** désigne un comportement décrit dans les guides ou visible dans le code examiné. Il peut dépendre d’une version de développement.
- **Prototype** désigne un travail repéré dans une branche ou un répertoire de travail. Une capture ou un essai d’émulation ne vaut pas validation matérielle.
- **Proposition** désigne une décision à éprouver. Tous les schémas en texte représentent des intentions d’écran. Les libellés courts sont en anglais comme dans le firmware. Les proportions, le rafraîchissement et la place réelle à l’écran restent à vérifier.

La référence locale examinée est A01, `feature/jam-beta1-reliability` au commit `b0f82f8`. Le prototype B01 de J57a est documenté sur `feature/jam-fill-fourth` à `5a49d7d` dans `docs/jam-b01.fr.md`. J58a est en cours de travail sur `feature/jam-vary-study`, avec des changements locaux à distinguer du dernier commit. Au début de la revue, retrouver les révisions actives et leurs fichiers locaux. Le guide de [J19](jam-j19.fr.md) décrit un périmètre antérieur.

### Sept espaces, une seule nouvelle vue transversale à évaluer

| Où aller | Ce qu’on y prépare | Ce qu’on joue |
|---|---|---|
| Randomize | Une phrase alternative | Dosage, comparaison, évolution et gel |
| Pulses, sur la grille | Un rôle ou une relation et des protections | Densité, rotation et Fill |
| Line et Cycles | Une source de hauteur, des longueurs et quatre tours | Changement de contour, répétition et décalage |
| Slicer | Les coupes, les tranches fixes et les groupes | Préécoute et nouveau mélange |
| Matrix | Les destinations et leurs bornes | LFO, contrôle continu MIDI et scènes |
| Perform | Les pistes prises en compte et le mode Creative | Loop, Echo et CC Motion au pad |
| Live, à essayer | Les seuils, la scène et la prise armée | Energy, passage A/B, retour Home et gel de la prise |

**Jam** reste le menu de préparation. Regrouper les réglages par usage et conserver le dernier élément sélectionné. Ne montrer les détails d’une fonction que si son mode les rend utiles. Tester d’abord les lignes et messages existants avant d’ajouter une page.

### Lire la façade sans ambiguïté

**HG** et **BG** sont les touches du haut et du bas à gauche de l’écran. Elles se distinguent des trois touches **sous** l’écran. L’encodeur est la grosse molette cliquable. Les cinq potentiomètres du bas sont les commandes physiques de la rangée inférieure. `S1` désigne la piste Sample 1, `M1` la piste MIDI 1. Un tour est le retour d’une piste à son premier pas. Une mesure de capture est une durée musicale du transport.

| Geste ou état | Convention à conserver |
|---|---|
| Pad tout à droite d’une rangée | Sélectionner la piste cible. Dans une vue de liaison, garder la cible affichée pendant le choix de la source. |
| Toucher ou tourner un potentiomètre | Afficher sa fonction ou régler la valeur. Éviter qu’un simple toucher écrive une modification. |
| HG et BG | Nommer les deux fonctions au bord gauche. Sous Shift, afficher leurs alternatives avant l’action. Garder les doubles appuis et gestes d’origine hors du contexte concerné. |
| Encodeur | Tourner pour parcourir, cliquer pour éditer, tourner puis cliquer pour finir dans une liste. Conserver ses fonctions propres dans PLACE, Matrix et les vues de forme d’onde. |
| Touches sous l’écran | Conserver le transport au centre et les actions Back et Perform là où elles existent. Aucun raccourci global supplémentaire. |
| Tenue puis relâchement | L’écran qui reçoit la pression reste responsable du relâchement, même après un changement de page. Un geste consommé ne redéclenche rien au retour. |
| Back et annulation | Indiquer la portée. Sortir d’une page, abandonner un aperçu et couper un automatisme sont trois actions distinctes. À l’accueil, Shift + Back annule une édition et Shift + Perform la rétablit. |
| Save | Nommer ce qui sera inscrit. Dans Randomize, Save applique les paramètres proposés. Une sauvegarde de projet pendant une tenue conserve la base et les éditions manuelles. |

Les libellés `PREVIEW`, `LIVE`, `HOLD`, `LOCK` et `READY` signalent respectivement un aperçu, un comportement autonome, une tenue, un résultat figé et une prise complète. Les associer à l’objet dès que deux états coexistent, par exemple `VARY LOCK` et `TAKE READY`. Afficher la piste ou la route et le motif d’un refus. Privilégier un bandeau de contexte lisible à une multiplication de voyants.

**Règle de sortie proposée.** Relâcher enlève la tenue. Stop coupe les voix, les répétitions et les actions différées, puis remet les phases dans leur état initial. Il doit préserver une prise déjà figée pour permettre sa copie. Un changement de projet invalide tout état temporaire et ne laisse aucun émetteur armé. Pour chaque mode, fixer séparément le comportement au changement de motif et à la reprise de lecture.

<a id="tranches"></a>

## Priorités et premières décisions

Les 9 fonctions P1 et les 12 fonctions P2 se lisent par usage. Une ligne indique la première tranche concernée. Les extensions citées dans les fiches restent conditionnelles. Le classement du [suivi](jam-campagne.fr.md) reste la référence.

| Lot | Priorité | Première expérience à rendre jouable | Point à décider avant de coder ou de poursuivre |
|---|---|---|---|
| [J57](#j57) | P1 | Fill au quatrième tour | J57a, synchronisation et lisibilité du retour manuel |
| [J58](#j58) | P1 | Variation monodique pondérée | J58a, écoute identique à Save et Redo |
| [J79](#j79) | P1 | Comparer les deux derniers tirages | J79a avec J58a, touches libres et validité des graines |
| [J52](#j52) | P1 | Décaler le degré sur un tour | J52a, conserver les quatre styles existants sans ajouter de voix |
| [J60](#j60) | P1 | Évoluer tous les quatre tours | J60a, sortie de page, gel et écriture |
| [J65](#j65) | P1 | Protéger le kick dans Shuffle | J65a, identité de tranche et préécoute au pad |
| [J28](#j28) | P1 | Tenir un écart de durée MIDI | J28a, prise et restitution du geste. Copie à l’arrêt en J28b |
| [J59](#j59) | P1 | Geler une suite de degrés | J59a, une cible d’abord. Mesurer le coût par piste |
| [J72](#j72) | P1 | Jouer sept hauteurs contre cinq accents | J72a avec J59a, gestion de la phase |
| [J24](#j24) | P2 | Reconnaître les états des pads | Palette actuelle, essais LED au fil de chaque écran |
| [J62](#j62) | P2 | Doser une rangée de batterie | Rôle et classement stable dans Pulses |
| [J61](#j61) | P2 | Caler ou écarter deux pistes | Source figée, longueur, sens et vitesse compatibles |
| [J67](#j67) | P2 | Faire entrer les pistes par seuils | Vérifier l’accès Live et l’indépendance des mutes |
| [J39](#j39) | P2 | Isoler les pistes dès la prise Loop | Séparer prise et restitution |
| [J69](#j69) | P2 | Conserver une mesure MIDI terminée | J69a, prise mono, destination vide et coût mesuré |
| [J34](#j34) | P2 | Découper une boucle plus longue | Analyse progressive et annulable sur Play+ |
| [J29](#j29) | P2 | Faire bouger un CC connu | Une route, cadence et priorité aux fins de notes |
| [J55](#j55) | P2 | Parcourir deux états sonores | J55a après J28a, une destination Matrix avant les CC |
| [J41](#j41) | P2 | Superposer Echo et Loop | Une paire après mesure de la charge et des fins de notes |
| [J66](#j66) | P2 | Faire répondre une ligne à une autre | Unisson et mouvement contraire, sans doubler les voix |
| [J77](#j77) | P2 | Transformer deux LFO en hauteurs | Échantillonner à l’attaque sur une piste MIDI |

<a id="randomize"></a>

## Randomize · trouver, comparer et faire évoluer

[Écran actuel de choix du type](../screens/jam/scale-walk.png) · [Dosage actuel](../screens/jam/amount.png) · [Fonctionnement des boucles J12](jam-j12.fr.md)

<a id="j58"></a>

### J58 · Vary

**Prototype en travail, habillage proposé.** Sur une basse MIDI ou un sample mélodique, redistribuer les hauteurs déjà présentes. Une hauteur fréquente a plus de chances de revenir.

~~~text
MIDI 1          PAT 1    > 120
AMOUNT          PREVIEW
o*ooo*ooo*ooo*oo           35%
TYPE            VARY
6 PICKED           4 CHANGED
Back         Stop      Perform
~~~

1. Sélectionner une piste monodique, toucher Randomize et choisir la zone Type avec BG. Tourner jusqu’à `Vary`.
2. Choisir Amount avec HG. Monter de 0 à 20 puis 40 %. Le dosage vise la proportion de frappes admissibles tirées. Une hauteur peut retomber sur sa valeur initiale. Un compteur éventuel doit distinguer les frappes tirées des modifications audibles.
3. Sur les pads, signaler uniquement les différences de hauteur de la page visible, figurées par les quatre astérisques du schéma. Garder les silences, les contrôleurs seuls, les vélocités et les microdécalages.
4. Redescendre à 0 % pour réécouter la base. Save inscrit les seules hauteurs proposées. À l’accueil, Undo puis Redo doivent restituer exactement le tirage.

**Cas à trancher.** Aucun choix utile, accord, sélection multiple ou périmée. Préférer une explication courte à une fausse variation. Le passage à une autre page de paramètre coupe la préécoute classique. Tester aussi les pas 17 à 64 et les deux banques.

<a id="j79"></a>

### J79 · Previous

**Proposition.** Réserver la comparaison à la proposition courante et à la précédente. Le musicien peut écouter A, demander B, puis choisir A sans écriture intermédiaire.

~~~text
MIDI 1       VARY       SHIFT
HG  PREV           A  [B]
BG  NEW            35%
    SAVE PITCH
~~~

- Dans Vary uniquement, essayer **Shift + BG** pour un nouveau tirage et **Shift + HG** pour alterner A et B. Tant qu’un seul tirage existe, afficher `NO PREV` ou griser la commande. Garder le réglage de Type et Amount intact hors Shift.
- Une graine ne suffit que si la source, la sélection, la longueur et les réglages sont encore compatibles. Comparer les deux tirages au même dosage et définir sa gestion à 0 %. Invalider après édition externe, changement de banque ou de motif.
- Après Save, revenir à l’historique d’édition du projet. Si une touche est déjà utilisée, tester un choix contextuel à l’encodeur. Vérifier les appuis doubles, le relâchement de Shift, le nouveau tirage d’origine et la commande de remise à zéro.

<a id="j60"></a>

### J60 · Step Evolve

**Proposition.** Préparer l’évolution dans Jam, au voisinage des réglages Randomize. Depuis Vary, comparer un accès contextuel et un appui prolongé sur NEW. Un appui long ambigu risquerait de perdre le tirage courant. Préférer la commande explicite si le test le confirme.

~~~text
MIDI 1       VARY EVOLVE
Every            4 turns
Amount               25%
State                RUN
GEN 03        NEXT   2/4
Back        Stop    Perform
~~~

1. Armer explicitement `Run`. J60a prépare une nouvelle carte tous les quatre tours depuis la base. Ne publier qu’une carte complète à la frontière. Si la préparation est en retard, garder l’ancienne et l’indiquer.
2. `Freeze` conserve la proposition entendue. `Run` reprend et `Base` retire l’évolution. Tester Save après gel avec l’indication `SAVE PITCH`. Aucun tour ne doit créer une édition ni consommer Undo.
3. **Décision structurante.** Essayer un Run autonome qui survit à la sortie de Randomize, distinct de Preview. Rendre la cible et l’arrêt accessibles en revenant. Si la durée de vie du plan empêche cet usage, limiter la première tranche à l’écran et documenter les combinaisons indisponibles.

**Essai critique.** Entendre A pendant quatre tours, laisser arriver B, figer B juste avant C, changer de page puis revenir. Vérifier la hauteur réellement sauvée et le retour à la base. Un seul aperçu Randomize pour l’instrument, partagé avec Thin, Swap et Scatter.

<a id="pulses"></a>

## Fill et Pulses · distribuer les frappes

[Grille et copie J18](jam-j18.fr.md) · [On Fill J20](jam-j20.fr.md) · [Confirmation J22](jam-j22.fr.md) · [Affichage actuel](../screens/jam/pulses.png)

<a id="j57"></a>

### J57 · Auto Fill

**Prototype B01.** À l’arrêt, choisir `Menu → Jam → Auto Fill → Sample 1`. Sur S2, programmer une caisse claire au pas 13 avec `No Fill` et une autre au pas 16 avec `Fill held`. Pour changer la condition, tenir le pas, appuyer sur Shift et tourner Chance. Démarrer au premier pas.

~~~text
JAM                   > 120
Auto Fill          Sample 1
Ref S1   16      TURN 3/4
NEXT FILL              1
Back        Stop    Perform
~~~

Le choix de référence et le message `Fill on turn 4` existent dans B01. Le compteur continu ci-dessus est proposé. Sur huit tours, la caisse claire passe du pas 13 au pas 16 aux tours 4 et 8. Rien ne change sans condition, miroir ou autre destination de Fill. Le compteur suit la grille, silences compris. Repeat et le clavier ne l’accélèrent pas.

- **Main sur le Fill.** Sans pas tenu, maintenir Shift puis toucher Chance sans tourner. Relâcher Chance retire la demande manuelle. Un Fill automatique en cours continue jusqu’à la fin de sa fenêtre. Distinguer à l’écran `MAN`, `AUTO` et leur superposition.
- **Exception B01.** Pendant une préécoute On Fill ou Fill Follow, seule la piste préparée reste sous contrôle entièrement manuel, y compris pour ses conditions et son miroir. Les autres gardent l’automatisme. Unifier ces comportements serait un changement à arbitrer.
- **Limites B01.** Les 16 pistes, même vides, démarrent au pas 1, en avant, à vitesse 1/1, sur la première variation sans autre variation en attente. Longueurs fixes de 1 à 64 pas. Désactiver Live Rec, Reverse et les effets réordonnant la lecture. Une référence de 16 définit la fenêtre globale 49–64, même sur une piste de 15. Vérifier la perte de phase, les redémarrages rapides et l’affichage `Manual Fill only`.
- **Retour.** `Auto Fill → Off` conserve les conditions écrites sur les pas. Les enlever séparément avec `Gate Off` si nécessaire. Une autre référence choisie en lecture demande un arrêt et une reprise.

### Les cinq gestes de la rangée du bas

Sélectionner **une piste entière**, sans pas tenu. Maintenir Shift. Les cinq commandes ont déjà un rôle dans Pulses. Le choix du générateur se prépare dans Jam. La nouvelle vue peut remplacer temporairement le message de préécoute seulement si elle n’empêche aucun geste.

| Potentiomètre | Fonction actuelle | Adaptation proposée |
|---|---|---|
| Track Length | Nombre de frappes | Densité pour J62, influence ou jeux de positions admissibles pour J61 |
| Filter | Rotation | Garder les protections. Préciser si l’on décale la source ou le résultat du lien |
| Sample Attack | Déplacement du curseur blanc | Conserver le numéro du pas et sa page |
| Repeat | À droite protéger la frappe ou le silence initial, à gauche libérer | Même geste. En confirmation, un seul contact produit une seule copie |
| Move | À gauche abandonner, à droite préparer la copie à l’arrêt | Même sortie pour les deux générateurs |

**Copie commune à l’arrêt.** Shift + Move à droite prépare. Ouvrir les variations avec le troisième pad latéral, choisir une variation vide de même longueur, refermer et resélectionner la piste si nécessaire. Shift + Move à droite arme la destination. Shift + Repeat à droite confirme. Vérifier les 64 pas et la destination à nouveau avant toute écriture. Si une copie attend déjà, afficher son origine et permettre son abandon. Jamais de remplacement silencieux.

<a id="j62"></a>

### J62 · Drum Density

**Proposition.** Dans Jam, choisir `Pulse Tools → On` ou `On Fill`, `Generator → Density` et le rôle de la piste. Commencer par Kick, Snare et Hat. Évaluer ensuite Percussion, Tom et Bass.

~~~text
SAMPLE 3       HAT      > 120
DENSITY                 62%
x.xx..x.x.xxx.xx
10 HITS          2 LOCKED
Back        Stop    Perform
~~~

Tourner Shift + Track Length, puis décaler avec Shift + Filter. À graine fixe et protections inchangées, ajouter des frappes dans un ordre stable, sans faire disparaître les précédentes. Un balayage aller-retour retrouve le point de départ. Le motif suivant illustre le geste sur un charleston, sans imposer une table rythmique.

~~~text
 25 %   x... x... x... x...
 50 %   x.x. x.x. x.x. x.x.
 75 %   x.xx x.xx x.xx x.xx
100 %   xxxx xxxx xxxx xxxx
~~~

Protéger un coup et un silence, puis balayer à nouveau. Les exceptions de sample et les verrous restent intacts. En On Fill, entendre le résultat pendant la tenue de Chance. Shift + Move à gauche abandonne. Une édition directe de la piste peut modifier l’original, elle doit fermer la préparation avec une indication claire.

<a id="j61"></a>

### J61 · Track Relationships

**Proposition.** Sélectionner la basse M1, choisir `Pulse Tools → Generator → Link`, puis choisir S1 comme source à l’encodeur. Garder la cible visible. La source fournit des positions programmées avant Chance, distinctes de la dernière décision NEI de J16.

~~~text
LINK         S1 -> M1
S1     x...x...x...x...
M1     ..x...x...x...x.
AVOID             100%
Back       Stop    Perform
~~~

- `Together` privilégie les positions occupées par la source. `Avoid` les écarte. Pour produire une frappe supplémentaire, exiger un pas modèle jouable sur la cible. Ses notes et ses samples restent les siens.
- Essayer Shift + Track Length pour l’influence. À 0 %, retrouver la piste. À 100 %, conserver les protections, signaler si elles empêchent la règle. Tester Filter comme décalage temporel de la référence. Définir les positions intermédiaires avant d’admettre un dosage continu.
- Commencer à longueur, vitesse et sens égaux. Refuser une référence incompatible avec un motif lisible. Inverser l’ordre de traitement des pistes doit donner le même résultat. Une seule liaison orientée et une seule transformation de structure par cible.
- Plus tard, étudier `After` pour le décalage, `Fill Gaps` pour les espaces, `Make Room` pour retirer les collisions et `Accent` pour les appuis. Éliminer les doublons avec Avoid ou Rotate à l’écoute.

<a id="line"></a>

## Line et Cycles · faire évoluer les hauteurs

[Cycles J14](jam-j14.fr.md) · [Line J17](jam-j17.fr.md) · [Hits Mirror J21](jam-j21.fr.md) · [Piste, tour et sortie dans A01](../screens/jam/a01-turn.png)

**Existant.** Line peut cibler une piste MIDI ou All MIDI avec des réglages communs et des positions propres à chaque piste. Sur Play+, la banque MIDI inclut les synthés internes. Sur Play RT et K66, ces usages MIDI ont besoin d’un instrument externe.

**Proposition.** N’afficher que les propriétés de la source choisie. `Melody` offre Off, Phrase, Déjà Vu, Response ou LFO Pitch. Une seule source de contour par cible. Groove agit sur la vélocité et Cycles peut ensuite fournir un écart de degré selon l’ordre retenu dans le moteur. Vérifier l’ordre réel des traitements avant de figer ces libellés.

~~~text
LINE          MIDI 1   > 120
Advance                  Hits
Melody                Deja Vu
Pitch len                   7
Groove                 Skip 5
Velocity len                5
Scale                   Track
Back         Stop     Perform
~~~

À J59a, comparer une cible active, quelques configurations indépendantes et une configuration par piste. Présenter le coût mémoire et les scénarios permis par chacune. Un concert demandant M1 en Déjà Vu, M2 en Response et M3 en LFO Pitch nécessite une indépendance de réglages encore à démontrer.

<a id="j52"></a>

### J52 · Degree Cycles

**Proposition.** Sélectionner `Jam → Cycles → MIDI 1`, choisir un tour, cliquer, modifier le degré puis confirmer. Commencer par quelques valeurs de degré intégrées aux styles actuels. Comparer à cette vue plus complète avant d’en supporter le coût.

~~~text
CYCLES    M1    TURN 3  JACK1
            DEG   VEL   GATE
  1           0     -      -
  2           0     -      -
> 3          +1   +24      -
  4          -1     -  Short
Back         Stop    Perform
~~~

À chaque retour physique au premier pas, même vide, lire le style suivant. Une piste de 15 pas se décale d’une piste de 16. `Base` rend le tour neutre, `Off` désactive les cycles. Tester les degrés aux limites de tessiture, la hauteur du Note Off et le changement de cible. J52a déplace une voix existante. Réserver toute voix supplémentaire à J52b après J42b.

<a id="j59"></a>

### J59 · Déjà Vu

**Proposition.** Dans `Line → Melody → Deja Vu`, écouter un contour de degrés. Tourner l’encodeur pour régler sa longueur dans la vue dédiée. BG propose une autre suite. HG fige ou libère ses valeurs. Un point indique la prochaine position.

~~~text
LINE M1        DEJA VU
HG FREEZE      .-^-.    LOCK
               o....
BG NEW         LENGTH     5
               SCALE  TRACK
Back        Stop    Perform
~~~

Le verrouillage laisse avancer le curseur. Un silence suspend la lecture en Hits. Un accord compte pour une attaque. Stop remet la phase à zéro. Distinguer à l’essai la conservation de la suite gelée et celle de sa position. `Melody → Off` rend la phrase de base. Les raccourcis Shift pour une suite précédente et la tessiture restent des options de deuxième intention, à confronter à Previous avant d’ajouter une mémoire de plus.

<a id="j72"></a>

### J72 · Longueurs indépendantes

**Proposition.** Depuis cette même vue Line, choisir `Lengths`. Tourner pour choisir une ligne, cliquer, régler sa longueur, cliquer à nouveau. Afficher l’origine temporelle et la position courante.

~~~text
LINE M1      LENGTHS   HITS
Pitch       ...o...       7
Velocity    .o...         5
Chance      GRID ONLY   OFF
Track                    16
Back        Stop    Perform
~~~

Commencer par sept hauteurs contre cinq accents. En Hits continu, on retrouve l’alignement après 35 attaques. Grid suit les positions de la grille, y compris les silences, avec le redémarrage actuel au premier pas. Réserver Chance à une extension Grid avant décision. `Off` enlève la boucle du seul paramètre. Vérifier le franchissement de la position 210 de Line avec une longueur comme 8 qui ne divise pas 210. Ne pas imposer de compteur commun à toutes les longueurs.

<a id="j66"></a>

### J66 · Melodic Response

**Proposition.** Choisir M2 comme cible et `Line → Melody → Response`, puis M1 comme source. Verrouiller le contexte de la cible pendant l’édition de la source.

~~~text
LINE           M1 -> M2
Source               MIDI 1
Mode               Contrary
Range                7 deg
Scale                Track
Back        Stop    Perform
~~~

M2 conserve ses temps d’attaque. `Same` emprunte les hauteurs de M1 et `Contrary` inverse le sens de ses déplacements. Commencer par une source monodique figée. Définir le premier intervalle, les trous, le passage de 15 à 16 pas et le retour en tessiture. Une source muette ou ambiguë doit avoir un comportement prévisible, à comparer avec le maintien de la note cible. `Melody → Off` supprime le lien. Bass, Canon, Harmonize et Chord restent à évaluer.

<a id="j77"></a>

### J77 · LFO Melody

**Proposition.** `Line → Melody → LFO Pitch`. Choisir les deux sources à l’encodeur, régler leur influence en degrés et la tessiture. Garder vitesse, forme et synchronisation dans l’éditeur LFO existant.

~~~text
LINE M3       LFO PITCH
LFO 1              +7 deg
LFO 2              +3 deg
Range               2 oct
Scale               Track
Back        Stop    Perform
~~~

À chaque attaque, lire les deux sources, combiner les écarts, quantifier dans la gamme de la piste et mémoriser la hauteur réellement émise. Une note tenue ne glisse pas quand les LFO bougent. Changer de source ou passer sur Off laisse partir la bonne fin de note. Vérifier la cadence dans un projet uniquement MIDI et les autres affectations de ces mêmes LFO.

<a id="slicer"></a>

## Slicer · découper et remixer une boucle

[Beat actuel](../screens/jam/beat-distinct.png) · [Shuffle actuel](../screens/jam/slicer-shuffle.png) · [Écoute avant Play](jam-j31.fr.md) · [Undo de coupe](jam-j32.fr.md)

<a id="j34"></a>

### J34 · Beat sur les boucles longues

**Proposition Play+.** Depuis Sample Start / End, ouvrir ENGINE avec Shift + HG, choisir Slice, revenir dans SLICES puis utiliser HG pour Beat. Étendre [l’aperçu J33](jam-j33.fr.md) au-delà de la limite de PCM résident, en commençant par une boucle stéréo de deux secondes.

~~~text
BREAK120       ANALYSING
   |^^..|^..|^...|^^....
   ##########------  64%
BG CANCEL       18 PEAKS
Back        Stop    Perform
~~~

Analyser par blocs hors audio, afficher l’avancement et garder Cancel ou Back disponibles. Un changement de sample invalide l’analyse. Après analyse, Sample Start passe au résultat distinct suivant, l’encodeur règle précisément la sensibilité et Shift + encodeur zoome. Audition des tranches disponibles au pad, avec une limite explicite pour les sources non résidentes. HG applique seulement un résultat exploitable après la garde actuelle. BG ou Back conserve l’original. Tester l’annulation de la coupe et la lecture simultanée avant de recommander l’analyse en concert.

<a id="j65"></a>

### J65 · Épingler des tranches dans Shuffle

**Existant.** Dans SLICES, Shift + BG ouvre PLACE. Choisir Shuffle. Toucher une frappe pour écouter la tranche proposée, HG pour REROLL, clic pour valider après relâchement des pads, Back pour abandonner. [J25](jam-j25.fr.md) préserve les multiplicités des tranches déjà affectées.

~~~text
BREAK120          SHUFFLE
HG REROLL    1 2 3 4 5 6
             *     *
BG PIN       2 PIN / 4 FREE
             TRIG 5  SRC 1
Back        Stop    Perform
~~~

**Proposition J65a.** Maintenir BG puis toucher une frappe pour épingler ou libérer sa tranche. L’appui simple garde l’écoute. Pendant PIN, afficher le numéro de tranche **d’origine** du pas touché et revenir visuellement aux affectations d’origine. Protéger toutes les occurrences de cette tranche. Recalculer le mélange des autres tranches uniquement. Comparer ce choix à l’épingle de la tranche entendue lorsque le mélange est déjà visible. Le test doit révéler lequel est compris sans explication.

Les épingles restent temporaires dans PLACE. Avec moins de deux tranches libres distinctes, indiquer l’absence d’échange. Ne rien écrire, ne pas tourner en boucle. Un changement de sample, de coupe ou de motif invalide la proposition. Dans SLICES ou CUT, Shift + Back restaure la coupe précédente. À l’accueil, Shift + Back puis Shift + Perform concernent l’affectation des pas. En J65b, envisager les groupes Kick, Snare, Hat et Other si le jeu avec les épingles ne suffit pas.

<a id="modulation"></a>

## Modulation et gestes momentanés

[Page MIDI de durée](../screens/jam/note-length-page.png) · [Matrix audio](../screens/matrix.png) · [Éditeur LFO](../screens/lfo.png) · [CC Motion](jam-j8.fr.md)

<a id="j28"></a>

### J28 · Temporary Control

**Proposition J28a.** Sélectionner une piste MIDI entière, afficher Velocity / Note Length. Essayer Shift + BG pour entrer dans TEMP, relâcher Shift, puis tenir BG et tourner l’encodeur. La commande doit être annoncée avant le geste. Mesurer l’effort par rapport à une simple ligne d’activation dans Jam.

~~~text
MIDI 1           TEMP HOLD
NOTE LENGTH      steps
Base                 4.00
Heard                0.75
BG HOLD          -3.25
Back        Stop    Perform
~~~

Le premier essai concerne un écart de durée, calculé sur la valeur effective de chaque prochaine attaque. Présenter un exemple ou une plage si les notes diffèrent. Au relâchement, à la sortie de page, à Stop ou au changement de motif, supprimer l’écart. Une correction volontaire apportée à la base pendant la tenue doit survivre. Ne jamais rallonger une note déjà terminée. Sauvegarder pendant la tenue doit garder la base.

Essayer la mémorisation du dernier dosage de session pour le rappeler d’une pression. À J28b, copier une proposition explicite vers une variation vide à l’arrêt avec le parcours de J18. Distinguer cette copie de la prise des événements passés de J69. Vélocité, filtre, réverbération, délai, transposition et sélection multiple sont des extensions à prouver séparément.

<a id="j29"></a>

### J29 · LFO vers MIDI CC

**Proposition.** Depuis une piste MIDI externe, ouvrir un contexte Matrix MIDI. Conserver la matrice des samples et les éditeurs internes de la Play+. Reprendre le principe des sources à gauche et des cases de destination. Commencer par une liaison.

~~~text
MATRIX       M1 JACK CH1
1   CC74   CC71   CC01   CC10
    +32      --     --     --
2   CC07   CC11   CC12   CC13
    BASE 64       DEPTH +32
Back         Stop     Perform
~~~

Choisir la source, tourner jusqu’à CC74, cliquer, régler la profondeur, cliquer pour finir. Shift + clic retire la liaison dans cette vue. Afficher port, canal et numéro de CC réel. Les blocs de pads de Matrix pourront reprendre ce parcours après vérification des fonctions déjà affectées.

Pour un mouvement réversible sans base connue, indiquer `SET CC74 BASE` et attendre une valeur envoyée depuis la Play. La machine ne connaît pas la position du synthé distant. Respecter les pistes qui partagent une route. Regrouper les doublons, limiter la cadence et garantir la priorité aux fins de notes. Tester reprise manuelle, changement de banque, retrait de la liaison et Stop sous pression Jack et USB. N’autoriser aucun cumul implicite entre LFO, Motion et scène sur le même CC.

<a id="j55"></a>

### J55 · Scènes A/B

**Proposition J55a.** Préparer une destination de Matrix et deux bornes. La vue ci-dessous illustre l’extension à quatre paramètres. Les CC attendent J29.

~~~text
SCENES            SAMPLE 1
             A          B
Filter      30         90
Reverb      10         65
Delay        0         40
Drive        5         35
A  o------------------  B
~~~

Dans **l’éditeur de scène**, HG choisit A et BG choisit B. Choisir la destination à l’encodeur puis éditer sa borne. Tester aussi le toucher d’un potentiomètre suivi de sa rotation, sans modifier la base par accident. Dans un mode d’écoute clairement indiqué, tourner l’encodeur pour passer entre A et B. Les bornes doivent être atteignables exactement.

Dans **Live**, essayer BG tenu et l’encodeur pour le morphing. Au relâchement, revenir à la dernière base des paramètres encore pilotés. Une correction manuelle retire le paramètre du mouvement jusqu’au réarmement. Un maintien autonome après relâchement demanderait une commande distincte. Ne pas présumer que des scènes persistantes ou un format de projet supplémentaire sont nécessaires.

<a id="live"></a>

## Live · conduire le morceau

**Hypothèse à challenger dès J67 ou J55.** Essayer une entrée `Menu → Jam → Live` avec rappel de la dernière position. Comparer le nombre de gestes, la lisibilité et la taille compilée à des commandes contextuelles dans les pages existantes. La grille conserve ses rôles habituels. Réserver les 48 pads MIDI de Perform à leurs effets.

~~~text
LIVE        PAT 1       > 120
HG ENERGY                68%
   ###########-----  S 5/8
BG MORPH   A ------o----- B

TAKE M1 READY       FILL 3/4
Back        Stop     Perform
~~~

| Geste proposé dans Live | Effet et retour attendu |
|---|---|
| HG puis encodeur | Régler Energy. Garder la position lors du passage dans Perform. Prévoir un Off explicite dans le réglage. |
| BG tenu puis encodeur | Passer entre A et B. Le relâchement retire le geste. Conserver le dernier dosage d’Energy. Comparer au mode verrouillé uniquement si l’usage le justifie. |
| Shift + HG | Geler la dernière prise complète si elle est armée et prête. Afficher `ARM FIRST` ou `WAIT` sinon. Une prise gelée ne se remplace jamais par un second appui accidentel. |
| Shift + BG | Tester Home, retour des deux macros au repère de départ choisi. Ne pas démuter une piste, réécrire un paramètre repris à la main ou effacer une prise. Montrer les valeurs de retour avant adoption. |
| Back et Perform | Sortir de la vue ou entrer dans les effets. Une tenue est libérée et un réglage autonome armé reste identifiable. Vérifier le retour en Live sans parcourir le menu. |
| Stop | Conserver le transport au centre. Finir les voix et annuler les gestes ponctuels. Tester le redémarrage avec les niveaux voulus sans émission parasite. |

**Question à résoudre en façade.** Que faire si la dernière bonne mesure s’achève pendant que le musicien tient Loop dans Perform ou compare deux Vary ? Chronométrer le retour en Live. Si la prise est remplacée avant le gel, étudier un accès contextuel au gel dans la vue en cours ou annoncer cette limite. Aucun bouton supplémentaire ne doit être considéré libre sans essai.

<a id="j67"></a>

### J67 · Energy

**Proposition.** Dans `Jam → Energy Setup`, choisir une banque, une rangée et le seuil à l’encodeur. `Free` laisse la piste indépendante. Afficher la banque dans la vue de réglage et le nombre de pistes admises dans Live.

~~~text
ENERGY          SAMPLE
S1 Kick             20%
S2 Snare            40%
S3 Closed Hat       50%
S4 Open Hat         75%
S5 Perc             85%
S6 Texture           0%
S7 Vocal           Free
S8 FX              Free
~~~

Dans Live, HG puis l’encodeur pilotent le seuil commun des pistes participantes. Entre 15 et 85 %, entendre successivement texture, kick, caisse claire, hats et percussion. Revenir à 15 % dans l’autre sens. Energy agit sur les nouvelles attaques. Les pistes continuent d’avancer, les fins de notes passent et un mute manuel gagne toujours. Vérifier séparément la phase Grid et la phase Hits d’une piste momentanément filtrée. Désarmer doit rendre le mix voulu avec ses mutes intacts. Tester le retour immédiat avant une éventuelle entrée quantifiée.

<a id="j69"></a>

### J69 · Capture rétrospective MIDI

**Proposition J69a.** Choisir et armer explicitement une piste monodique et une route dans Jam. Enregistrer les attaques, les hauteurs, les vélocités et les durées réellement émises à la sortie admise. Une seule mesure complète pour commencer. Le temps de capture doit être défini par le transport et expliqué à l’écran pour les pistes de 15 pas.

~~~text
CAPTURE       M1   JACK 1
Length              1 BAR
Source           M1 MONO
Status               WAIT
Progress            12/16
Back         Stop    Perform
~~~

| État | Action autorisée |
|---|---|
| `WAIT` | Attendre le premier début de mesure et une mesure complète. |
| `READY` | Dans Live, Shift + HG fige la dernière mesure terminée. Indiquer laquelle. |
| `FROZEN` | Garder la prise à Stop. Écouter, abandonner ou choisir une destination à l’arrêt. |
| `FULL`, `NOTE HELD` ou `OVERLAP` | Expliquer la perte ou la durée inconnue. Empêcher l’écriture tant que la prise n’est pas représentable. |

~~~text
TAKE M1       JACK 1   FROZEN
1 BAR                8 NOTES
x..xx.x..x.xx.x.
DEST            VAR 4 EMPTY
HG LISTEN    BG DISCARD
Back        Play     Perform
~~~

À l’arrêt, écouter avec HG. BG demande confirmation avant abandon. Utiliser le parcours de copie commun pour choisir une variation vide de même longueur, armer avec Shift + Move puis confirmer avec Shift + Repeat. Changer la destination désarme la confirmation. Garder Play/Stop au milieu. Ne pas inclure les relances de la capture dans le journal. Refuser toute copie partielle, collision, variation occupée ou note dont la fin manque. Après copie, rejouer sans les générateurs correspondants pour éviter de transformer deux fois le résultat.

Les prises de deux ou quatre mesures relèvent de J40 et J69b. Vérifier d’abord la prise de bout en bout avec J42b et les mesures de J24M. Une prise MIDI ne contient ni le son des effets audio ni les mouvements de CC dans ce premier périmètre.

<a id="perform"></a>

## Perform et repères visuels

[Echo J7](jam-j7.fr.md) · [CC Motion J8](jam-j8.fr.md) · [Loop J10](jam-j10.fr.md) · [Réglages Jam J11](jam-j11.fr.md) · [Écran Loop actuel](../screens/jam/perform-loop.png)

En banque MIDI avec `Perform FX → Creative`, compter les colonnes depuis la gauche et les rangées depuis le haut. Les huit rangées des colonnes 11 à 16 sont occupées. Les colonnes latérales de pistes restent distinctes. En mode Classic, rendre les fonctions Polyend.

~~~text
Colonnes     11     12    13    14    15     16
Groupe       Echo  Echo   CC    CC    Loop   Loop
Sens                                  avant  inverse
Rangée 1     1/16  Oct+   ...   ...   1      1
Rangée 4     1/4   Ping   ...   ...   1/4    1/4
Rangée 8     3/8   4te+   ...   ...   1/32   1/32
~~~

Les durées Loop sont en fractions de temps. La division Echo suit les valeurs de l’effet. Le pad de rangée 1, colonne 15, fige le dernier temps du séquenceur. Les pads plus bas raccourcissent le fragment et la colonne 16 inverse la lecture.

<a id="j39"></a>

### J39 · Sélection à la prise Loop

**Existant.** Loop filtre déjà les pistes à la restitution. Les 32 attaques du dernier temps restent partagées. Une piste dense qui ne sera jamais rejouée peut évincer une attaque choisie.

~~~text
LOOP             SELECTED
M1  ON        M5   --
M2  --        M6   --
M3  ON        M7   --
M4  --        M8   --
History             18/32
~~~

**Proposition.** Sélectionner M1 et M3, activer Keep Selection, choisir `Loop Input → Selected` puis entrer dans Perform. Laisser passer un temps complet avant de presser Loop. Seules les attaques de M1 et M3 alimentent la prise. Afficher brièvement `M1 M3 · WAIT` pendant le réarmement, puis la longueur au contact. La matrice et le compteur ci-dessus peuvent rester un diagnostic pour économiser l’écran. Relâcher le dernier pad reprend la séquence. Changer la sélection ou arrêter coupe l’effet et impose un nouvel armement. Tester avec une M2 très dense et une piste mutée.

<a id="j41"></a>

### J41 · Echo et Loop ensemble

**Proposition après J42b et J24M.** En Creative, commencer par cette seule paire. Mesurer la pression MIDI et la charge avant les autres combinaisons.

~~~text
PERFORM        M1      > 120
LOOP                     1/4
ECHO                    1/16
Voices                  6/12
Back        Stop     Perform
~~~

1. Tenir Loop en colonne 15, rangée 1, puis le pad Echo en colonne 11, rangée 1.
2. En gardant Echo, raccourcir Loop avec la rangée 4 puis passer en lecture inverse en colonne 16. Vérifier les contacts simultanés et les relâchements dans l’ordre inverse.
3. Relâcher Echo. Loop continue seul. Relâcher le dernier pad Loop et retrouver le séquenceur à sa position courante.
4. Essayer aussi Echo d’abord. Un événement de boucle peut alimenter Echo une fois. Les répétitions ne réinjectent rien dans Loop ni dans Echo. Réserver la fin de note avant d’admettre une nouvelle attaque. En cas de saturation, refuser la répétition excédentaire, la compter et garder Stop disponible.

Les douze voix illustrent la capacité actuelle des échos, sans garantir douze voix supplémentaires. Un bref bandeau double peut remplacer l’écran de diagnostic. Maintenir CC Motion exclusif tant que son cumul n’est pas qualifié.

<a id="j24"></a>

### J24 · Palettes et lisibilité des états

**Prototype.** `Menu → Jam → LED palette`, après Audio CPU dans A01. Cliquer, tourner, cliquer. [Guide des trois palettes](jam-j24.fr.md) · [Exemple Red-Green](../screens/jam/palette-red-green.png). Les noms Red-Green et Blue-Yellow désignent les couleurs difficiles à distinguer. Les couleurs de moteur et de piste restent celles du système.

~~~text
JAM            LED PALETTE
Default
> Red-Green
Blue-Yellow
Free   Locked   Rest
~~~

| Sens | Repère à réutiliser ou à tester |
|---|---|
| Frappe libre, aperçu ou déplacement | Turquoise par défaut, cyan ou vert dans les palettes alternatives. Conserver les couleurs d’origine sur les pas inchangés. |
| Frappe protégée, silence protégé | Rose vif ou sombre, variantes ambre ou rouge. Proposer le même code dans le Slicer pour les épingles. |
| Curseur et lecture | Garder le curseur blanc, la sélection et la tête de lecture discernables. Vérifier les priorités sur un pas simultanément protégé et joué. |
| Résultat gelé, tenue ou prise prête | Texte `LOCK`, `HOLD` ou `READY` associé à l’objet. Ne pas dépendre de la couleur seule. |
| Energy et mute | Distinguer une piste momentanément filtrée d’une piste mutée à la main. Tester les intensités et le texte de la cible. |

Pour chaque nouvelle fonction, essayer les trois palettes sur LED physiques en plein jour et dans la pénombre. Vérifier l’intelligibilité sans couleur et limiter les clignotements simultanés.

<a id="combinaisons"></a>

## Lecture, superpositions et arbitrages

### Comment prévoir le résultat

Le schéma décrit ce que le musicien manipule. L’ordre précis des appels du firmware se vérifie dans les hooks. En particulier, préserver les décisions Chance, la position du pas physique, les phases par attaque, les cycles et les fins de notes.

~~~text
Motif et protections
  > Positions proposées par Pulses ou une carte de déplacement
  > Conditions Fill, NEI et Chance
  > Paramètres de la frappe, avec la proposition Randomize
  > Cycles et contour Line selon les règles de lecture existantes
  > Articulation temporaire et admission des nouvelles attaques
  > Sorties, effets et suivi de la hauteur réellement émise
  > Prise MIDI explicite sur une route admissible

En parallèle, Matrix et les scènes agissent sur les destinations
autorisées. Une commande manuelle reprend sa destination.
~~~

**Trois questions à rendre lisibles.** Quelle piste est modifiée ? Qu’est-ce qui va continuer si je quitte l’écran ? Que vais-je retrouver après Save ou après le relâchement ?

| Combinaison à éprouver | Décision proposée | Contrôle déterminant |
|---|---|---|
| Vary + Previous | Même aperçu | A → B → A à réglages identiques |
| Vary + Evolve | Même calcul, deux modes | Gel à la frontière sans nouvelle édition |
| Vary + Degree Cycles | Superposition en lecture | Save conserve les hauteurs de Vary seules |
| Déjà Vu + longueurs indépendantes | Vue commune | 7 × 5 en Hits, silences et phase au bouclage |
| Déjà Vu + Groove | Hauteur et vélocité distinctes | Un accord compte pour une frappe |
| Density + Auto Fill | Conditionnel | Garder l’exception de préécoute manuelle de B01 avant tout changement |
| Density + Link sur la même piste | Un générateur structurel au départ | Demander la sortie du premier aperçu avant l’autre |
| Link rythmique + Response mélodique | Envisageable si les deux sources sont stables | Conserver les rôles source et cible, sans retour circulaire |
| Déjà Vu + LFO Pitch sur une piste | Choix exclusif dans Melody | La source affichée explique chaque hauteur |
| Energy + scènes | Destinations distinctes | Tenir le morphing sans bouger Energy |
| Energy + mute manuel | Le mute gagne | Revenir en arrière sans réveiller une piste mutée |
| LFO CC + Morph sur le même CC | Refuser le deuxième propriétaire au premier essai | Nommer le port, le canal et le CC déjà pris |
| Temporary + scène sur le même paramètre | Une seule correction au départ | La reprise manuelle survit au relâchement et à Home |
| Loop + Echo | Après mesure et validation J41 | Les deux ordres de relâchement et Stop sous charge |
| Evolve + capture | Après preuve d’autonomie et de prise complète | Mesure fidèle malgré le changement de page |
| Shuffle + changement de coupe ou de sample | Invalider et prévenir | Aucun clic ne valide l’ancienne proposition |
| Pulses + Swap ou Scatter sur la même cible | Refuser la superposition | La carte en cours et les pas protégés restent intacts |
| Capture + copie Pulses déjà armée | Un propriétaire de copie | Préserver le contenu attendu et afficher qui occupe la destination |

**Quatre retours différents.** Ramener Amount à 0 % enlève l’aperçu. Freeze garde la proposition et la phase continue. Relâcher une tenue retire son écart. Home rétablit les macros désignées, sans effacer une prise figée ni annuler l’édition de projet. Le musicien doit pouvoir reconnaître ces quatre effets avant d’appuyer.

<a id="concerts"></a>

## Trois concerts à rejouer

Ces parcours sont des tests de conception. Les étapes non livrées restent à simuler séparément. Consigner ce qui fonctionne déjà, ce qui demande une modification et ce qui nécessite une décision musicale.

### A · Techno progressive

Préparer S1 kick, S2 caisse claire conditionnée, S3 hats en Density, S4 percussions, M1 basse avec Vary et Degree Cycles, M2 contour Déjà Vu 7 contre 5 accents et M3 texture LFO. Définir les seuils Energy et les deux bornes de scène. Si Line ne gère qu’une cible, commencer avec M2 seule et conserver M3 comme piste programmée. Si Run hors page manque, inscrire d’abord une proposition de basse dans une copie du motif.

| Moment indicatif | Geste | Ce qu’on doit pouvoir vérifier |
|---|---|---|
| Introduction | Live, HG, Energy à 15 % | Texture seule parmi les pistes pilotées |
| Mesure 5 | Monter à 35 % | Le kick rejoint le temps courant |
| Mesure 9 | Monter à 55 % | Basse et caisse claire entrent sans repartir du premier pas |
| Mesure 17 | Grille, S3, Shift + Track Length | Les hats se densifient sans déplacer les protections |
| Mesure 25 | Retour Live, maintenir BG, tourner puis relâcher | La scène s’ouvre et revient, Energy reste à 55 % |
| Mesure 29 | M1, Note Length, tenir TEMP puis relâcher | La basse se raccourcit et reprend ses durées |
| Mesure 32 | Sur la grille, Shift + toucher Chance | Relance même en cas de superposition avec le quatrième tour |
| Mesure 33 | Live, HG, 100 % | Les pistes participantes rejoignent le mix, mutes conservés |
| Mesure 48 | Home | Retour au repère de départ sans écriture de séquence |

Chronométrer les allers-retours entre grille, durée et Live. En cas de navigation excessive, comparer un accès contextuel à Live au maintien des commandes dans leur écran d’origine, sans prendre les touches de transport.

### B · Jungle et remix de breaks

1. Sur Play+, charger une boucle, passer en Slice et lancer Beat. Essayer Cancel pendant l’analyse puis relancer.
2. Comparer les découpages, corriger une coupe, essayer l’annulation locale et placer les tranches sur les frappes.
3. Ouvrir Shuffle. Écouter, épingler une grosse caisse répétée, demander trois tirages puis abandonner le dernier. Vérifier les pas d’origine.
4. Recommencer, valider au clic, quitter puis essayer Undo et Redo à l’accueil. Les mêmes tranches doivent revenir.
5. Sur une autre piste, densifier les hats. Activer Auto Fill sur des frappes conditionnées de la batterie. Vérifier l’exception manuelle de la piste en préécoute.
6. Si une basse MIDI est présente, essayer Loop puis Echo sur cette basse seulement. Les effets MIDI de J41 ne traitent pas le break audio.

### C · Ambient génératif et capture

1. Préparer M1 en Déjà Vu avec cinq hauteurs contre sept accents. Mesurer si les silences conservent la phase en Hits.
2. Tester M2 en réponse contraire de M1, puis M3 en LFO Pitch. Les combiner seulement si les réglages indépendants sont disponibles. Comparer source figée et évolution réellement entendue.
3. Animer un CC connu d’un instrument externe et préparer deux bornes de scène sur une autre destination. Reprendre un paramètre à la main en cours de mouvement.
4. Armer une sortie monodique avant le passage intéressant. Attendre une mesure complète. Geler depuis Live et vérifier l’identité de la mesure. Tester aussi le cas où une note reste tenue à la frontière.
5. Arrêter, écouter et copier sur une variation vide. Désactiver les générateurs concernés, comparer la prise au résultat entendu, annuler puis rétablir. Refaire une prise pour une autre piste, sans supposer de capture multipiste.

<a id="revue"></a>

## Dossier pour la revue Fable high et l’intégration par tranche

### Questions à arbitrer en premier

1. **Contact disponible.** PREV, NEW, TEMP, PIN et Home survivent-ils à Shift, au double appui, aux touches déjà tenues et au changement de page ? Comparer les séquences physiques, y compris les relâchements dans les deux ordres. En cas de collision, proposer une alternative sans détourner Stop ou les 48 pads MIDI.
2. **Autonomie.** Peut-on quitter Randomize pendant Run sans perdre la proposition ni monopoliser les ressources de Thin ? Comment voir et arrêter le générateur depuis une autre page ? Quelle version livrer si le coût est excessif ?
3. **Lisibilité du geste.** Une épingle s’applique-t-elle à la tranche d’origine ou à celle que l’on vient d’entendre ? Un seuil Energy doit-il prendre effet au pas suivant ou au prochain temps ? Que rappelle Home au premier usage ?
4. **Indépendance des pistes.** Quel est le plus petit nombre de configurations Line simultanées qui rend les scénarios A et C convaincants ? Comparer une cible, un petit nombre de configurations et huit pistes indépendantes.
5. **Mémoire du jeu.** Peut-on geler la mesure voulue sans quitter Perform trop tard ? Quelles données peuvent être représentées dans une variation ? Comment signaler une prise incomplète sans endommager la destination ?
6. **Valeur de Live.** Rejouer les trois concerts avec et sans cette vue. Compter les changements de page, les gestes à deux mains et les occasions de perdre une note ou un tirage. Supprimer une commande ou une page si sa valeur ne justifie pas son coût.

### Où intervenir et avec quels contrôles

| Tranches | Points de lecture dans le dépôt | Essais de départ à compléter |
|---|---|---|
| J24, J57 | [Jam](../cfw/src/jam.c), [couleurs](../cfw/src/colors.c), [commandes](../cfw/src/hooks.c) | [Fill en lecture](../cfw/tests/vdev_fill_live.py), [Pulses](../cfw/tests/vdev_pulses.py), banc J57a de la branche B01 |
| J58, J79, J60 | [Randomize](../cfw/src/rnd.c), [cartes Thin](../cfw/src/thin.c) | [Randomize](../cfw/tests/vdev_rnd.py), [boucles](../cfw/tests/vdev_random_loop.py), tests de façade, de cartes et de distribution de la branche J58a |
| J52, J59, J72, J66, J77 | [Jam](../cfw/src/jam.c), [accords](../cfw/src/jam_chord.c), [modulation](../cfw/src/mod.c) | [Cycles](../cfw/tests/vdev_cycles.py), [Groove](../cfw/tests/vdev_grooves.py), [chevauchements](../cfw/tests/vdev_midi_overlap.py) |
| J62, J61 | [Pulses](../cfw/src/jam.c), [sélection des sources](../cfw/src/thin.c) | [Protections et copies](../cfw/tests/vdev_pulses.py), sources à 15 et 16 pas, ordre des pistes inversé |
| J34, J65 | [Beat](../cfw/src/beat.c), [Slicer](../cfw/src/slicer.c) | [Shuffle](../cfw/tests/test_j25_shuffle.py), [parcours de découpage](../cfw/tests/vdev_slicer.py), préécoute, clic, abandon et vraie séquence Undo/Redo |
| J28, J55, J67 | [Pages](../cfw/src/pages.c), [hooks](../cfw/src/hooks.c), [Matrix](../cfw/src/lfoui.c), [Jam](../cfw/src/jam.c) | [Durée](../cfw/tests/vdev_length.py), [contexte](../cfw/tests/vdev_jam_context.py), reprise manuelle et changement de page pendant une tenue |
| J29, J39, J41, J69 | [Loop](../cfw/src/jam_loop.c), [Perform](../cfw/src/perf.c), [effets MIDI](../cfw/src/midifx.c), [CC](../cfw/src/ccpreset.c) | [Boucle](../cfw/tests/vdev_loop.py), [Motion](../cfw/tests/vdev_motion.py), [Echo](../cfw/tests/vdev_scene_echo.py), [Stop](../cfw/tests/vdev_midi_stop.py) |

### Sortie attendue de chaque revue

- Pour chacun des 21 lots, conserver une décision motivée, le geste exact, les états, l’effet sur le son, la façon de revenir, les collisions, le propriétaire du code, la tranche d’introduction et l’essai qui permet de trancher. Marquer chaque proposition **retenue**, **modifiée**, **reportée** ou **écartée**. Garder les identifiants des lots absorbés.
- Modifier le lot actif quand il rencontre déjà le problème. Pour un lot futur, inscrire la décision dans sa première tranche consommatrice, avec les dépendances et un critère d’acceptation. Éviter les champs de projet, les réservations de mémoire et les abstractions sans usage immédiat.
- Vérifier le [budget historique de la roadmap](jam-roadmap.fr.md#vérification-de-la-ram-avant-chaque-tranche) sur les dernières images. Le modèle A01 partait de 44 octets de marge dans Jam. Relever le coût réel par région, la RAM permanente et temporaire, la pile, les pics audio et le débit par sortie avant d’accepter le cumul. Distinguer Play+, Play RT et Play K66.
- Rejouer les gestes de pression, maintien et relâchement, les erreurs, les changements de page, les anciens sets, la sauvegarde, le redémarrage, Stop et la reprise. Distinguer code relu, émulation, essai sur carte et jugement musical. Les contrôles J24M et J42b restent déterminants pour les tranches qui chargent les sorties.
- Synchroniser les feuilles de route française et anglaise, le suivi, l’intégration et les spécifications concernées. Réserver les guides de jeu et les captures de fonction disponible aux comportements observés. Soumettre ensuite les changements consolidés à une deuxième lecture de Fable high, avec les objections non résolues et les preuves.
