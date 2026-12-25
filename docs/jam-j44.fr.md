# J44a · Ouvrir un ancien projet ou un set d’usine

[English](jam-j44.en.md) · [Guide](../README.fr.md) · [Step ARP et Slicer](jam-j42.fr.md) · [Suivi](jam-campagne.fr.md)

**Prototype pour Play+ 1.3.0 et Play 1.6.0 (RT et K66).** Le libellé de version contient **J44**, mais la largeur de l’écran masque le suffixe dans **Settings → Firmware**. Vérifie l’empreinte du kit sur ordinateur. Ce candidat inclut les changements de J42a. La [bêta publique J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) reste inchangée.

[![Play+ virtuelle · Réglages non enregistrés après ouverture d’un fichier non reconnu](https://cdn.jsdelivr.net/gh/Malakof/freeplay@003c82833e021fd79a99c634f5fa9edcda63a071/screens/jam/j44-settings-unsaved.png)](../screens/jam/j44-settings-unsaved.png)

## Changer de projet

1. Sauvegarde la carte complète et travaille sur une copie. Arrête la lecture et relâche les pads. **Undo ne permet pas de revenir au projet précédent.**
2. Dans **File → Open Project**, ouvre un ancien projet ou un set d’usine. Jam charge les réglages reconnus et complète les champs absents par leurs valeurs par défaut. Sans fichier de réglages Jam, le projet démarre sans modulation ni effet MIDI ajouté par Jam.
3. Vérifie les pistes et les samples avant de jouer. Pour conserver une variante, choisis **File → Save Project As** et donne-lui un nom inédit. Cette commande conserve les réglages en cours pendant la copie.

| Ce qui change | À l’ouverture d’un autre projet |
|---|---|
| Réglages du projet | Les liaisons LFO, les coupes, Fixed Sample et TRG viennent du projet ouvert si ces réglages sont présents et reconnus. |
| Jeu en direct | ARP Latch, Cycles, Line et Pulse Tools repassent sur Off. Le Fill et la boucle MIDI en cours prennent fin. Les pas déjà écrits restent dans leur projet. |
| Préférences de session | La palette des LED, Random Steps, Gate Pattern et Vel Pattern restent disponibles pendant la session. Vérifie aussi les valeurs de Groove et Phrase avant de réactiver Line. |

## Si « Settings unsaved » apparaît

**[Protection complémentaire dans A01](jam-a01.fr.md).** Ce message peut aussi signaler un fichier existant que Jam n’a pas pu ouvrir, une création refusée ou un écart entre le projet et la copie de travail au redémarrage. Un fichier vide est protégé comme tout fichier incomplet. Pour garder la copie de travail, choisis un nom réellement nouveau. Changer les majuscules ne suffit pas. Pour revenir aux réglages enregistrés, rouvre le projet d’origine.

Dans J44a, ce message indique que Jam a ouvert le fichier de réglages du projet sans pouvoir le valider. Il peut être incomplet, contenir une valeur invalide ou appartenir à un format inconnu. J44a évite de réécrire ce fichier, même après une modification. **Les nouveaux réglages ne sont donc pas enregistrés sous ce nom.**

- Arrête la lecture et garde le projet ouvert. Utilise **Save Project As** avec un nom court encore inutilisé. Vérifie les réglages que tu veux conserver. La copie reprend les valeurs en mémoire. Elle ne répare pas le fichier refusé.
- Laisse la sauvegarde se terminer à l’arrêt, puis rouvre la copie pour vérifier les réglages. Si le message revient, conserve les originaux et vérifie la carte sur ordinateur.
- Au démarrage, une copie de travail valide de même nom peut être reprise depuis `/workspace/cfwMod`. Cette copie peut être remplacée. Un redémarrage ne garantit aucune récupération.

## Limites de compatibilité

Une ouverture peut créer un fichier de réglages Jam à côté des dossiers de projets ou mettre à jour un ancien fichier reconnu, même sans édition. Conserve une copie de la carte d’origine.

Le nom détermine le fichier `/Projects/cfwMod.<nom>`. Deux projets homonymes peuvent partager leurs réglages. Seuls les 31 premiers octets du nom servent au chemin et les séparateurs sont remplacés par des traits de soulignement. La protection initiale de J44a concerne les fichiers que Jam a ouverts et refusés. Elle ne couvre pas toutes les erreurs de carte ni une extension inconnue après une partie reconnue.

La compatibilité vérifiée va **des anciens formats vers Jam**. J19 et les versions antérieures peuvent ignorer des réglages récents ou écraser un format futur. Pour revenir en arrière, utilise la sauvegarde effectuée avant l’essai sur une carte séparée.

Le [test ARM en mémoire](../cfw/tests/test_j44_sets.py) a réussi sur les trois profils pour 11 formats de réglages de projet et 10 formats de reprise. L’ancien format à deux LFO est lu depuis le projet uniquement. Le [banc des projets d’usine](../cfw/tests/vdev_factory_projects.py) a ouvert 27 démos sur Play+ et les 18 démos communes sur chacune des deux Play virtuelles. Les dossiers de projets, motifs, variantes et samples vérifiés sont intacts. Le firmware a actualisé certaines copies de travail de `settings`. [Résultats et limites](jam-campagne.fr.md#j44a). Ces essais ne mesurent ni le rendu sonore ni le fonctionnement sur machine.
