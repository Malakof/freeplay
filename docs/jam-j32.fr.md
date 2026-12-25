# J32 · Annuler la dernière modification des coupes

[English](jam-j32.en.md) · [Guide](../README.fr.md) · [Beat sur Play+](beat-slicer.fr.md) · [Suivi](jam-campagne.fr.md)

**Prototype pour Play+ 1.3.0 et Play 1.6.0 (RT et K66).** Dans **CUT** ou **SLICES**, relâche les pas puis appuie sur **Shift + Back**. Le message **Cuts restored** confirme que tu as retrouvé le découpage précédent. Fais-le avant une autre modification, un changement de page ou la validation de **PLACE**. La bêta J19 et le kit J24M ne proposent pas ce geste.

[![Coupes restaurées · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@22c4d5dfdac9bebaaec4c46a1c79478d047985a8/screens/jam/slicer-undo.png)](../screens/jam/slicer-undo.png)

## Rattraper une caisse claire coupée trop tôt

1. Sur une piste audio de 16 pas, place la même boucle de batterie aux pas 1, 5, 9 et 13. Lance la piste une fois pour pouvoir écouter les tranches sur les pads. Avec [J31](jam-j31.fr.md), tu peux aussi les écouter avant Play si le sample est entièrement en RAM.
2. Ouvre **Sample Start / End**, maintiens **Shift** et appuie sur la touche en haut à gauche. Dans **ENGINE**, choisis **Slice** à l’encodeur. Relâche **Shift** et appuie sur **Back**.
3. Dans **SLICES**, règle huit tranches égales. Ouvre **PLACE** avec **Shift + touche en bas à gauche**, choisis **On my trigs** et clique sur l’encodeur. Les quatre frappes jouent les tranches 1 à 4.
4. Touche le pad de la tranche 3, puis la touche en bas à gauche pour **CUT**. Tourne l’encodeur vers la gauche. Tu avances à la fois la fin de la tranche 2 au pas 5 et le début de la tranche 3 au pas 9.
5. Si la caisse claire du pas 5 est tronquée, fais **Shift + Back**. Les deux pas retrouvent leurs limites. Les pas 1 et 13 restent en place.

## Que peut-on annuler ?

| Geste | Effet avant annulation |
|---|---|
| **CUT** puis rotation de l’encodeur | Déplace le début de la tranche choisie, ou la fin de la première tranche si elle est sélectionnée. Les pas qui reprenaient exactement les limites des deux tranches voisines suivent la coupe. |
| **CUT** puis clic | Divise la tranche près du milieu. Ses frappes jouent la première partie. |
| **CUT** puis **Shift + clic** | Supprime la coupe. Les frappes des deux tranches jouent la tranche réunie. |
| **SLICES** puis rotation ou **Shift + clic** | Redécoupe en tranches égales. **Shift + clic** rétablit 16 tranches. Les pas restent intacts. |
| **BEAT PREVIEW → APPLY** sur Play+ | Remplace les coupes, sans écrire les pas, puis ouvre **CUT**. Si les coupes sont identiques, l’annulation précédente reste disponible. |

**Un seul geste est mémorisé.** Les crans successifs sur la même coupe ou le nombre de tranches forment un geste tant que l’intervalle entre deux modifications ne dépasse pas 1,5 s. L’annulation restaure aussi la tranche sélectionnée, le mode, le curseur, le défilement et le zoom. Sur les pas concernés, elle rétablit uniquement les valeurs et les verrous de **Sample Start / End**.

Dans l’aperçu de **Beat** ou de **PLACE**, **Back** ferme d’abord l’aperçu. Revenu dans **CUT** ou **SLICES**, utilise **Shift + Back** pour annuler la coupe. Une écriture avec **PLACE** efface cette possibilité. Pour annuler le placement ou un [Shuffle](jam-j25.fr.md), quitte la vue avec **Back**, puis utilise **Shift + Back** à l’accueil. Le changement de piste ou de page efface la mémoire locale. Si le projet, le motif ou les pas contrôlés ont changé, la restauration peut être refusée. Garde une copie du projet.

## Essais

En émulation, J32-r3 a passé 34 groupes de contrôles ARM avec `test_j32_cuts.py` (12 sur Play+, 11 sur RT et 11 sur K66). Les essais de façade virtuelle sont suivis [séparément](jam-campagne.fr.md). Le [parcours des résultats Beat de J33](jam-j33.fr.md) a été développé dans un prototype distinct. Il reste à vérifier les gestes sur machine et le résultat à l’écoute.
