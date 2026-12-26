# J33 · Comparer les découpes de Beat sur Play+

[English](jam-j33.en.md) · [Guide](../README.fr.md) · [Beat dans J19](beat-slicer.fr.md) · [Suivi](jam-campagne.fr.md)

**Prototype pour Play+ 1.3.0 uniquement.** Dans **BEAT PREVIEW**, tourne **Sample Start** d’un cran pour passer directement à une découpe différente. L’encodeur reste disponible pour choisir précisément l’un des 16 niveaux de sensibilité. La bêta J19 et le kit J24M font encore défiler les niveaux un par un avec les deux commandes.

[![Aperçu Beat · trois tranches · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1e4b25edffa951674750f068219e079993997bc1/screens/jam/beat-distinct.png)](../screens/jam/beat-distinct.png)

## Isoler le charleston d’une boucle de batterie

1. Place une boucle courte sur le premier pas actif d’une piste audio. Lance la piste une fois pour pouvoir écouter les tranches sur les pads. Avec [J31](jam-j31.fr.md), tu peux aussi les écouter avant Play si le sample est entièrement en RAM.
2. Ouvre **Sample Start / End**, maintiens **Shift** et appuie sur la touche en haut à gauche. Dans **ENGINE**, choisis **Slice** à l’encodeur. Relâche **Shift**, appuie sur **Back** puis, une fois dans **SLICES**, de nouveau sur la touche en haut à gauche.
3. Attends la fin de l’analyse dans **BEAT PREVIEW**. La sensibilité démarre à 8. Tourne l’encodeur vers la gauche jusqu’à 1 pour ne garder que les attaques les plus fortes.
4. Tourne **Sample Start** vers la droite, un cran à la fois, jusqu’à isoler le charleston. Touche les pads allumés pour comparer les tranches. Tourne vers la gauche pour retrouver le découpage précédent. **Shift + encodeur** zoome sur la forme d’onde.

Dans [l’exemple à quatre pics](jam-refinements.fr.md), les niveaux 1 à 6 donnent trois tranches, 7 à 12 en donnent quatre et 13 à 16 en donnent cinq. Depuis 1, deux crans vers la droite mènent à 7 puis à 13. Un cran vers la gauche revient à 12, qui donne les mêmes quatre tranches que 7. Le résultat dépend des attaques de ta boucle.

**Sample Start** parcourt les niveaux en boucle, de 16 à 1 ou de 1 à 16. Il réutilise les pics détectés et ignore les niveaux qui donnent les mêmes coupes. Si tous les niveaux donnent les mêmes coupes, la commande reste sur place. L’encodeur s’arrête à 1 et à 16. Un aperçu sans coupe intérieure compte comme un résultat distinct. Si les pads s’éteignent, essaie un autre réglage.

## Quitter ou conserver

- **CANCEL** (touche en bas à gauche) ou **Back** abandonne l’aperçu en conservant les coupes et les pas.
- **APPLY** (touche en haut à gauche) apparaît seulement pour un résultat exploitable, au moins 500 ms après l’ouverture. Il remplace les coupes manuelles et ouvre **CUT**. Garde une copie du projet. Le prototype J33 isolé ne comprend pas [l’annulation de J32](jam-j32.fr.md).
- Pour écrire les pas, ouvre **PLACE** avec **Shift + touche en bas à gauche**, choisis le placement puis clique. **Back** ferme l’aperçu sans écrire. Après écriture, **Undo** annule le placement.

## Limites et essais

Beat propose au plus 32 tranches sur un sample de moins de 256 Kio de PCM entièrement en mémoire. Pour un sample trop long, quitte l’aperçu et utilise la découpe manuelle, jusqu’à 64 tranches.

Sur Play+ virtuelle, les **26 contrôles sur 26** du parcours stéréo ont réussi. Ils couvrent les deux sens de **Sample Start**, la préécoute, l’abandon, **APPLY**, **PLACE**, le silence et un sample trop long. Le [suivi des essais](jam-campagne.fr.md) détaille aussi les **18 contrôles mono réussis** sur le prototype J33 isolé. Les gestes sur machine et le résultat à l’écoute restent à vérifier.

Essais de développement à distinguer de cette version · [J34](slices/j34.fr.md)
