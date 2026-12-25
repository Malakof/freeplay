# J18 · Préparer la Play+ et le retour à la version officielle

[English](jam-j18-install.en.md) · [Polyend Play+](https://polyend.com/downloads/play-plus-downloads/) · [Manuel 1.3, sections 11.3 et 11.4](https://polyend-website.fra1.digitaloceanspaces.com/wp-content/uploads/2023/11/14185311/Polyend-Play-Manual-1v3.0.pdf)

**Image expérimentale réservée à la Play+.** Elle utilise la base officielle 1.3.0. Les contrôles hors ligne et le démarrage virtuel ne testent ni le chargeur matériel, ni les temps audio sur la carte, ni le rétablissement par Reset. Une machine inutilisable et une perte de données restent possibles. L’installateur FreePlay amont produit une autre version.

## Avant tout essai

1. Vérifie le modèle sur l’appareil, la version installée et la présence de ton firmware de retour. Si ta version actuelle diffère, conserve aussi son fichier officiel. Le retour fourni ici restaure la base 1.3.0.
2. Enregistre le morceau, sauvegarde toute la microSD sur ordinateur, puis travaille sur une copie de la carte avec un projet de test. Garde les originaux séparés.
3. Depuis le dossier local PlayPlus-J18, exécute `shasum -a 256 -c SHA256SUMS`. En cas d’écart, arrête. L’image de test se trouve dans `Installation/Firmware/PlayPlus_FreePlay.ppf`. Celle de secours est dans `Retour/Firmware/PlayPlus_v1.3.0.ppf`.
4. Prépare le retour avant l’essai. Le manuel indique qu’un Reset choisit un fichier au hasard. Pour rendre ce choix prévisible, réserve une carte de secours dont le dossier `/Firmware` contient uniquement le fichier officiel. Ne presse jamais Reset avec l’image expérimentale sur la carte.

## Installation volontaire

Sur la carte d’essai, copie le fichier de test sans le renommer dans **Firmware** à la racine. Vérifie la copie avec SHA-256, puis éjecte proprement. Insère la carte, utilise une alimentation stable et ouvre **Menu → Settings → Firmware → Update Firmware**. Vérifie le nom avant de confirmer. Laisse la machine redémarrer sans retirer la carte ni couper l’alimentation.

Vérifie **Menu → Jam → Pulse Tools**. Le numéro de version FreePlay seul ne distingue pas ce lot. À faible volume, commence par un projet vide, puis essaie Stop pendant une note, un passage Grid/Hits et l’annulation de Pulses. Teste ensuite la sauvegarde et le rechargement sur la copie. Si le son décroche, si une note reste tenue ou si le menu manque, arrête les essais.

## Retour

Si les menus fonctionnent, utilise Update Firmware avec le fichier officiel. Si la Play+ ne démarre plus, prépare la carte de secours avec le seul fichier officiel, insère-la et suis la section 11.4 du manuel. Le bouton Reset est encastré près du port USB. Ne coupe pas l’alimentation pendant la réinstallation. Si la récupération échoue, contacte Polyend. Le retour du firmware ne restaure pas les projets modifiés.
