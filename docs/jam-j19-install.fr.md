# J19 · Préparer la Play+ et le retour à la version officielle

[English](https://github.com/Malakof/freeplay/blob/main/docs/jam-j19-install.en.md) · [Polyend Play+](https://polyend.com/downloads/play-plus-downloads/) · [Manuel 1.3, sections 11.3 et 11.4](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf)

**Image expérimentale réservée à la Play+.** Elle utilise la base officielle 1.3.0. Les contrôles hors ligne et le démarrage virtuel ne testent ni le chargeur matériel, ni les temps audio sur la carte, ni le rétablissement par Reset. Une machine inutilisable et une perte de données restent possibles. L’installateur FreePlay amont produit une autre version.

Ce kit local se prépare sur ordinateur à partir de tes propres fichiers. Le dépôt public contient les [instructions de construction et les résultats](https://github.com/Malakof/freeplay/blob/main/docs/jam-j19.fr.md). Vérifie aussi les [limites CPU](https://github.com/Malakof/freeplay/blob/main/docs/jam-j19.fr.md#cpu). L’archive contient deux images pour deux usages séparés. **Ne la décompresse jamais directement sur la carte.**

Image de test Play+ J19 · SHA-256 `63a9a0e1d68320b3488eb12a612572053cb7fb921e184b5e15bf7f0db9ed5f94`

## Avant tout essai

1. Vérifie le modèle sur l’appareil, la version installée et la présence de ton firmware de retour. Si ta version actuelle diffère, conserve aussi son fichier officiel. Le retour fourni ici restaure la base 1.3.0.
2. Enregistre le morceau, sauvegarde toute la microSD sur ordinateur, puis travaille sur une copie de la carte avec un projet de test. Garde les originaux séparés.
3. Depuis le dossier local PlayPlus-J19, exécute `shasum -a 256 -c SHA256SUMS`. En cas d’écart, arrête. L’image de test se trouve dans `Installation/Firmware/PlayPlus_FreePlay.ppf`. Celle de secours est dans `Retour/Firmware/PlayPlus_v1.3.0.ppf`.
4. Prépare le retour avant l’essai. Le manuel indique qu’un Reset choisit un fichier au hasard. Pour rendre ce choix prévisible, réserve une carte de secours dont le dossier `/Firmware` contient uniquement le fichier officiel. Ne presse jamais Reset avec l’image expérimentale sur la carte.

## Installation volontaire

Sur la carte d’essai, commence avec un dossier **Firmware** vide à la racine. Copie uniquement le fichier de test sans le renommer. Vérifie la copie avec SHA-256, puis éjecte proprement. Insère la carte, utilise une alimentation stable et ouvre **Menu → Settings → Firmware → Update Firmware**. Vérifie le nom avant de confirmer. Laisse la machine redémarrer sans retirer la carte ni couper l’alimentation.

Vérifie **Menu → Jam → Pulse Tools**. La ligne de version peut tronquer la fin de `1.3.0-FreePlay1.0.2-J19`. Identifie le fichier par son SHA-256. À faible volume, commence par un projet vide, puis essaie Stop pendant une note, un passage Grid/Hits et l’annulation de Pulses. Teste ensuite la sauvegarde et le rechargement sur la copie. Si le son décroche, si une note reste tenue ou si le menu manque, arrête les essais.

**Contrôle MIDI.** Interromps un pas long avec ARP, puis joue une octave plus bas sur le même canal. Écoute la répétition à +12, puis essaie ARP sur deux octaves sans écho. Une nouvelle attaque à la hauteur initiale annule la protection. En cas de doute, change de canal ou attends la fin du pas initial. [Détails et limites](https://github.com/Malakof/freeplay/blob/main/docs/jam-j19.fr.md#midi).

**Pendant la lecture.** Avec deux accords qui se chevauchent sur la même piste, Step ARP « Up 2 Oct » peut encore écourter la note aiguë. Raccourcis le premier accord ou sépare les canaux. [Suivi du défaut](https://github.com/Malakof/freeplay/issues/2).

## Retour

Si les menus fonctionnent, utilise Update Firmware avec le fichier officiel. Si la Play+ ne démarre plus, prépare la carte de secours avec le seul fichier officiel, insère-la et suis la section 11.4 du manuel. Le bouton Reset est encastré près du port USB. Ne coupe pas l’alimentation pendant la réinstallation. Si la récupération échoue, contacte Polyend. Le retour du firmware ne restaure pas les projets modifiés.
