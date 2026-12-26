# FreePlay Jam · B01 · Auto Fill

[English](jam-b01.en.md) · [Guide](../README.fr.md) · [Captures](screenshots.fr.md) · [Feuille de route](jam-roadmap.fr.md) · [Suivi](jam-campagne.fr.md#j57a)

**Prototype J57a testé en émulation** sur Play+ 1.3.0 et Play 1.6.0 (RT et K66). Vérifie la mention **FreePlay Jam B01** dans **Settings → Firmware**. Les essais sur machine et l’écoute restent à faire. La [bêta publique J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) et [A01](jam-a01.fr.md) conservent le Fill manuel.

## Une relance tous les quatre tours

Sur une copie de projet, pars de pistes de 16 pas en lecture avant, à vitesse **1/1**, sur la première variation. Laisse **Pulse Tools** et **Live Rec** désactivés.

1. Place une grosse caisse au pas 1 de **Sample 1**. Sur **Sample 2**, place deux coups de caisse claire aux pas 13 et 16. Laisse leur probabilité à 100 %.
2. Maintiens le pas 13, appuie sur **Shift** et tourne **Chance** jusqu’à **No Fill**. Relâche tout. Répète le geste au pas 16 pour choisir **Fill held**.
3. À l’arrêt, ouvre **Menu → Jam → Auto Fill**, tout en bas du menu. Choisis **Sample 1**. Reviens à la grille avec **Back** et lance la lecture depuis le premier pas.
4. Écoute huit tours. La caisse claire doit jouer au pas 13 pendant trois tours, puis au pas 16 au quatrième. La séquence recommence et la relance revient au huitième tour. La grosse caisse reste en place.

**Sample 1** donne la durée d’un tour à toutes les pistes. Tu peux choisir n’importe quelle piste de **Sample 1** à **Sample 8** ou de **MIDI 1** à **MIDI 8**. Chaque piste compte ses propres pas de grille, silences compris. Les répétitions **Repeat** et les notes jouées au clavier ne font pas avancer ce compteur. Avec une référence de 16 pas, le Fill couvre les pas 49 à 64 depuis le départ, même sur une piste de 15 pas. Sur cette piste, il commence donc au pas 4 du quatrième tour local. Les microdécalages restent audibles.

<p>
<a href="../screens/jam/b01-reference.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@68df10735fbff3e803837f4fc0bf96d1de3d0623/screens/jam/b01-reference.png" width="49%" align="top" alt="Auto Fill · Sample 1 fixe la durée du tour" title="Auto Fill · Sample 1 fixe la durée du tour"></a><a href="../screens/jam/b01-fourth.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@68df10735fbff3e803837f4fc0bf96d1de3d0623/screens/jam/b01-fourth.png" width="49%" align="top" alt="Auto Fill · quatrième tour de MIDI 8" title="Auto Fill · quatrième tour de MIDI 8"></a>
</p>

## Prendre la main

Depuis la grille, sans tenir de pas, maintiens **Shift** puis touche **Chance** sans tourner. Tu peux relâcher Shift. Le [Fill manuel](jam-j16.fr.md) s’ajoute au calendrier automatique sans le décaler. Lâche Chance pour retirer le Fill manuel. Si **Fill off** apparaît en B01 au quatrième tour, le Fill automatique continue jusqu’à la fin du tour. [B02](jam-b02.fr.md) affiche **Fill released** pour signaler la fin du geste manuel.

- **Fill held** laisse passer un pas pendant le Fill et **No Fill** en dehors. Les réglages de Chance s’appliquent ensuite. Sans condition ni miroir actif, le passage au quatrième tour peut rester inaudible.
- Pour faire répondre une basse MIDI, choisis **Line → MIDI 1**, **Advance → Hits Mirror**, **Groove → Push 3** et **Phrase → Rise 5** dans **Jam**. Pendant le Fill, [Hits Mirror](jam-j21.fr.md) inverse les écarts de vélocité et de hauteur sans repartir à la première attaque.
- Pendant la préécoute [On Fill](jam-j20.fr.md) ou [Fill Follow](jam-j22.fr.md), **seule la piste en préécoute** reste entièrement sous contrôle manuel pour la répartition, les conditions et le miroir. Les autres pistes gardent le Fill automatique. Le mode **Follow** seul joue la préparation en continu.

## Retrouver la relance ou l’arrêter

| Message | Geste |
|---|---|
| **Fill on turn 4** | Tu as choisi une référence à l’arrêt. Jam vérifie les pistes au départ. |
| **Stop to arm** | Tu as changé de référence en lecture. Arrête, attends que l’arrêt soit visible, puis relance depuis le pas 1. |
| **Manual Fill only** | Le comptage s’est interrompu. Corrige les réglages ci-dessous, puis arrête et relance. |
| **Auto Fill Off** | L’automatisme est coupé. Le geste manuel reste disponible. |

Vérifie **les 16 pistes, même vides**. Chacune doit commencer au pas 1, avancer à **1/1**, rester sur sa première variation sans autre variation en attente et garder sa longueur de 1 à 64 pas. Désactive **Reverse**, **Live Rec** et les effets qui changent l’ordre ou la vitesse de lecture, dont **Perform → Rearrange**. Un changement de motif peut suspendre le Fill automatique sans message. Un message MIDI **All Notes Off** (CC123) peut aussi interrompre le comptage.

**Si tu enchaînes Stop et Play trop vite**, Jam peut manquer l’arrêt et rester en Fill manuel. En émulation, un arrêt de 1 ms a suffi à reproduire ce cas sur Play RT et K66. Arrête franchement, attends de voir la lecture s’arrêter à l’écran, puis relance depuis le pas 1.

Pour quitter, relâche Chance et règle **Auto Fill → Off**. Ce réglage de session ne réécrit aucun pas et revient sur **Off** à l’ouverture d’un projet, y compris un [set d’usine ou un ancien projet](jam-j44.fr.md). Les conditions ajoutées aux pas restent en place. Remets-les sur **Gate Off** pour entendre les deux frappes à chaque tour. **Shift + Back** annule la dernière édition de pas.

<p>
<a href="../screens/jam/b01-stop-to-arm.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@68df10735fbff3e803837f4fc0bf96d1de3d0623/screens/jam/b01-stop-to-arm.png" width="49%" align="top" alt="Auto Fill · changement de référence en lecture" title="Auto Fill · changement de référence en lecture"></a><a href="../screens/jam/b01-disabled.png"><img src="https://cdn.jsdelivr.net/gh/Malakof/freeplay@68df10735fbff3e803837f4fc0bf96d1de3d0623/screens/jam/b01-disabled.png" width="49%" align="top" alt="Auto Fill · retour au Fill manuel" title="Auto Fill · retour au Fill manuel"></a>
</p>

En cas de doute, laisse le transport à l’arrêt avant de relancer. Avec une horloge externe, vérifie les quatre tours sur une copie. Si Jam ne reçoit ni l’arrêt ni le message MIDI de fin de toutes les notes, le compte peut continuer depuis l’ancienne position.

[Kit privé Play+ et contrôles](jam-b01-install.fr.md)
