# J42a · Chevauchement de Step ARP et messages du Slicer

[English](jam-j42.en.md) · [Guide](../README.fr.md) · [Feuille de route 1.0](jam-roadmap.fr.md) · [Résultats détaillés](jam-campagne.fr.md#j42a)

**Candidat local testé en émulation sur Play+ 1.3.0 et Play 1.6.0 (RT et K66).** La [bêta publique J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1) reste inchangée. Aucun essai sur machine.

[![Play+ virtuelle sous J42a · Step ARP Up 2 Oct, Jack 1 à 120 BPM](https://cdn.jsdelivr.net/gh/Malakof/freeplay@54093e8913a332d8e71eb8d0726698e92ddb3c33/screens/jam/j42-step-arp.png)](../screens/jam/j42-step-arp.png)

**[J42b dans A01](jam-a01.fr.md).** Les renversements appliquent désormais le contrôle d’origine du séquenceur. Un pad en direct et une autre piste gardent leur fin immédiate. Pour éviter de masquer une éventuelle neuvième entrée, un accord plein de huit notes laisse passer les fins.

## Garder la note aiguë jusqu’au bout

Dans le [cas nº 2](https://github.com/Malakof/freeplay/issues/2), la fin d’un accord long écourtait l’octave haute générée par le pas suivant, sans interruption de la lecture. J42a attend que la note aiguë se termine pour transmettre le relâchement du premier accord, s’il vise la même hauteur sur la même piste, la même sortie et le même canal.

1. À 120 BPM sur Jack 1, place deux accords majeurs consécutifs sur la même piste MIDI. Donne au premier la fondamentale 72 et une durée de 270 ticks. Pour le second, choisis 60 et 480 ticks.
2. Maintiens le deuxième pas, appuie sur **Shift** et tourne **Chord** jusqu’à **Up 2 Oct**. Relâche **Shift**, puis le pas. Lance la lecture. Pour retirer [l’arpège par pas](jam-j9.fr.md), refais le geste jusqu’à **ARP Off**.

Dans le [test virtuel](../cfw/tests/vdev_step_octave.py), la seconde note 72 dure 26 blocs de 128 échantillons sur les trois profils. Les deux fins arrivent ensemble au bloc 396 à l’entrée du pilote Jack. Les essais USB et synthés Play+ utilisent des événements injectés.

**Limites.** La hauteur générée doit être absente de l’accord d’entrée, qui doit compter moins de huit notes. Au plus trois fins supplémentaires sont différées par voix, avec une vélocité de relâchement nulle. Cette protection laisse passer les relâchements en direct ou issus d’une autre piste, même sur le même canal.

Pour éviter une coupure sur un récepteur sensible aux unissons, raccourcis le premier accord ou sépare les canaux. La protection peut manquer si Pulses remplace un pas ou si le motif joué diffère du motif affiché. Les changements de motif et le cumul avec Echo après Stop restent à vérifier.

## Quand le Slicer refuse un geste

| Message | Que faire ? |
|---|---|
| **Release steps** | Relâche les pas. Si la source est intacte, clique de nouveau pour confirmer [Shuffle](jam-j25.fr.md) ou refais **Shift + Back** dans **CUT** ou **SLICES** pour [annuler la coupe](jam-j32.fr.md). |
| **No cut undo** | Aucune coupe à restaurer. Pour annuler un placement ou un mélange, reviens à l’accueil avec **Back**, puis fais **Shift + Back**. |
| **Source changed** | Vérifie la piste et le motif. Rouvre **PLACE → Shuffle** pour un nouveau tirage. Pour une coupe, l’annulation précédente est perdue. |
