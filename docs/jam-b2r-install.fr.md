# Play+ · Kit local de développement B2R

**Ne pas installer sur la machine.** La qualification sur carte reste ouverte. Aucune validation matérielle ou musicale n’a été réalisée. Garde le dossier et le ZIP sur ton ordinateur. Ne copie aucun fichier sur microSD et ne lance ni mise à jour ni Reset, même si le rapport de compilation décrit ces opérations.

Ce kit privé cible uniquement la **Polyend Play+ 1.3.0**. Il ne convient à aucune des deux Play d’origine. La version expérimentale `1.3.0-FreePlay1.0.2-B2R` est distincte de la [bêta publique J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1). La deuxième ligne de Settings → Firmware affiche FreePlay Jam B2R et la base 1.3.0. Cette version couvre les réglages Jam, les fins de notes et la protection des projets. Identifie chaque fichier par son empreinte.

**Vérifie le nom et les deux empreintes.** Le prototype B2R r1 corrige le filtre d’un pas verrouillé après une répétition de la note précédente. B2L p3 reste un témoin défectueux. Une note ordinaire peut encore hériter du changement de filtre. Les styles par degré de Cycles et les épingles du Slicer ne sont pas inclus.

**Reproduction limitée à la Play+.** Les images Play RT et K66 sont absentes de cette archive. Elle ne permet pas de reproduire leurs essais. Le fichier `REVISION` indique le commit de départ, l’arbre local non commité et les empreintes des deux correctifs source conservés séparément. `Installation` est le nom du dossier de travail. Ne pas l’installer.

## Vérifier les deux images sur ordinateur

Depuis le dossier local `PlayPlus-B2R`, exécute la commande suivante sur macOS.

```sh
shasum -a 256 -c SHA256SUMS
```

Les deux lignes doivent afficher `OK`. Pour comparer directement les empreintes, ouvre `SHA256SUMS` et vérifie les deux entrées ci-dessous. Arrête la vérification si un fichier manque ou si une empreinte diffère.

| Usage | Chemin dans le kit | SHA-256 |
|---|---|---|
| Développement B2R | `Installation/Firmware/PlayPlus_FreePlay.ppf` | `42fb88abab77883e6baeeace11ecbce26575643c9d63764ef6d61882ba469fad` |
| Retour officiel 1.3.0 | `Retour/Firmware/PlayPlus_v1.3.0.ppf` | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |

Conserve les images dans leurs dossiers séparés. Le fichier officiel correspond à la base 1.3.0. Il ne contient ni tes projets ni une sauvegarde de la version déjà installée. Garde aussi le firmware officiel de ta version actuelle si elle diffère. Ne publie ni les PPF ni l’archive.

`REVISION` indique la révision des sources. `PlayPlus_FreePlay.md` décrit les modifications de l’image et les contrôles de compilation. Le dossier `Licences` contient les attributions. La version anglaise de cette notice se trouve dans `READ-FIRST.md`.

## Ce qu’il reste à vérifier

**Auto Fill** est désactivé à l’ouverture d’un projet. En émulation, choisis une piste de référence dans Jam sur la première variation à vitesse 1/1, à l’arrêt. Place des conditions Fill held et No Fill sur deux pas différents. Écoute séparément les tours 3, 4 et 5. Maintiens Shift et touche Chance pour ajouter le Fill manuel. Change de référence en lecture puis vérifie la reprise après un arrêt franc. Une piste en variation ou vitesse différente peut laisser uniquement le Fill manuel. Remets Auto Fill sur Off pour annuler.

Les repères suivants servent à examiner la version en émulation. Utilise des copies de projets et une carte virtuelle neuve pour chaque image et chaque suite.

- [On Fill](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j20.fr.md) et [Hits Mirror](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j21.fr.md) utilisent **Shift + toucher de Chance**. Vérifie la reprise au pas suivant, la phase et la fin des notes longues. **Shift + Move à gauche** annule la préparation Pulses.
- [Follow et Fill Follow](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j22.fr.md) reprennent le dernier pas jouable non protégé. Vérifie qu’un contact de Repeat confirme une seule copie sur une variation vide et que **Shift + Back** l’annule.
- [LFO](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j23.fr.md) propose **POL → Bi / Uni**. Compare les deux signes de profondeur et contrôle le rappel du projet. Les [palettes Jam](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-j24.fr.md) restent temporaires. La lisibilité sur les LED physiques reste à évaluer.
- [Audio CPU](https://github.com/Malakof/freeplay/blob/4a1a2cbc854efbc7bc4f92797d680ec8c3ebc56a/docs/jam-audio-cpu.fr.md) distingue moyenne, pic, dépassements et répétitions d’écho refusées. **Off** désactive la mesure. L’émulation ne mesure ni les délais audio réels ni la saturation des sorties Jack et USB.
- [Shuffle](https://github.com/Malakof/freeplay/blob/fc8719caa8d77ac02f63a3e3d826623a8cc99e97/docs/jam-j25.fr.md) redistribue les tranches sans déplacer les frappes. Sur une boucle courte, essaie la préécoute avant Play. **Shift + Back** dans le Slicer annule la dernière coupe. Depuis l’accueil, le même geste annule le placement ou le mélange.
- [Fixed Sample](https://github.com/Malakof/freeplay/blob/fc8719caa8d77ac02f63a3e3d826623a8cc99e97/docs/jam-j26.fr.md) affiche les pas concernés avant confirmation. Vérifie une exception, puis ajoute un pas vide et contrôle le son enregistré. Avec [LFO TRG](https://github.com/Malakof/freeplay/blob/fc8719caa8d77ac02f63a3e3d826623a8cc99e97/docs/jam-j27.fr.md), vérifie que le kick relance son filtre sans décaler la basse. Mesure la charge avant toute conclusion sur la marge audio.

Le scénario précis de [Step ARP nº 2](https://github.com/Malakof/freeplay/issues/2) passe sur les trois profils en émulation. Vérifie le pas Up 2 Oct après un accord long sur la même piste. Avec deux pistes sur le même canal, le relâchement indépendant reste prioritaire. Essaie les refus de Shuffle et de l’annulation de coupe avec un pas tenu. Le démarrage physique, la récupération, la sauvegarde, le débit MIDI et l’écoute restent à qualifier. Les empreintes identifient les fichiers sans garantir une installation sûre.

Avec B2R, ouvre une copie d’un set d’usine après avoir activé Line, Cycles et Pulse Tools dans un autre projet. Vérifie le retour au motif d’origine. Un fichier de réglages ouvert mais non reconnu doit rester intact, même après une modification. Si **Settings unsaved** apparaît, enregistre sous un nom neuf et vérifie la copie après réouverture. Garde les originaux séparés. Les anciens firmwares peuvent écraser des réglages qu’ils ne reconnaissent pas.

Sur une copie de travail, vérifier aussi les points suivants lors d’une future séance autorisée.

- Comparer un accord long puis un renversement sur la même piste avec deux pistes et un pad sur le même canal. Vérifier les fins en sortie Jack, USB et synthé. Relever le modèle du récepteur et son comportement sur les notes de même hauteur.
- Modifier Cycle 2 puis Phrase pendant la lecture. Vérifier la lisibilité et la sortie indiquée. Revenir avec Back, puis contrôler le relâchement des pads et Stop.
- Créer un projet vierge alors qu’une copie nommée Project existe. Vérifier les réglages neutres, les deux originaux et la réouverture sous un autre nom après redémarrage. Ne simuler des erreurs d’écriture que sur le banc virtuel.

Limiter les essais à des copies. Conserver les mesures de pile, charge et débit séparément de l’avis d’écoute.

## Vary, Cycles et Auto Fill

- Sur le banc, sélectionne une piste avec plusieurs hauteurs. Compare le dernier type de Randomize à 0 % puis 100 %. Garde une copie du set. À zéro, même un Save sans écriture peut supprimer le Redo d’une édition précédente.
- Après avoir mémorisé le motif par Save à l’accueil, contrôle **Session saved**. Après Vary, quitte la page, touche Note sans tourner puis Back et Shift + Save. Vérifie **Session recalled** et compare les 16 rangées. Un simple **Randomization reset** laisse en place les notes inscrites.
- Vérifie la durée et la fin de chaque note au passage du premier pas répété, y compris au clavier avec Live Rec. Sur 15 et 16 pas, le quatrième tour de chaque piste peut diverger du quatrième tour de la référence Fill. Réessaie les arrêts brefs et le transport externe.

**Vérifications propres à B2R, en émulation.** Tiens une note sur MIDI 1. Au troisième pas, avec Chance Always, choisis Rnd Note puis active P-Lock. Le filtre doit être envoyé une seule fois sans rejouer la note. Avec Play Step le résultat doit rester identique. Pour faire un nouvel essai, retire le verrou et vérifie que la note repart. Après avoir fermé Randomize avec Back, touche Note sans tourner puis Back pour quitter le contexte de Vary avant de mémoriser le motif. Contrôle le message Session saved. Un nouveau pas en Live Rec peut effacer la proposition.

**Contrôle du filtre en émulation.** Sur MIDI 1, prépare une note avec Rnd Repeat suivie d’un P-Lock à 45 sur CC 74 avec Always et Play Step. Isole cette piste et ramène Filter CC de Randomize à 0 %. Sur le récepteur virtuel, le deuxième pas doit envoyer une seule valeur de 45 sans attaque. Une modulation volontaire de la coupure reste possible. Tant que les pistes ordinaires et les prises physiques restent à qualifier, évite Rnd Repeat pour une valeur de filtre précise.
