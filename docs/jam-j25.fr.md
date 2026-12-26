# J25 · Slice Shuffle

[English](jam-j25.en.md) · [Guide](../README.fr.md) · [Écoute sur les pads](jam-j31.fr.md) · [Suivi](jam-campagne.fr.md)

**Prototype pour Play+ 1.3.0 et Play 1.6.0 (RT et K66).** Shuffle échange les tranches entre les frappes déjà présentes. Il garde les silences, les accents et les coupes en place. La bêta J19 et le kit J24M ne le proposent pas.

[![Shuffle · quatre frappes · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@22c4d5dfdac9bebaaec4c46a1c79478d047985a8/screens/jam/slicer-shuffle.png)](../screens/jam/slicer-shuffle.png)

## Déplacer une caisse claire sans décaler le rythme

1. Sur une copie de projet, place la même boucle de batterie courte aux pas 1, 5, 9 et 13 d’une piste audio. Dans **Sample Start / End**, maintiens **Shift**, appuie en haut à gauche, choisis **Slice** à l’encodeur, relâche **Shift** puis appuie sur **Back**.
2. Dans **SLICES**, règle huit tranches égales. Si les frappes n’ont pas encore de tranche, **Shift + touche en bas à gauche** ouvre **PLACE**. **On my trigs** puis un clic sur l’encodeur leur attribue les tranches 1 à 4. Ce placement est une édition distincte.
3. Rouvre **PLACE** et choisis **Shuffle**, après **One per step**. La proposition reste fixe. Touche le pad d’une frappe pour écouter la tranche proposée. Avec [J31](jam-j31.fr.md), la préécoute avant Play exige un sample entièrement en RAM. La séquence conserve ses valeurs jusqu’au clic.
4. Appuie en haut à gauche sur **REROLL** pour changer de proposition. Deux tranches différentes sur deux pas ne permettent qu’un échange. Si moins de deux tranches différentes sont affectées aux frappes, **Need two slices** signale que le clic n’écrira rien.
5. **Back** abandonne. Pour valider en une seule édition, relâche les pas puis clique sur l’encodeur. Quitte la vue avec **Back**, puis utilise **Shift + Back** à l’accueil pour annuler. **Shift + Perform** doit rétablir le même tirage. Vérifie le résultat avant une autre édition.

## Quels pas participent ?

Le tirage se limite aux pas actifs dans la longueur de la piste. Chaque pas retenu doit utiliser le sample de référence et reprendre les limites exactes d’une tranche. Le sample de référence est celui de la première frappe de la piste. Les pads blancs indiquent les frappes laissées telles quelles. Les tranches répétées conservent leur nombre d’occurrences. Une modification de la source peut fermer l’aperçu avec **Source changed**. Rouvre alors **PLACE**.

## Essais

Le test ARM `cfw/tests/test_j25_shuffle.py` compare les pas octet par octet, les cases de l’écran, les pads et les appels à Undo. Le test de façade avec **Undo** et **Redo**, l’écoute et les mesures sur machine restent distincts. Voir aussi [l’annulation d’une coupe](jam-j32.fr.md).

Essais de développement à distinguer de cette version · [J65](slices/j65.fr.md)
